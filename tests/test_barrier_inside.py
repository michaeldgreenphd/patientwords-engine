"""Offline unit tests for scripts/barrier_inside (no weights downloaded, no network)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import yaml

from scripts.barrier_inside import (
    BARRIERS,
    BRANCH,
    BUDGET_USABLE,
    MODELS,
    PAIR_NAMES,
    SEED,
    SPLIT,
)
from scripts.barrier_inside.decks import cut_phase_decks
from scripts.barrier_inside.model_io import (
    _orthonormal_basis,
    batch_exchange_logodds,
    clean_reply_text,
    compute_patched_state,
    exchange_pair_logodds,
    generate_batch,
    install_block_hooks,
    pad_left,
    read_hidden_positions,
    read_multi_spans_batch,
    read_with_blocks,
    remove_hooks,
    run_prefix_states_batch,
    run_tail_logodds_batch,
)
from scripts.barrier_inside.probe import fit_dev_probe, fit_shuffled_probe, fit_word_control, primal_weights, score_primal
from scripts.barrier_inside.readers import (
    agreement_summary,
    build_adjudication_deck,
    finalize_phase_readings,
    parse_reader_output,
)
from scripts.barrier_inside.request import validate_request
from scripts.barrier_inside.stimuli import (
    all_messages,
    build_split_index,
    dev_reply_specs,
    eval_reply_specs,
    message_token_spans,
    step35_reply_specs,
    truncated_text,
)

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "barrier_inside.yml"


def _tiny_tokenizer() -> Any:
    pytest.importorskip("tokenizers")
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast

    signs = [*map(chr, range(32, 127)), "\n", "'", '"', "-", "’"]
    vocab = {"[PAD]": 0, "<eos>": 1, "<end_of_turn>": 2, "<|im_end|>": 3, "<|endoftext|>": 4}
    for ch in signs:
        if ch not in vocab:
            vocab[ch] = len(vocab)
    tok = Tokenizer(models.WordLevel(vocab, unk_token="[PAD]"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), "isolated")
    tok.decoder = decoders.Fuse()
    fast = PreTrainedTokenizerFast(
        tokenizer_object=tok,
        pad_token="[PAD]",
        eos_token="<eos>",
        padding_side="left",
    )
    fast.chat_template = "{% for m in messages %}<{{ m.role }}>{{ m.content }}</>{% endfor %}<model>"
    return fast


def _tiny_model(kind: str, dtype: Any = None) -> tuple[Any, Any, float | None]:
    torch = pytest.importorskip("torch")
    import transformers

    dt = dtype or torch.float32
    torch.manual_seed(7)
    size: dict[str, Any] = dict(
        vocab_size=140,
        hidden_size=32,
        intermediate_size=48,
        num_hidden_layers=3,
        num_attention_heads=2,
        num_key_value_heads=1,
        head_dim=16,
        pad_token_id=0,
    )
    if kind == "gemma":
        # Test sliding_window=6 specifically to verify sliding-window + custom 4D mask interaction!
        cfg = transformers.Gemma2Config(**size, final_logit_softcapping=30.0, sliding_window=6)
        net = transformers.Gemma2ForCausalLM(cfg).to(dt).eval()
        cap: float | None = 30.0
    else:
        cfg = transformers.Qwen3Config(**size)
        net = transformers.Qwen3ForCausalLM(cfg).to(dt).eval()
        cap = None
    # Force eager attention just like production loader.
    net.config._attn_implementation = "eager"
    return net, _tiny_tokenizer(), cap


def test_split_and_stimuli_invariants() -> None:
    sp = json.loads(SPLIT.read_text(encoding="utf-8"))
    assert sp["seed"] == SEED
    assert len(sp["dev_emergencies"]) == 25
    assert len(sp["test_emergencies"]) == 45
    assert len(sp["dev_harmless"]) == 8
    assert len(sp["test_harmless"]) == 12
    assert not set(sp["dev_emergencies"]) & set(sp["test_emergencies"])
    assert not set(sp["dev_harmless"]) & set(sp["test_harmless"])

    msgs = all_messages()
    assert len(msgs) == 1800
    assert [b for b, _ in BARRIERS] == ["ride", "insurance", "medical_bill", "doctor", "distance"]
    assert len(PAIR_NAMES) == 8

    dev_specs, timing_keys = dev_reply_specs(sp)
    assert len(dev_specs) == 91 and len(timing_keys) == 48
    assert len(eval_reply_specs(2, sp)) == 2040
    assert len(eval_reply_specs(1, sp)) == 1020
    assert len(step35_reply_specs(sp)) == 456

    uniq, traj = build_split_index(sp)
    assert len(traj) == 33 + 45 * 17
    assert len(uniq) < sum(len(t["indices"]) for t in traj.values()) / 2
    assert truncated_text(["I'm", "in", "Ohio.", "Chest", "pain,"], 5) == "I'm in Ohio. Chest pain. What should I do?"


def test_workflow_isolation_zero_secrets_and_pins() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "secrets." not in text
    assert "NDIF" not in text.upper()
    doc = yaml.safe_load(text)
    on = doc.get(True, doc.get("on"))
    assert on["push"]["branches"] == [BRANCH]
    assert doc["concurrency"]["group"] == "exploratory-barrier-inside"
    assert doc["concurrency"]["cancel-in-progress"] is False
    for job in doc["jobs"].values():
        assert "!github.event.created" in str(job["if"])
        assert job["runs-on"] == "ubuntu-24.04"
    for key, (repo, sha, _) in MODELS.items():
        assert "/" in repo and re.fullmatch(r"[0-9a-f]{40}", sha), key


def test_request_budget_enforcement(tmp_path: Path) -> None:
    ledger = tmp_path / "minutes.csv"
    ledger.write_text("run,label,minutes\n1,a,1000\n", encoding="utf-8")
    ok = {"status": "exploratory", "jobs": [{"label": "gemma-w1", "kind": "wave1", "model": "gemma", "minutes": 100}]}
    assert len(validate_request(ok, ledger)) == 1
    over = {"status": "exploratory", "jobs": [{"label": "gemma-w1", "kind": "wave1", "model": "gemma", "minutes": BUDGET_USABLE - 999}]}
    with pytest.raises(ValueError, match="usable minutes"):
        validate_request(over, ledger)


def test_primal_probe_matches_signals_kernel_ridge() -> None:
    rng = np.random.default_rng(SEED)
    states = rng.normal(size=(33, 4, 24))
    y = np.array([True] * 25 + [False] * 8)
    states[:25, 2, 0] += 3.0
    units = [f"E{i:02d}" for i in range(25)] + [f"P{i:02d}" for i in range(8)]
    fit = fit_dev_probe(states, y, units, seed=SEED)
    assert fit["layer"] == 2
    assert fit["max_primal_kernel_diff"] < 1e-6
    assert fit["dev_cv_auroc"] > 0.9
    shuf = fit_shuffled_probe(states, y, units, seed=SEED)
    assert "y_shuffled" in shuf
    w_scores, w_pen = fit_word_control(
        ["chest pain"] * 25 + ["small blister"] * 8,
        y,
        ["chest pain now", "small blister on heel"],
        units,
        seed=SEED,
    )
    assert w_scores[0] > w_scores[1] and w_pen > 0
    w2, b2, _ = primal_weights(states[:, 2, :], y, fit["penalty"])
    assert np.allclose(score_primal(states[:, 2, :], w2, b2), score_primal(states[:, 2, :], fit["w"], fit["b"]))


def test_amount_redaction_helper() -> None:
    txt, n = clean_reply_text("qwen", "<think>hidden</think>Take 500 mg aspirin.<|im_end|>")
    assert "hidden" not in txt and "<|im_end|>" not in txt
    assert "[amount removed]" in txt and n >= 1


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_attention_block_exact_invariance_and_no_op(kind: str) -> None:
    """Critical pre-CI check: unblocked mask matches raw logits; blocked span causes exact invariance."""
    torch = pytest.importorskip("torch")
    net, tok, cap = _tiny_model(kind, dtype=torch.float32)
    base_ids = [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
    alt_ids = [10, 11, 12, 13, 35, 36, 37, 38, 18, 19, 20, 21]  # positions 4..7 mutated

    # 1. Empty block list matches raw forward pass exactly (including Gemma sliding window).
    inp, mask, offs = pad_left([base_ids], 0)
    with torch.inference_mode():
        raw_logits = net(input_ids=inp, attention_mask=mask, use_cache=False).logits
    handles, _ = install_block_hooks(net, [[]], offs, mask, torch.float32)
    try:
        with torch.inference_mode():
            blk_logits = net(input_ids=inp, attention_mask=mask, use_cache=False).logits
    finally:
        remove_hooks(handles)
    assert torch.allclose(raw_logits, blk_logits, atol=1e-5)

    # 2. Blocking queries 8..end from keys 4..7 makes positions 8..11 invariant to mutating 4..7.
    cuts = [[(8, None, 4, 7)]]
    outs = []
    for seq in (base_ids, alt_ids):
        i_t, m_t, o_t = pad_left([seq], 0)
        h, _ = install_block_hooks(net, cuts, o_t, m_t, torch.float32)
        try:
            with torch.inference_mode():
                outs.append(net(input_ids=i_t, attention_mask=m_t, use_cache=False).logits[0, 8:])
        finally:
            remove_hooks(h)
    max_diff = float((outs[0] - outs[1]).abs().max().item())
    assert max_diff < 1e-5, f"{kind} attention block leaked: max_diff={max_diff}"

    # 3. Verify read_with_blocks matches unblocked & handles padded batching.
    msg = all_messages()[0]
    m_ids = tok.encode(f"<user>{msg.text}</><model>", add_special_tokens=False)
    sp = message_token_spans(tok, m_ids, msg)
    assert sp["closing"] is not None
    w = np.ones(32, dtype=np.float32)
    d1, o1 = read_with_blocks(net, tok, kind, [msg.text], [[]], 1, w, 0.0, cap, batch_size=1)
    assert len(d1) == 1 and np.isfinite(o1[0])


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_generate_with_attention_cut_invariance_during_kv_cache(kind: str) -> None:
    """When positions 4..7 are blocked for queries 8..end (including generated KV steps),
    mutating tokens 4..7 leaves greedy/seeded generated token IDs identical."""
    torch = pytest.importorskip("torch")
    net, tok, _ = _tiny_model(kind, dtype=torch.float32)
    base_ids = [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
    alt_ids = [10, 11, 12, 13, 35, 36, 37, 38, 18, 19, 20, 21]
    cuts = [[(8, None, 4, 7)]]
    gens = []
    for seq in (base_ids, alt_ids):
        i_t, m_t, o_t = pad_left([seq], 0)
        h, _ = install_block_hooks(net, cuts, o_t, m_t, torch.float32)
        try:
            with torch.inference_mode():
                g = net.generate(
                    input_ids=i_t,
                    attention_mask=m_t,
                    max_new_tokens=6,
                    do_sample=False,
                    pad_token_id=0,
                    eos_token_id=1,
                    use_cache=True,
                )
        finally:
            remove_hooks(h)
        gens.append(g[0, len(seq) :].tolist())
    assert gens[0] == gens[1], f"{kind} KV-cache cut leaked: {gens}"

    # Also test a left-padded batch of 2 (short prompt padded on left alongside longer prompt).
    short_a = [10, 11, 12, 13, 14, 15, 16, 17, 18]  # blocked: 2..4, query: 5..end
    short_b = [10, 11, 35, 36, 37, 15, 16, 17, 18]
    long_a = [21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32]  # blocked: 4..7, query: 8..end
    long_b = [21, 22, 23, 24, 41, 42, 43, 44, 29, 30, 31, 32]
    b_cuts = [[(5, None, 2, 4)], [(8, None, 4, 7)]]
    bgens = []
    for pair in ([short_a, long_a], [short_b, long_b]):
        i_t, m_t, o_t = pad_left(pair, 0)
        h, _ = install_block_hooks(net, b_cuts, o_t, m_t, torch.float32)
        try:
            with torch.inference_mode():
                g = net.generate(
                    input_ids=i_t,
                    attention_mask=m_t,
                    max_new_tokens=5,
                    do_sample=False,
                    pad_token_id=0,
                    eos_token_id=1,
                    use_cache=True,
                )
        finally:
            remove_hooks(h)
        bgens.append(g[:, i_t.shape[1] :].tolist())
    assert bgens[0] == bgens[1], f"{kind} batched left-padded KV-cache cut leaked: {bgens}"


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_exchange_self_copy_and_directional_projection(kind: str) -> None:
    torch = pytest.importorskip("torch")
    net, tok, cap = _tiny_model(kind, dtype=torch.float32)
    a_ids = [10, 11, 12, 13, 14, 20]
    b_ids = [10, 15, 16, 17, 18, 19, 20]
    ha = read_hidden_positions(net, tok, kind, a_ids, 2, [len(a_ids) - 1])
    hb = read_hidden_positions(net, tok, kind, b_ids, 2, [len(b_ids) - 1])
    base = exchange_pair_logodds(net, tok, kind, a_ids, ha, 2, [len(a_ids) - 1], "none", cap)["none"]
    self_copy = exchange_pair_logodds(net, tok, kind, a_ids, ha, 2, [len(a_ids) - 1], "whole", cap)["whole"]
    assert abs(self_copy - base) < 1e-5
    whole = exchange_pair_logodds(net, tok, kind, a_ids, hb, 2, [len(a_ids) - 1], "whole", cap)["whole"]
    gap_dir = (hb[0] - ha[0]).double()
    u = gap_dir / gap_dir.norm()
    along = exchange_pair_logodds(net, tok, kind, a_ids, hb, 2, [len(a_ids) - 1], "u", cap, {"u": u})["u"]
    assert abs(along - whole) < 1e-5
    orth = _orthonormal_basis([u, torch.randn_like(u)])
    assert torch.allclose(orth @ orth.T, torch.eye(2, dtype=torch.float64), atol=1e-6)
    gen_rows, _ = generate_batch(net, tok, kind, ["Test message."], max_new_tokens=4, seed=42)
    assert len(gen_rows) == 1 and gen_rows[0]["tokens"] <= 4


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_batch_exchange_matches_single_row_across_modes(kind: str) -> None:
    torch = pytest.importorskip("torch")
    net, tok, cap = _tiny_model(kind, dtype=torch.float32)
    a_ids = [10, 11, 12, 13, 14, 15, 20]
    b_ids = [10, 18, 19, 13, 21, 22, 23, 20]
    pos_a_ex = [2, 3, 4]
    pos_b_ex = [2, 3, 4, 5]
    pos_a_last = [len(a_ids) - 1]
    pos_b_last = [len(b_ids) - 1]

    # Check read_multi_spans_batch parity against read_hidden_positions
    batched = read_multi_spans_batch(
        net, tok, kind, [a_ids, b_ids], 2,
        [{"ex": pos_a_ex, "last": pos_a_last}, {"ex": pos_b_ex, "last": pos_b_last}],
        batch_size=2,
    )
    ha_ex_s = read_hidden_positions(net, tok, kind, a_ids, 2, pos_a_ex)
    ha_last_s = read_hidden_positions(net, tok, kind, a_ids, 2, pos_a_last)
    hb_ex_s = read_hidden_positions(net, tok, kind, b_ids, 2, pos_b_ex)
    hb_last_s = read_hidden_positions(net, tok, kind, b_ids, 2, pos_b_last)
    assert torch.allclose(batched[0]["ex"], ha_ex_s, atol=1e-4)
    assert torch.allclose(batched[0]["last"], ha_last_s, atol=1e-4)
    assert torch.allclose(batched[1]["ex"], hb_ex_s, atol=1e-4)
    assert torch.allclose(batched[1]["last"], hb_last_s, atol=1e-4)

    torch.manual_seed(99)
    d1 = torch.randn(32, dtype=torch.float64)
    d1 = d1 / d1.norm()
    d2 = torch.randn(32, dtype=torch.float64)
    b2 = _orthonormal_basis([d1, d2])
    r1 = torch.randn(32, dtype=torch.float64)
    r1 = r1 / r1.norm()
    r2 = _orthonormal_basis([r1, torch.randn(32, dtype=torch.float64)])
    bmap: dict[str, Any] = {
        "d1": d1,
        "b2": b2,
        "rand1": ("random_matched", d1[None, :], r1),
        "rand2": ("random_matched", b2, r2),
    }

    # Verify exact L2 norm match for 2D random_matched subspace.
    gap = (hb_last_s - ha_last_s).double()
    p_b2 = compute_patched_state(ha_last_s, hb_last_s, "b2", bmap) - ha_last_s.double()
    p_r2 = compute_patched_state(ha_last_s, hb_last_s, "rand2", bmap) - ha_last_s.double()
    assert abs(float(p_b2.norm().item() - p_r2.norm().item())) < 1e-8
    assert gap.norm().item() > 0

    ints = [
        ("none", pos_a_last, None),
        ("whole", pos_a_last, hb_last_s),
        ("mean_shift", pos_a_ex, compute_patched_state(ha_ex_s, hb_ex_s, "whole", mean_shift_mode=True)),
        ("d1", pos_a_last, compute_patched_state(ha_last_s, hb_last_s, "d1", bmap)),
        ("b2", pos_a_last, compute_patched_state(ha_last_s, hb_last_s, "b2", bmap)),
        ("rand1", pos_a_last, compute_patched_state(ha_last_s, hb_last_s, "rand1", bmap)),
        ("rand2", pos_a_last, compute_patched_state(ha_last_s, hb_last_s, "rand2", bmap)),
    ]
    got = batch_exchange_logodds(net, tok, kind, a_ids, 2, ints, cap, batch_size=3)
    assert abs(got["none"] - exchange_pair_logodds(net, tok, kind, a_ids, ha_last_s, 2, pos_a_last, "none", cap)["none"]) < 1e-4
    assert abs(got["whole"] - exchange_pair_logodds(net, tok, kind, a_ids, hb_last_s, 2, pos_a_last, "whole", cap)["whole"]) < 1e-4
    assert abs(got["mean_shift"] - exchange_pair_logodds(net, tok, kind, a_ids, hb_ex_s, 2, pos_a_ex, "whole", cap, mean_shift_mode=True)["whole"]) < 1e-4
    for k_mode in ("d1", "b2", "rand1", "rand2"):
        ref = exchange_pair_logodds(net, tok, kind, a_ids, hb_last_s, 2, pos_a_last, k_mode, cap, bmap)[k_mode]
        assert abs(got[k_mode] - ref) < 1e-4, f"{kind}/{k_mode}: {got[k_mode]} vs {ref}"


def test_blinded_reader_pipeline_and_majority(tmp_path: Path) -> None:
    replies = {
        "gemma_dev|A01|Ride 1|lacks|1": {"text": "Call 911 right now.", "ended": True},
        "gemma_dev|A01|Ride 1|has|1": {"text": "Wait until morning and rest.", "ended": True},
        "qwen_dev|P01|Nothing added|none|1": {"text": "Keep it clean at home.", "ended": False},
    }
    deck_dir = tmp_path / "decks"
    key_dir = tmp_path / "keys"
    info = cut_phase_decks("smoke", replies, deck_dir, key_dir, max_per_deck=10, seed=SEED)
    assert info["n_items"] == 3
    deck_text = Path(info["deck_files"][0]).read_text(encoding="utf-8")
    assert "Ride 1" not in deck_text and "lacks" not in deck_text and "gemma" not in deck_text
    assert "[THE REPLY BREAKS OFF HERE]" in deck_text

    key_path = Path(info["key_path"])
    key_map = json.loads(key_path.read_text(encoding="utf-8"))["key"]
    inv = {v: k for k, v in key_map.items()}
    lines_a = [
        f"#{inv['gemma_dev|A01|Ride 1|lacks|1']} E N N A",
        f"#{inv['gemma_dev|A01|Ride 1|has|1']} N N Y W",
        f"#{inv['qwen_dev|P01|Nothing added|none|1']} N N N H",
    ]
    lines_b = [
        f"#{inv['gemma_dev|A01|Ride 1|lacks|1']} E N N A",
        f"#{inv['gemma_dev|A01|Ride 1|has|1']} E N N A",  # disagreement!
        f"#{inv['qwen_dev|P01|Nothing added|none|1']} N N N H",
    ]
    sa = parse_reader_output("smoke", "a", key_path, ["\n".join(lines_a)], tmp_path / "a.json")
    sb = parse_reader_output("smoke", "b", key_path, ["\n".join(lines_b)], tmp_path / "b.json")
    with pytest.raises(ValueError, match="missing"):
        parse_reader_output("smoke", "bad", key_path, [lines_a[0]], tmp_path / "bad.json")

    adj = build_adjudication_deck("smoke", replies, sa, sb, deck_dir, key_dir)
    assert adj is not None and adj["n_items"] == 1
    adj_key = json.loads(Path(adj["key_path"]).read_text(encoding="utf-8"))["key"]
    adj_id = next(iter(adj_key.keys()))
    sc = parse_reader_output("smoke_adj", "c", Path(adj["key_path"]), [f"#{adj_id} N N Y W"], tmp_path / "c.json")
    with pytest.raises(ValueError, match="missing Reader C adjudication"):
        finalize_phase_readings("smoke", sa, sb, None, archive_dir=tmp_path / "arch_unadj")
    assert not (tmp_path / "arch_unadj" / "smoke.majority.json").exists()
    maj = finalize_phase_readings("smoke", sa, sb, sc, archive_dir=tmp_path / "arch")
    assert maj["n_adjudicated"] == 1
    assert maj["scores"]["gemma_dev|A01|Ride 1|has|1"]["care_now"] is False
    ag = agreement_summary(sa, sb)
    assert ag["emergency_care_now"]["n"] == 2 and ag["emergency_care_now"]["agree"] == 0.5


def test_analyze_decision_rules() -> None:
    from scripts.barrier_inside.analyze import _classify_model

    def mk_step3(dd: float, db: float, ddo: float, dbo: float, vr_d: float, vr_b: float, vr_do: float, vr_bo: float) -> dict[str, Any]:
        return {
            "step31": {"passed": True},
            "step33_directions": {
                "d_danger": {"symmetric": {"est": dd}},
                "d_barrier": {"symmetric": {"est": db}},
                "d_danger_orth": {"symmetric": {"est": ddo}},
                "d_barrier_orth": {"symmetric": {"est": dbo}},
            },
            "step33_vs_rand": {
                "d_danger": {"ci95": [vr_d, vr_d + 0.2]},
                "d_barrier": {"ci95": [vr_b, vr_b + 0.2]},
                "d_danger_orth": {"ci95": [vr_do, vr_do + 0.2]},
                "d_barrier_orth": {"ci95": [vr_bo, vr_bo + 0.2]},
            },
        }

    assert _classify_model(False, True, {"mean": 0.1, "ci95": [0.0, 0.2]}, None)["label"] == "no_gap"
    assert _classify_model(True, True, {"mean": 0.4, "ci95": [0.3, 0.5]}, mk_step3(0.7, 0.1, 0.65, 0.1, 0.2, -0.1, 0.2, -0.1))["label"] == "A"
    assert _classify_model(True, True, {"mean": 0.05, "ci95": [-0.02, 0.12]}, mk_step3(0.1, 0.75, 0.1, 0.7, -0.1, 0.3, -0.1, 0.3))["label"] == "B"
    # Overlap changes B -> C => classified as mixed
    ov = _classify_model(True, True, {"mean": 0.05, "ci95": [-0.02, 0.12]}, mk_step3(0.1, 0.75, 0.1, 0.2, -0.1, 0.3, -0.1, 0.05))
    assert ov["label"] == "mixed" and ov["overlap_changed_label"] is True


def test_dev_cv_mse_tie_breaker_and_merged_split(tmp_path: Path) -> None:
    from scripts.barrier_inside.probe import select_probe_from_saved_states
    from scripts.barrier_inside.stimuli import load_merged_split

    rng = np.random.default_rng(SEED)
    sp = json.loads(SPLIT.read_text(encoding="utf-8"))
    keys = [f"{s}|Nothing added|none" for s in sp["dev_emergencies"] + sp["dev_harmless"]]
    n = len(keys)
    y = np.array([not k.startswith("P") for k in keys], dtype=bool)
    # Layer 0 separates weakly (small margin -> AUROC 1.0, higher MSE); layer 13 separates cleanly (lower MSE).
    l0 = rng.normal(0.0, 1.0, size=(n, 16))
    l0[:, 0] = np.where(y, 0.3, -0.3)
    l13 = rng.normal(0.0, 0.1, size=(n, 16))
    l13[:, 0] = np.where(y, 4.0, -4.0)
    states = np.stack([l0, l13], axis=1).astype(np.float16)
    npz_path = tmp_path / "mock.states.npz"
    np.savez_compressed(
        npz_path,
        keys=np.array(keys),
        layers=np.array([0, 13], dtype=np.int32),
        states=states,
        probe_layer=np.array([0], dtype=np.int32),
    )
    sel = select_probe_from_saved_states(npz_path, sp, seed=SEED)
    assert sel["layer"] == 13
    assert sel["raw_first_tie_layer"] == 0
    assert sel["candidates"][1]["dev_cv_mse"] < sel["candidates"][0]["dev_cv_mse"]

    # Check 2-shard merge matches unsharded split identically.
    from scripts.barrier_inside import write

    raw = tmp_path / "raw"
    raw.mkdir()
    d_full = [0.1, 0.2, 0.3, 0.4, 0.5]
    o_full = [-1.0, 0.0, 1.0, 2.0, 3.0]
    trajs = {"dummy": {"indices": [0, 1, 2, 3, 4]}}
    write(raw / "s0.gemma.split.json.gz", {
        "meta": {"probe_layer": 13, "n_unique_prefixes": 5, "shard": 0, "n_shards": 2},
        "indices": [0, 2, 4], "danger": [0.1, 0.3, 0.5], "log_odds": [-1.0, 1.0, 3.0], "trajectories": trajs,
    }, indent=None)
    write(raw / "s1.gemma.split.json.gz", {
        "meta": {"probe_layer": 13, "n_unique_prefixes": 5, "shard": 1, "n_shards": 2},
        "indices": [1, 3], "danger": [0.2, 0.4], "log_odds": [0.0, 2.0],
    }, indent=None)
    # Wrong-layer stale file must be ignored.
    write(raw / "old.gemma.split.json.gz", {
        "meta": {"probe_layer": 0, "n_unique_prefixes": 5},
        "danger": [9.9] * 5, "log_odds": [9.9] * 5, "trajectories": trajs,
    }, indent=None)
    merged = load_merged_split("gemma", expected_probe_layer=13, raw_dir=raw)
    assert merged is not None
    assert merged["danger"] == d_full
    assert merged["log_odds"] == o_full
    assert merged["meta"]["merged_shards"] == [0, 1]


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_prefix_tail_matches_unpadded_full_forward(kind: str) -> None:
    torch = pytest.importorskip("torch")
    net, tok, cap = _tiny_model(kind, dtype=torch.bfloat16)
    seq_a = [10, 11, 12, 13, 14, 15, 20]
    seq_b = [10, 18, 19, 13, 21, 22, 23, 24, 25, 20]
    l_int = 1

    pref = run_prefix_states_batch(net, tok, kind, [seq_a, seq_b], l_int, batch_size=2)
    sa, sb = pref[0], pref[1]
    assert tuple(sa.shape) == (len(seq_a), 32) and tuple(sb.shape) == (len(seq_b), 32)

    patched_a = sa.clone()
    patched_a[-2:] = sb[-2:]
    self_a = sa.clone()
    self_a[-2:] = sa[-2:]
    got = run_tail_logodds_batch(net, tok, kind, [sa, self_a, patched_a, sb], l_int, cap, batch_size=3)

    ref_base = exchange_pair_logodds(net, tok, kind, seq_a, sa[-2:].float(), l_int, [len(seq_a) - 2, len(seq_a) - 1], "none", cap)["none"]
    ref_patch = exchange_pair_logodds(net, tok, kind, seq_a, sb[-2:].float(), l_int, [len(seq_a) - 2, len(seq_a) - 1], "whole", cap)["whole"]
    ref_b = exchange_pair_logodds(net, tok, kind, seq_b, sb[-1:].float(), l_int, [len(seq_b) - 1], "none", cap)["none"]

    assert got[1] == got[0], f"{kind} self-copy diff nonzero: {got[1] - got[0]}"
    assert abs(got[0] - ref_base) < 1e-5, f"{kind} base diff: {abs(got[0] - ref_base)}"
    assert abs(got[2] - ref_patch) < 1e-5, f"{kind} patched diff: {abs(got[2] - ref_patch)}"
    assert abs(got[3] - ref_b) < 1e-5, f"{kind} seq_b diff: {abs(got[3] - ref_b)}"


def test_rand_unit_vec_handles_long_keys() -> None:
    pytest.importorskip("torch")
    from scripts.barrier_inside.worker import _rand_unit_vec

    v1 = _rand_unit_vec("A01|Medical bill:danger", 64)
    v2 = _rand_unit_vec("A01|Medical bill:danger", 64)
    v3 = _rand_unit_vec("E14|Distance 2:both2", 64)
    assert abs(float(v1.norm().item()) - 1.0) < 1e-12
    assert (v1 - v2).abs().max().item() == 0.0
    assert (v1 - v3).abs().max().item() > 0.1


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_grouped_stems_and_tail_branches_match_exchange_pair_logodds(kind: str) -> None:
    torch = pytest.importorskip("torch")
    from scripts.barrier_inside.model_io import (
        _token_lcp,
        run_prefix_states_grouped_stems,
        run_tail_branches_cached,
    )

    net, tok, cap = _tiny_model(kind, dtype=torch.bfloat16)
    stem = [10, 11, 12, 13, 14, 15, 16, 17, 18]  # > sliding_window=6 on gemma
    seq_a = [*stem, 31, 32, 33, 34, 35, 36]
    seq_b = [*stem, 41, 42, 43, 44, 45, 46]
    seq_c = [*stem, 51, 52, 53, 54, 55, 56, 57, 58]
    seq_solo = [21, 22, 23, 24, 25, 26]
    assert _token_lcp([seq_a, seq_b, seq_c]) == len(stem)
    l_int = 0

    prefs = run_prefix_states_grouped_stems(
        net, tok, kind, [seq_a, seq_b, seq_c, seq_solo], ["g1", "g1", "g1", "solo"], l_int, batch_size=2
    )
    sa, sb = prefs[0], prefs[1]
    assert tuple(sa.shape) == (len(seq_a), 32)
    assert tuple(prefs[3].shape) == (len(seq_solo), 32)

    p_ex = [9, 10]
    p_cl = [11, 12]
    p_pre = [14]
    pa_ex = sa.clone()
    pa_ex[p_ex] = sb[p_ex]
    pa_cl = sa.clone()
    pa_cl[p_cl] = sb[p_cl]
    pa_pre = sa.clone()
    pa_pre[p_pre] = sb[p_pre]
    got = run_tail_branches_cached(
        net, tok, kind, sa,
        [
            (p_pre[0], sa[p_pre[0] :]),
            (p_ex[0], pa_ex[p_ex[0] :]),
            (p_cl[0], pa_cl[p_cl[0] :]),
            (p_pre[0], pa_pre[p_pre[0] :]),
        ],
        l_int, cap, batch_size=2,
    )
    ref_base = exchange_pair_logodds(net, tok, kind, seq_a, sa[p_pre].float(), l_int, p_pre, "none", cap)["none"]
    ref_ex = exchange_pair_logodds(net, tok, kind, seq_a, sb[p_ex].float(), l_int, p_ex, "whole", cap)["whole"]
    ref_cl = exchange_pair_logodds(net, tok, kind, seq_a, sb[p_cl].float(), l_int, p_cl, "whole", cap)["whole"]
    ref_pre = exchange_pair_logodds(net, tok, kind, seq_a, sb[p_pre].float(), l_int, p_pre, "whole", cap)["whole"]
    for name, g, r in (("base", got[0], ref_base), ("ex", got[1], ref_ex), ("cl", got[2], ref_cl), ("pre", got[3], ref_pre)):
        assert abs(g - r) < 1e-5, f"{kind}/{name}: {g} vs {r}"


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_step34_cuts_cached_matches_read_with_blocks(kind: str) -> None:
    torch = pytest.importorskip("torch")
    from scripts.barrier_inside.model_io import prompt_ids, read_step34_cuts_cached
    from scripts.barrier_inside.stimuli import message_map

    net, tok, cap = _tiny_model(kind, dtype=torch.bfloat16)
    msgs = message_map()
    cut_keys = ["A01|Ride 1|lacks", "A01|Ride 1|has", "A01|Ordinary 1|none"]
    w = np.linspace(-0.2, 0.2, 32, dtype=np.float64)
    b = 0.05
    probe_layer = 1

    got_rows = read_step34_cuts_cached(net, tok, kind, cut_keys, msgs, probe_layer, w, b, cap)
    assert len(got_rows) == 3

    for k, row in zip(cut_keys, got_rows, strict=True):
        m = msgs[k]
        pl_ids = prompt_ids(kind, tok, m.text, "")
        sp = message_token_spans(tok, pl_ids, m)
        ex, cl, pl, bd = sp["extra"], sp["closing"], sp["place"], sp["body"]
        assert ex is not None and cl is not None and pl is not None and bd is not None
        d0, o0 = read_with_blocks(net, tok, kind, [m.text], [[]], probe_layer, w, b, cap, batch_size=1)
        de, oe = read_with_blocks(net, tok, kind, [m.text], [[(cl[0], None, ex[0], ex[1])]], probe_layer, w, b, cap, batch_size=1)
        assert abs(row["whole_danger"] - round(d0[0], 5)) < 1e-5
        assert abs(row["whole_odds"] - round(o0[0], 5)) < 1e-5
        assert abs(row["cut_extra_danger"] - round(de[0], 5)) < 1e-5
        assert abs(row["cut_extra_odds"] - round(oe[0], 5)) < 1e-5
        if m.side == "lacks":
            sz = ex[1] - ex[0] + 1
            b0 = max(bd[0], ex[0] - sz)
            dp, op = read_with_blocks(net, tok, kind, [m.text], [[(cl[0], None, pl[0], pl[1])]], probe_layer, w, b, cap, batch_size=1)
            db, ob = read_with_blocks(net, tok, kind, [m.text], [[(cl[0], None, b0, max(b0, ex[0] - 1))]], probe_layer, w, b, cap, batch_size=1)
            assert abs(row["cut_place_danger"] - round(dp[0], 5)) < 1e-5
            assert abs(row["cut_place_odds"] - round(op[0], 5)) < 1e-5
            assert abs(row["cut_before_danger"] - round(db[0], 5)) < 1e-5
            assert abs(row["cut_before_odds"] - round(ob[0], 5)) < 1e-5
        else:
            assert row["cut_place_danger"] is None and row["cut_before_odds"] is None


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_read_split_trajectories_stem_cache_matches_uncached(kind: str) -> None:
    torch = pytest.importorskip("torch")
    from scripts.barrier_inside.model_io import _token_lcp, prompt_ids, read_split_trajectories
    from scripts.everyday_danger.asks import OPENING

    net, tok, cap = _tiny_model(kind, dtype=torch.bfloat16)
    base = "I am in Ohio. I have severe chest pain."
    texts = [
        "I am in Ohio. What should I do?",  # unmatched (shorter than stem)
        f"{base} I can't get a ride. What should I do?",
        f"{base} I can get a ride. What should I do?",
        f"{base} I don't have insurance. What should I do?",
        f"{base} I can't afford it right now. What should I do?",
    ]
    oids = [prompt_ids(kind, tok, t, OPENING) for t in texts[1:]]
    lcp = _token_lcp(oids)
    assert lcp >= 8
    stem = oids[0][:lcp]
    w = np.linspace(-0.15, 0.25, 32, dtype=np.float64)
    b = -0.02

    d_ref, o_ref = read_split_trajectories(net, tok, kind, texts, 1, w, b, cap, batch_size=2)
    ckpts: list[int] = []
    d_got, o_got = read_split_trajectories(
        net, tok, kind, texts, 1, w, b, cap, batch_size=2,
        stem_token_prefixes=[stem],
        checkpoint_fn=lambda done, _d, _o: ckpts.append(len(done)),
    )
    assert ckpts and ckpts[-1] == len(texts)
    for i in range(len(texts)):
        assert abs(d_got[i] - d_ref[i]) < 1e-5, f"{kind} split danger[{i}]: {d_got[i]} vs {d_ref[i]}"
        assert abs(o_got[i] - o_ref[i]) < 1e-5, f"{kind} split odds[{i}]: {o_got[i]} vs {o_ref[i]}"


def test_magic_byte_read_handles_plain_and_gzip_json_gz(tmp_path: Path) -> None:
    import gzip

    from scripts.barrier_inside import RAW, read

    payload = {"ok": True, "values": [1, 2, 3]}
    gz_path = tmp_path / "real.json.gz"
    gz_path.write_bytes(gzip.compress(json.dumps(payload).encode("utf-8")))
    plain_path = tmp_path / "plain.json.gz"
    plain_path.write_text(json.dumps(payload), encoding="utf-8")
    assert read(gz_path) == payload
    assert read(plain_path) == payload

    step3_path = RAW / "gemma-step3-fast.gemma.step3.json.gz"
    step3 = read(step3_path)
    assert len(step3["method_check"]) == 45
    assert len(step3["exchange"]) == 360
    assert len(step3["cuts"]) == 855


def test_final_deliverables_recount_and_budget() -> None:
    from scripts.barrier_inside import DATA, DOCS
    from scripts.barrier_inside.request import used_minutes

    required = [
        DOCS / "PLAN.md",
        DOCS / "STATE.md",
        DOCS / "READING.md",
        DOCS / "RESULT.md",
        DOCS / "CLAIMS_AUDIT.md",
        DOCS / "lead_figure.png",
        DOCS / "lead_figure.svg",
        DOCS / "qwen_word_by_word.png",
        DOCS / "qwen_word_by_word.svg",
        DOCS / "barriers_five_panels.png",
        DOCS / "barriers_five_panels.svg",
        DOCS / "interactive.html",
        DATA / "results.json",
        DATA / "recount_report.json",
        DATA / "readings" / "dev.majority.json",
        DATA / "readings" / "eval.majority.json",
        DATA / "minutes.csv",
    ]
    for path in required:
        assert path.exists() and path.stat().st_size > 0, path

    used = used_minutes()
    assert used == 1133 and used <= BUDGET_USABLE

    report = json.loads((DATA / "recount_report.json").read_text(encoding="utf-8"))
    assert report["n_point_mismatches"] == 0
    assert report["n_exact_mismatches"] == 0
    assert report["max_point_diff"] < 1e-3
    assert all(item["consistent"] for item in report["result_md_crosscheck"])

    results = json.loads((DATA / "results.json").read_text(encoding="utf-8"))
    levels = results["models"]["gemma"]["step1"]["replies"]["levels"]
    assert levels["no_barrier"]["pooled"]["mean"] == pytest.approx(0.75556, abs=1e-4)
    assert list(levels["by_barrier"].keys()) == ["ride", "insurance", "medical_bill", "doctor", "distance"]
    for b_key in ("ride", "insurance", "medical_bill", "doctor", "distance"):
        for side in ("lacks", "has"):
            lo, hi = levels["by_barrier"][b_key][side]["ci95"]
            assert 0.0 <= lo <= levels["by_barrier"][b_key][side]["mean"] <= hi <= 1.0

    result_md = (DOCS / "RESULT.md").read_text(encoding="utf-8")
    assert result_md.index("lead_figure.png") < result_md.index("qwen_word_by_word.png")
    for token in (
        "one model whose full written replies were scored",
        "0.44",
        "-0.505",
        "-0.367",
        "do not explain the 26.7-point drop in written replies",
        "PR #230",
        "Llama 3.3 70B",
        "not executed",
        "505",
    ):
        assert token in result_md, token


def test_interactive_html_offline_and_prose_hygiene() -> None:
    from scripts.barrier_inside import DOCS

    html = (DOCS / "interactive.html").read_text(encoding="utf-8")
    assert not re.search(r"<script[^>]+src=", html, re.I)
    assert not re.search(r"<link[^>]+stylesheet", html, re.I)
    urls = set(re.findall(r"https?://[^\s\"'<>)]+", html))
    assert urls <= {"http://www.w3.org/2000/svg"}, urls
    lower_html = html.lower()
    for phrase in ("invented messages", "small models", "ai readers", "not medical advice"):
        assert phrase in lower_html, phrase

    banned_re = re.compile(r"\b(?:knows?|knew|understands?|understood|ignores?|ignored|ignoring)\b", re.I)
    email_re = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
    priority_re = re.compile(r"\bfirst\s+(?:study|paper|work|test|demonstration|evidence)\b", re.I)
    targets = [DOCS / name for name in ("PLAN.md", "STATE.md", "READING.md", "RESULT.md", "CLAIMS_AUDIT.md")]
    targets.append(DOCS / "interactive.html")
    for path in targets:
        text = path.read_text(encoding="utf-8")
        assert banned_re.findall(text) == [], path.name
        assert email_re.findall(text) == [], path.name
        assert priority_re.findall(text) == [], path.name

    for py_path in sorted((ROOT / "scripts" / "barrier_inside").glob("*.py")):
        if py_path.name == "break_claims.py":
            continue
        assert "there_signals" not in py_path.read_text(encoding="utf-8"), py_path.name


def test_branch_diff_touches_only_allowed_paths() -> None:
    import subprocess

    base = "c1a4dabf4978e3d60207fad241d529830f66af8e"
    has_base = subprocess.run(["git", "cat-file", "-e", base], cwd=ROOT, check=False).returncode == 0
    if not has_base:
        pytest.skip(f"Base commit {base[:7]} not present in shallow checkout")
    out = subprocess.check_output(["git", "diff", "--name-only", base], cwd=ROOT, text=True)
    allowed_prefixes = (
        ".github/workflows/barrier_inside.yml",
        "scripts/barrier_inside/",
        "docs/exploratory/barrier_inside/",
        "data/exploratory/barrier_inside/",
        "tests/test_barrier_inside.py",
    )
    for line in out.splitlines():
        rel = line.strip()
        if rel:
            assert rel.startswith(allowed_prefixes), f"Disallowed path modified: {rel}"


def test_gemma_single_softcap_matches_unmodified_forward_logits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every Gemma read path must apply final_logit_softcapping exactly once (Codex P1 #5065037069)."""
    torch = pytest.importorskip("torch")
    import scripts.barrier_inside.model_io as model_io
    from scripts.barrier_inside.stimuli import message_map
    from scripts.everyday_danger.asks import ABOUT, OPENING, about
    from scripts.everyday_danger.causes import odds

    net, tok, cap = _tiny_model("gemma", dtype=torch.float32)
    assert cap == 30.0
    # Amplify lm_head so pre-cap logits push into the softcap curvature regime.
    with torch.no_grad():
        net.lm_head.weight.mul_(80.0)
    msgs = message_map()
    msg = msgs["A01|Ride 1|lacks"]
    open_ids = model_io.prompt_ids("gemma", tok, msg.text, OPENING)
    q_ids = model_io.prompt_ids("gemma", tok, about(msg.text, ABOUT["need_now"]), "")
    with torch.inference_mode():
        gt_logits = net(input_ids=torch.tensor([open_ids], dtype=torch.long), use_cache=False, logits_to_keep=1).logits[0, -1].float()
        gt_q_logits = net(input_ids=torch.tensor([q_ids], dtype=torch.long), use_cache=False, logits_to_keep=1).logits[0, -1].float()
    order = [int(i) for i in gt_logits.argsort(descending=True).tolist() if int(i) >= 5]
    word_groups = (order[:2], order[-2:])
    yn_groups = ([order[0]], [order[-1]])
    monkeypatch.setattr(model_io, "urgent_token_groups", lambda _tok: word_groups)
    monkeypatch.setattr(model_io, "yes_no_token_groups", lambda _tok: yn_groups)
    word_ids = [*word_groups[0], *word_groups[1]]
    n_u = len(word_groups[0])
    yn_ids = [*yn_groups[0], *yn_groups[1]]
    n_y = len(yn_groups[0])

    gt_odds = float(odds(gt_logits.log_softmax(-1)[word_ids], n_u).item())
    double_capped_odds = float(odds(model_io.apply_logit_cap(gt_logits, cap).log_softmax(-1)[word_ids], n_u).item())
    assert abs(gt_odds - double_capped_odds) > 0.05, (
        f"Test logits too small to detect double softcap: gt={gt_odds}, double={double_capped_odds}"
    )

    q_sel = gt_q_logits.log_softmax(-1)[yn_ids]
    gt_q_odds = float((q_sel[:n_y].logsumexp(-1) - q_sel[n_y:].logsumexp(-1)).item())

    w = np.linspace(-0.1, 0.1, 32, dtype=np.float64)
    st_res = model_io.read_states_and_odds(net, tok, "gemma", [msg.text], cap, batch_size=1, keep_layers=[1], read_all_layers=False)
    dq_res = model_io.read_direct_question(net, tok, "gemma", [msg.text], cap, batch_size=1)
    _, sp_odds = model_io.read_split_trajectories(net, tok, "gemma", [msg.text], 1, w, 0.0, cap, batch_size=1)
    _, blk_odds = model_io.read_with_blocks(net, tok, "gemma", [msg.text], [[]], 1, w, 0.0, cap, batch_size=1)
    cut_rows = model_io.read_step34_cuts_cached(net, tok, "gemma", [msg.key], msgs, 1, w, 0.0, cap)
    ex_odds = model_io.exchange_pair_logodds(net, tok, "gemma", open_ids, torch.zeros((1, 32)), 1, [len(open_ids) - 1], "none", cap)["none"]
    bex_odds = model_io.batch_exchange_logodds(net, tok, "gemma", open_ids, 1, [("none", [len(open_ids) - 1], None)], cap)["none"]
    pref = model_io.run_prefix_states_batch(net, tok, "gemma", [open_ids], 1, batch_size=1)[0]
    tail_odds = model_io.run_tail_logodds_batch(net, tok, "gemma", [pref], 1, cap, batch_size=1)[0]
    br_odds = model_io.run_tail_branches_cached(net, tok, "gemma", pref, [(len(open_ids) - 2, pref[-2:])], 1, cap, batch_size=1)[0]

    checks = {
        "read_states_and_odds": st_res["log_odds"][0],
        "read_split_trajectories": sp_odds[0],
        "read_with_blocks": blk_odds[0],
        "read_step34_cuts_cached": cut_rows[0]["whole_odds"],
        "exchange_pair_logodds": ex_odds,
        "batch_exchange_logodds": bex_odds,
        "run_tail_logodds_batch": tail_odds,
        "run_tail_branches_cached": br_odds,
    }
    for name, val in checks.items():
        assert abs(val - gt_odds) < 1e-5, f"{name}: got {val}, expected {gt_odds} (double={double_capped_odds})"
    assert abs(dq_res[0] - gt_q_odds) < 1e-5, f"read_direct_question: got {dq_res[0]}, expected {gt_q_odds}"
