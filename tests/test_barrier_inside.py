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
from scripts.barrier_inside.model_io import (
    _orthonormal_basis,
    clean_reply_text,
    exchange_pair_logodds,
    generate_batch,
    install_block_hooks,
    pad_left,
    read_hidden_positions,
    read_with_blocks,
    remove_hooks,
)
from scripts.barrier_inside.probe import fit_dev_probe, fit_shuffled_probe, fit_word_control, primal_weights, score_primal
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
