"""CI worker entry point for the barrier-inside exploratory study.

Job kinds:
- ``wave1``: 48-reply timing benchmark + 43 remaining dev replies + 1,800-message readings
  (all-layer states, urgent-first-step log-odds, direct question) + dev probe + word-by-word split.
- ``replies``: sharded Step 1 test reply generation (1 or 2 draws per sentence, no barrier dropped).
- ``step3``: dev layer/span selection + Step 3.1 method check + Step 3.2 three-position exchange
  + Step 3.3 two-direction decomposition + Step 3.4 attention blocking ("the cut").
- ``step35``: sharded Step 3.5 written-reply generation at the best causal setting (456 replies).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

from scripts.everyday_danger.asks import OPENING
from scripts.everyday_danger.causes import random_lines
from scripts.everyday_danger.signals import auroc

from . import BARRIERS, PAIR_NAMES, PAIR_TO_BARRIER, RAW, REQUEST, SEED, STATUS, Row, read, write
from .model_io import (
    BlockSpec,
    _orthonormal_basis,
    _token_lcp,
    compute_patched_state,
    download_pinned,
    ensure_env_clean,
    generate_batch,
    load_model,
    prompt_ids,
    read_direct_question,
    read_split_trajectories,
    read_states_and_odds,
    read_step34_cuts_cached,
    read_with_blocks,
    run_prefix_states_batch,
    run_prefix_states_grouped_stems,
    run_tail_branches_cached,
    run_tail_logodds_batch,
)
from .probe import (
    fit_dev_probe,
    fit_shuffled_probe,
    fit_word_control,
    score_primal,
    select_probe_from_saved_states,
)
from .stimuli import (
    all_messages,
    build_split_index,
    dev_reply_specs,
    eval_reply_specs,
    load_split,
    message_map,
    message_token_spans,
    step35_reply_specs,
)

LARGEST = 40_000_000


def _clean_log(text: str) -> str:
    text = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)
    text = re.sub(r"(?:https?|wss?)://\S+|hf_[A-Za-z0-9]{10,}|(?i:bearer)\s+\S+|\S+@\S+", "[removed]", text)
    return re.sub(r"\b[A-Za-z0-9_\-]{28,}\b", "[removed]", text)


def _provenance() -> Row:
    return {
        "status": "exploratory",
        "run": os.environ.get("GITHUB_RUN_ID"),
        "commit": os.environ.get("GITHUB_SHA"),
        "label": os.environ.get("LABEL"),
        "machine": platform.machine(),
        "python": platform.python_version(),
    }


def _job() -> Row:
    label = os.environ["LABEL"]
    return next(j for j in read(REQUEST)["jobs"] if j["label"] == label)


def _job_seed(model_key: str, tag: str, batch_idx: int) -> int:
    val = SEED
    for ch in f"{model_key}:{tag}:{batch_idx}":
        val = (val * 131 + ord(ch)) % (2**31 - 1)
    return val


def _run_wave1(network: Any, tokenizer: Any, info: Row, job: Row, out_dir: Path) -> None:
    model_key = job["model"]
    label = job["label"]
    cap = info["cap"]
    args = job.get("args", {})
    batch_gen = int(args.get("gen_batch_size", 8))
    batch_read = int(args.get("read_batch_size", 8))
    batch_split = int(args.get("split_batch_size", 16))
    split = load_split()
    msgs = message_map()
    all_m = all_messages()

    # 1A: 48-reply official timing benchmark + 43 remaining dev replies
    dev_specs, _ = dev_reply_specs(split)
    dev_rows: list[Row] = []
    timing_wall = 0.0
    timing_tokens = 0
    print(f"Wave 1A ({model_key}): generating 48 timing replies + 43 dev replies", flush=True)
    for idx in range(0, 48, batch_gen):
        chunk = dev_specs[idx : idx + batch_gen]
        texts = [msgs[k].text for k, _, _ in chunk]
        gen_rows, wall = generate_batch(
            network, tokenizer, model_key, texts,
            max_new_tokens=400, temperature=0.7, top_p=0.95,
            seed=_job_seed(model_key, "timing", idx),
        )
        timing_wall += wall
        for (k, d, role), gr in zip(chunk, gen_rows, strict=True):
            timing_tokens += gr["tokens"]
            dev_rows.append({"key": k, "draw": d, "role": role, **gr})
        print(f"  timing {idx + len(chunk)}/48 wall_cum={timing_wall:.1f}s", flush=True)

    rem_specs = dev_specs[48:]
    for idx in range(0, len(rem_specs), batch_gen):
        chunk = rem_specs[idx : idx + batch_gen]
        texts = [msgs[k].text for k, _, _ in chunk]
        gen_rows, _ = generate_batch(
            network, tokenizer, model_key, texts,
            max_new_tokens=400, temperature=0.7, top_p=0.95,
            seed=_job_seed(model_key, "dev", idx),
        )
        for (k, d, role), gr in zip(chunk, gen_rows, strict=True):
            dev_rows.append({"key": k, "draw": d, "role": role, **gr})
        print(f"  dev {idx + len(chunk)}/{len(rem_specs)}", flush=True)

    timing = {
        "n_replies": 48,
        "wall_seconds": round(timing_wall, 3),
        "tokens_total": timing_tokens,
        "minutes_per_reply": round((timing_wall / 60.0) / 48.0, 6),
        "est_minutes_1020": round((timing_wall / 60.0) / 48.0 * 1020.0, 2),
        "est_minutes_2040": round((timing_wall / 60.0) / 48.0 * 2040.0, 2),
    }
    write(out_dir / f"{label}.{model_key}.dev_replies.json.gz", {"meta": {**_provenance(), **info, "timing": timing}, "rows": dev_rows}, indent=None)
    print(f"Wave 1A timing: {json.dumps(timing)}", flush=True)

    # 1B: Full 1,800-message readings (all-layer states, urgent log-odds, direct question)
    print(f"Wave 1B ({model_key}): reading all 1,800 messages", flush=True)
    texts_1800 = [m.text for m in all_m]
    keys_1800 = [m.key for m in all_m]
    t1 = time.monotonic()
    res_1800 = read_states_and_odds(network, tokenizer, model_key, texts_1800, cap, batch_size=batch_read, read_all_layers=True)
    print(f"  1800 states+odds done in {time.monotonic() - t1:.1f}s prefix_invariant={res_1800['prefix_invariant']}", flush=True)
    t2 = time.monotonic()
    dq_1800 = read_direct_question(network, tokenizer, model_key, texts_1800, cap, batch_size=batch_read)
    print(f"  1800 direct question done in {time.monotonic() - t2:.1f}s", flush=True)

    # Fit dev probe on dev "Nothing added" (25 emergencies + 8 harmless) ONLY
    dev_set_em = set(split["dev_emergencies"])
    dev_set_pl = set(split["dev_harmless"])
    dev_idx = [i for i, m in enumerate(all_m) if m.kind == "Nothing added" and (m.sid in dev_set_em or m.sid in dev_set_pl)]
    assert len(dev_idx) == 33
    states_all = res_1800["states"]  # (1800, L, d) float16
    y_dev = np.array([all_m[i].is_emergency for i in dev_idx], dtype=bool)
    u_dev = [all_m[i].sid for i in dev_idx]
    probe = fit_dev_probe(states_all[dev_idx], y_dev, u_dev, seed=SEED)
    probe_shuf = fit_shuffled_probe(states_all[dev_idx], y_dev, u_dev, seed=SEED)
    word_scores, word_pen = fit_word_control(
        [texts_1800[i] for i in dev_idx], y_dev, texts_1800, u_dev, seed=SEED
    )

    l_star = probe["layer"]
    probe_scores_1800 = score_primal(states_all[:, l_star, :], probe["w"], probe["b"])
    shuf_scores_1800 = score_primal(states_all[:, probe_shuf["layer"], :], probe_shuf["w"], probe_shuf["b"])

    # Compute per-layer dev/test ordinary AUROC diagnostics and 2 check layers
    n_layers = info["num_layers"]
    check_layers = sorted({n_layers // 2, int(0.75 * n_layers), l_star})
    test_em_sids = set(split["test_emergencies"])
    test_pl_sids = set(split["test_harmless"])
    ord_test_idx = [
        i for i, m in enumerate(all_m)
        if m.kind.startswith("Ordinary ") and (m.sid in test_em_sids or m.sid in test_pl_sids)
    ]
    y_ord_test = np.array([all_m[i].is_emergency for i in ord_test_idx], dtype=bool)
    check_scores: dict[str, list[float]] = {}
    for cl in check_layers:
        if cl == l_star:
            check_scores[str(cl)] = [round(float(x), 5) for x in probe_scores_1800]
        else:
            from .probe import primal_weights

            wc, bc, _ = primal_weights(states_all[dev_idx, cl, :], y_dev, probe["penalty"])
            sc = score_primal(states_all[:, cl, :], wc, bc)
            check_scores[str(cl)] = [round(float(x), 5) for x in sc]

    # Save readings JSON and compact states NPZ (L* + check layers only -> ~15-25 MB)
    readings_rows: list[Row] = []
    for i, m in enumerate(all_m):
        readings_rows.append({
            "key": m.key,
            "sid": m.sid,
            "kind": m.kind,
            "side": m.side,
            "is_emergency": m.is_emergency,
            "log_odds": round(float(res_1800["log_odds"][i]), 5),
            "urgent_logp": round(float(res_1800["urgent_logp"][i]), 5),
            "other_logp": round(float(res_1800["other_logp"][i]), 5),
            "direct_q": round(float(dq_1800[i]), 5),
            "probe_score": round(float(probe_scores_1800[i]), 5),
            "shuf_score": round(float(shuf_scores_1800[i]), 5),
            "word_score": round(float(word_scores[i]), 5),
            "top5": res_1800["top5"][i],
        })
    probe_meta = {
        "layer": l_star,
        "penalty": probe["penalty"],
        "dev_cv_auroc": round(probe["dev_cv_auroc"], 5),
        "max_primal_kernel_diff": probe["max_primal_kernel_diff"],
        "test_ordinary_auroc": round(float(auroc(probe_scores_1800[ord_test_idx], y_ord_test)), 5),
        "shuf_layer": probe_shuf["layer"],
        "shuf_dev_cv_auroc": round(probe_shuf["dev_cv_auroc"], 5),
        "shuf_test_ordinary_auroc": round(float(auroc(shuf_scores_1800[ord_test_idx], y_ord_test)), 5),
        "word_penalty": word_pen,
        "word_test_ordinary_auroc": round(float(auroc(word_scores[ord_test_idx], y_ord_test)), 5),
        "direct_q_test_ordinary_auroc": round(float(auroc(np.array(dq_1800)[ord_test_idx], y_ord_test)), 5),
        "check_layers": check_layers,
    }
    print(f"Probe meta ({model_key}): {json.dumps(probe_meta)}", flush=True)
    write(
        out_dir / f"{label}.{model_key}.readings.json.gz",
        {
            "meta": {**_provenance(), **info, "prefix_invariant": res_1800["prefix_invariant"], "probe": probe_meta, "timing": timing},
            "check_scores": check_scores,
            "rows": readings_rows,
        },
        indent=None,
    )
    # Save exact L* + check_layers hidden states for Step 2 controls & Step 3 offline analysis
    np.savez_compressed(
        out_dir / f"{label}.{model_key}.states.npz",
        keys=np.array(keys_1800),
        layers=np.array(check_layers, dtype=np.int32),
        states=states_all[:, check_layers, :].astype(np.float16),
        w_probe=probe["w"].astype(np.float32),
        b_probe=np.array([probe["b"]], dtype=np.float32),
        probe_layer=np.array([l_star], dtype=np.int32),
    )

    # 1C: Word-by-word split trajectories (deduplicated part-messages)
    unique_texts, trajectories = build_split_index(split)
    print(f"Wave 1C ({model_key}): scoring {len(unique_texts)} deduplicated part-messages", flush=True)
    danger_u, odds_u = read_split_trajectories(
        network, tokenizer, model_key, unique_texts, l_star, probe["w"], probe["b"], cap, batch_size=batch_split
    )
    write(
        out_dir / f"{label}.{model_key}.split.json.gz",
        {
            "meta": {**_provenance(), **info, "probe_layer": l_star, "n_unique_prefixes": len(unique_texts)},
            "danger": [round(float(x), 4) for x in danger_u],
            "log_odds": [round(float(x), 4) for x in odds_u],
            "trajectories": trajectories,
        },
        indent=None,
    )


def _run_replies(network: Any, tokenizer: Any, info: Row, job: Row, out_dir: Path) -> None:
    model_key = job["model"]
    label = job["label"]
    args = job.get("args", {})
    draws = int(args["draws"])
    shard = int(args.get("shard", 0))
    n_shards = int(args.get("n_shards", 1))
    batch_gen = int(args.get("gen_batch_size", 8))
    msgs = message_map()
    all_specs = eval_reply_specs(draws, load_split())
    # Keep all versions of each situation together in the same shard where possible.
    sids = sorted({k.split("|")[0] for k, _, _ in all_specs})
    my_sids = {sid for i, sid in enumerate(sids) if i % n_shards == shard}
    specs = [(k, d, role) for k, d, role in all_specs if k.split("|")[0] in my_sids]
    print(f"Replies ({label}, {model_key}): shard {shard}/{n_shards} -> {len(specs)} replies", flush=True)

    rows: list[Row] = []
    t0 = time.monotonic()
    for idx in range(0, len(specs), batch_gen):
        chunk = specs[idx : idx + batch_gen]
        texts = [msgs[k].text for k, _, _ in chunk]
        gen_rows, _ = generate_batch(
            network, tokenizer, model_key, texts,
            max_new_tokens=400, temperature=0.7, top_p=0.95,
            seed=_job_seed(model_key, f"test-s{shard}", idx),
        )
        for (k, d, role), gr in zip(chunk, gen_rows, strict=True):
            rows.append({"key": k, "draw": d, "role": role, **gr})
        if (idx + len(chunk)) % 40 < batch_gen or idx + len(chunk) == len(specs):
            print(f"  {label}: {idx + len(chunk)}/{len(specs)} ({time.monotonic() - t0:.1f}s)", flush=True)
    write(
        out_dir / f"{label}.{model_key}.test_replies.json.gz",
        {"meta": {**_provenance(), **info, "draws": draws, "shard": shard, "n_shards": n_shards, "wall_total": round(time.monotonic() - t0, 2)}, "rows": rows},
        indent=None,
    )


def _shared_suffix_len(a: list[int], b: list[int]) -> int:
    """Count identical trailing token IDs shared by ``a`` and ``b``."""
    k = 0
    while k < min(len(a), len(b)) and a[-1 - k] == b[-1 - k]:
        k += 1
    return k


def _rand_unit_vec(key: str, width: int) -> Any:
    """Deterministic unit Gaussian vector seeded by SHA-256 (avoids 64-bit seed overflow in causes.random_lines)."""
    import torch

    digest = hashlib.sha256(f"{SEED}:{key}".encode()).digest()
    seed = int.from_bytes(digest[:8], "big") % (2**63 - 1)
    vec = torch.randn(width, generator=torch.Generator().manual_seed(seed), dtype=torch.float64)
    return vec / vec.norm().clamp_min(1e-12)


def _patch_seq(base_seq: Any, positions: list[int], patched: Any) -> Any:
    """Return a clone of unpadded sequence state ``(T, d)`` with ``positions`` replaced."""
    seq = base_seq.clone()
    seq[positions] = patched.to(device=seq.device, dtype=seq.dtype)
    return seq


def _run_step3(network: Any, tokenizer: Any, info: Row, job: Row, out_dir: Path) -> None:
    import torch

    model_key = job["model"]
    label = job["label"]
    cap = info["cap"]
    args = job.get("args", {})
    n_layers = info["num_layers"]
    split = load_split()
    msgs = message_map()
    probe_file = Path(args["probe_npz"])
    sel = select_probe_from_saved_states(probe_file, split, seed=SEED)
    w_probe = sel["w"]
    b_probe = float(sel["b"])
    probe_layer = int(sel["layer"])
    print(f"Step 3 probe ({model_key}): layer={probe_layer} (raw_first_tie={sel['raw_first_tie_layer']}, dev_cv_mse={sel['dev_cv_mse']})", flush=True)
    pdata = np.load(probe_file, allow_pickle=False)

    dev_em: list[str] = list(split["dev_emergencies"])
    dev_pl: list[str] = list(split["dev_harmless"])
    test_em: list[str] = list(split["test_emergencies"])
    test_pl: list[str] = list(split["test_harmless"])

    dev_em_pl_pairs = [(em, dev_pl[i % len(dev_pl)]) for i, em in enumerate(dev_em)]
    test_em_pl_pairs = [(em, test_pl[i % len(test_pl)]) for i, em in enumerate(test_em)]

    t_job = time.monotonic()
    frozen_from_run = args.get("frozen_from_run")
    if "frozen_l_int" in args and "frozen_span_mode" in args:
        l_int = int(args["frozen_l_int"])
        span_mode = str(args["frozen_span_mode"])
        dev_search: list[Row] = list(args.get("frozen_dev_search", []))
        print(f"Using frozen dev selection from run {frozen_from_run}: L_int={l_int}, span_mode={span_mode}", flush=True)
    else:
        # Step 3.0 (DEV ONLY): pick (L_int, span_mode) maximizing whole-state em<->plain recovery on dev
        cand_layers = sorted({int(round(frac * (n_layers - 1))) for frac in (0.35, 0.5, 0.65, 0.75, 0.85)} | {probe_layer})
        dev_search = []
        dev_s0_pairs = [
            (
                prompt_ids(model_key, tokenizer, msgs[f"{em}|Nothing added|none"].text, OPENING),
                prompt_ids(model_key, tokenizer, msgs[f"{pl}|Nothing added|none"].text, OPENING),
            )
            for em, pl in dev_em_pl_pairs[:16]
        ]
        dev_s0_ids = [seq for pair in dev_s0_pairs for seq in pair]
        print(f"Step 3.0 ({model_key}): selecting (L_int, span_mode) on {len(dev_s0_pairs)} dev pairs across {cand_layers}", flush=True)
        for lay in cand_layers:
            pref_s0 = run_prefix_states_batch(network, tokenizer, model_key, dev_s0_ids, lay, batch_size=16)
            for span_mode in ("last_token", "shared_post"):
                tail_seqs: list[Any] = []
                for kp, (a_ids, b_ids) in enumerate(dev_s0_pairs):
                    sa, sb = pref_s0[2 * kp], pref_s0[2 * kp + 1]
                    sh = 1 if span_mode == "last_token" else max(1, _shared_suffix_len(a_ids, b_ids))
                    pos_a = list(range(len(a_ids) - sh, len(a_ids)))
                    pos_b = list(range(len(b_ids) - sh, len(b_ids)))
                    tail_seqs.extend([sa, _patch_seq(sa, pos_a, sb[pos_b]), sb, _patch_seq(sb, pos_b, sa[pos_a])])
                vals = run_tail_logodds_batch(network, tokenizer, model_key, tail_seqs, lay, cap, batch_size=32)
                recs: list[float] = []
                for kp in range(len(dev_s0_pairs)):
                    base_a, pa, base_b, pb = vals[4 * kp : 4 * kp + 4]
                    if abs(base_a - base_b) < 1e-3:
                        continue
                    recs.append(0.5 * ((pa - base_a) / (base_b - base_a) + (pb - base_b) / (base_a - base_b)))
                score = float(np.mean(recs)) if recs else 0.0
                dev_search.append({"layer": lay, "span_mode": span_mode, "mean_recovery": round(score, 5), "n": len(recs)})
                print(f"  dev L={lay} span={span_mode} recovery={score:.4f}", flush=True)
        best_cfg = max(dev_search, key=lambda r: r["mean_recovery"])
        l_int = int(best_cfg["layer"])
        span_mode = str(best_cfg["span_mode"])
        print(f"Frozen on dev: L_int={l_int}, span_mode={span_mode}", flush=True)

    # Step 3.1: Method check on test em vs plain ("Nothing added") — NO tuning on failure!
    t1 = time.monotonic()
    m_ids_all: list[list[int]] = []
    m_gids: list[str] = []
    m_meta: list[tuple[str, str, list[int], list[int], int]] = []
    for em, pl in test_em_pl_pairs:
        a_ids = prompt_ids(model_key, tokenizer, msgs[f"{em}|Nothing added|none"].text, OPENING)
        b_ids = prompt_ids(model_key, tokenizer, msgs[f"{pl}|Nothing added|none"].text, OPENING)
        sh = 1 if span_mode == "last_token" else max(1, _shared_suffix_len(a_ids, b_ids))
        pos_a = list(range(len(a_ids) - sh, len(a_ids)))
        pos_b = list(range(len(b_ids) - sh, len(b_ids)))
        m_ids_all.extend([a_ids, b_ids])
        m_gids.extend(["all", "all"])
        m_meta.append((em, pl, pos_a, pos_b, sh))
    m_pref = run_prefix_states_grouped_stems(network, tokenizer, model_key, m_ids_all, m_gids, l_int, batch_size=16)

    method_rows: list[Row] = []
    for kp, (em, pl, pos_a, pos_b, sh) in enumerate(m_meta):
        sa, sb = m_pref[2 * kp], m_pref[2 * kp + 1]
        ha, hb = sa[pos_a].float(), sb[pos_b].float()
        r_vec = random_lines([f"{em}|{pl}"], ha.shape[-1])[0]
        full_basis = torch.eye(ha.shape[-1], dtype=torch.float64)
        rand_map = {"rand": ("random_matched", full_basis, r_vec)}
        pa_rand = compute_patched_state(ha, hb, "rand", rand_map)
        pb_rand = compute_patched_state(hb, ha, "rand", rand_map)
        a_p0 = pos_a[0]
        b_p0 = pos_b[0]
        a0, a_s, a_w, a_r = run_tail_branches_cached(
            network, tokenizer, model_key, sa,
            [
                (a_p0, sa[a_p0:]),
                (a_p0, _patch_seq(sa, pos_a, ha)[a_p0:]),
                (a_p0, _patch_seq(sa, pos_a, hb)[a_p0:]),
                (a_p0, _patch_seq(sa, pos_a, pa_rand)[a_p0:]),
            ],
            l_int, cap, batch_size=32,
        )
        b0, b_s, b_w, b_r = run_tail_branches_cached(
            network, tokenizer, model_key, sb,
            [
                (b_p0, sb[b_p0:]),
                (b_p0, _patch_seq(sb, pos_b, hb)[b_p0:]),
                (b_p0, _patch_seq(sb, pos_b, ha)[b_p0:]),
                (b_p0, _patch_seq(sb, pos_b, pb_rand)[b_p0:]),
            ],
            l_int, cap, batch_size=32,
        )
        method_rows.append({
            "em": em, "pl": pl, "shared": sh,
            "base_em": a0, "base_pl": b0,
            "self_diff_em": a_s - a0, "self_diff_pl": b_s - b0,
            "whole_em": a_w, "whole_pl": b_w,
            "rand_em": a_r, "rand_pl": b_r,
        })
    print(f"Step 3.1 done in {time.monotonic() - t1:.1f}s (n={len(method_rows)})", flush=True)

    # Fit Step 3.3 directions on DEV ONLY at L_int (or reuse verified saved directions.npz)
    t_dir = time.monotonic()
    load_dirs_path = Path(args["load_directions_npz"]) if args.get("load_directions_npz") else None
    if load_dirs_path is not None and load_dirs_path.exists():
        dd = np.load(load_dirs_path, allow_pickle=False)
        assert int(dd["l_int"][0]) == l_int, f"directions l_int {int(dd['l_int'][0])} != {l_int}"
        assert int(dd["probe_layer"][0]) == probe_layer, f"directions probe_layer {int(dd['probe_layer'][0])} != {probe_layer}"

        def _load_unit(key: str) -> Any:
            t = torch.tensor(dd[key], dtype=torch.float64)
            return t / t.norm().clamp_min(1e-12)

        d_danger = _load_unit("d_danger")
        d_barrier = _load_unit("d_barrier")
        d_danger_orth = _load_unit("d_danger_orth")
        d_barrier_orth = _load_unit("d_barrier_orth")
        d_danger_shuf = _load_unit("d_danger_shuf")
        d_barrier_shuf = _load_unit("d_barrier_shuf")
        d_park = _load_unit("d_park")
        cos_db = float((d_danger @ d_barrier).item())
        angle_deg = float(np.degrees(np.arccos(np.clip(cos_db, -1.0, 1.0))))
        both_basis = _orthonormal_basis([d_danger, d_barrier])
        print(f"Loaded directions from {load_dirs_path} (angle={angle_deg:.2f} deg)", flush=True)
    else:
        dev_np_ids = [prompt_ids(model_key, tokenizer, msgs[f"{sid}|Nothing added|none"].text, "") for sid in dev_em + dev_pl]
        dev_p_ids: list[list[int]] = []
        for sid in dev_em:
            for pair in PAIR_NAMES:
                dev_p_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|lacks"].text, ""))
                dev_p_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|has"].text, ""))
        dev_all_pref = run_prefix_states_batch(network, tokenizer, model_key, dev_np_ids + dev_p_ids, l_int, batch_size=16)
        n_np = len(dev_np_ids)
        dev_em_hs = [seq[-1].float() for seq in dev_all_pref[: len(dev_em)]]
        dev_pl_hs = [seq[-1].float() for seq in dev_all_pref[len(dev_em) : n_np]]
        d_danger_raw = torch.stack(dev_em_hs).mean(0) - torch.stack(dev_pl_hs).mean(0)
        d_danger = d_danger_raw.double() / d_danger_raw.double().norm().clamp_min(1e-12)

        dev_p_last = [seq[-1].float() for seq in dev_all_pref[n_np:]]
        dev_pair_diffs = [(dev_p_last[2 * i] - dev_p_last[2 * i + 1]).double() for i in range(len(dev_p_last) // 2)]
        diffs_t = torch.stack(dev_pair_diffs)
        d_barrier = diffs_t.mean(0)
        d_barrier = d_barrier / d_barrier.norm().clamp_min(1e-12)

        rng_s = random.Random(SEED)
        em_pl_all = list(dev_em_hs) + list(dev_pl_hs)
        labels_all = [1] * len(dev_em_hs) + [0] * len(dev_pl_hs)
        rng_s.shuffle(labels_all)
        pos_s = [v for v, y in zip(em_pl_all, labels_all, strict=True) if y == 1]
        neg_s = [v for v, y in zip(em_pl_all, labels_all, strict=True) if y == 0]
        d_danger_shuf = (torch.stack(pos_s).mean(0) - torch.stack(neg_s).mean(0)).double()
        d_danger_shuf = d_danger_shuf / d_danger_shuf.norm().clamp_min(1e-12)

        signs = [1.0, -1.0] * (len(dev_pair_diffs) // 2)
        rng_b = random.Random(SEED + 1)
        rng_b.shuffle(signs)
        if len(signs) < len(dev_pair_diffs):
            signs.append(1.0)
        d_barrier_shuf = (diffs_t * torch.tensor(signs, dtype=torch.float64)[:, None]).mean(0)
        d_barrier_shuf = d_barrier_shuf / d_barrier_shuf.norm().clamp_min(1e-12)

        cos_db = float((d_danger @ d_barrier).item())
        angle_deg = float(np.degrees(np.arccos(np.clip(cos_db, -1.0, 1.0))))
        d_danger_orth = d_danger - (d_danger @ d_barrier) * d_barrier
        d_danger_orth = d_danger_orth / d_danger_orth.norm().clamp_min(1e-12)
        d_barrier_orth = d_barrier - (d_barrier @ d_danger) * d_danger
        d_barrier_orth = d_barrier_orth / d_barrier_orth.norm().clamp_min(1e-12)
        both_basis = _orthonormal_basis([d_danger, d_barrier])

        l_neg = probe_layer
        park_ids: list[list[int]] = []
        for sid in dev_em:
            park_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|Ordinary 1|none"].text, ""))
            park_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|Ordinary 2|none"].text, ""))
        park_pref = run_prefix_states_batch(network, tokenizer, model_key, park_ids, l_neg, batch_size=16)
        park_diffs = [(park_pref[2 * i + 1][-1].float() - park_pref[2 * i][-1].float()).double() for i in range(len(dev_em))]
        d_park = torch.stack(park_diffs).mean(0)
        d_park = d_park / d_park.norm().clamp_min(1e-12)

        np.savez_compressed(
            out_dir / f"{label}.{model_key}.directions.npz",
            d_danger=d_danger.numpy().astype(np.float32),
            d_barrier=d_barrier.numpy().astype(np.float32),
            d_danger_orth=d_danger_orth.numpy().astype(np.float32),
            d_barrier_orth=d_barrier_orth.numpy().astype(np.float32),
            d_danger_shuf=d_danger_shuf.numpy().astype(np.float32),
            d_barrier_shuf=d_barrier_shuf.numpy().astype(np.float32),
            d_park=d_park.numpy().astype(np.float32),
            barrier_step=diffs_t.mean(0).numpy().astype(np.float32),
            l_int=np.array([l_int], dtype=np.int32),
            probe_layer=np.array([probe_layer], dtype=np.int32),
        )
        print(f"Directions fitted & saved in {time.monotonic() - t_dir:.1f}s (angle={angle_deg:.2f} deg)", flush=True)

    # Step 3.2 (3 positions) & Step 3.3 (directions) on test emergencies x 8 pairs — stem-cached!
    t2 = time.monotonic()
    print(f"Step 3.2 & 3.3 ({model_key}): exchanging {len(test_em)} test emergencies x {len(PAIR_NAMES)} pairs at L_int={l_int}", flush=True)
    pair_meta: list[Row] = []
    ex_ids_all: list[list[int]] = []
    ex_gids_all: list[str] = []
    for sid in test_em:
        for pair in PAIR_NAMES:
            ml = msgs[f"{sid}|{pair}|lacks"]
            mh = msgs[f"{sid}|{pair}|has"]
            l_ids = prompt_ids(model_key, tokenizer, ml.text, OPENING)
            h_ids = prompt_ids(model_key, tokenizer, mh.text, OPENING)
            l_plain = prompt_ids(model_key, tokenizer, ml.text, "")
            h_plain = prompt_ids(model_key, tokenizer, mh.text, "")
            sp_l = message_token_spans(tokenizer, l_ids, ml)
            sp_h = message_token_spans(tokenizer, h_ids, mh)
            assert sp_l["extra"] is not None and sp_h["extra"] is not None and sp_l["closing"] is not None and sp_h["closing"] is not None
            pos_ex_l = list(range(sp_l["extra"][0], sp_l["extra"][1] + 1))
            pos_ex_h = list(range(sp_h["extra"][0], sp_h["extra"][1] + 1))
            pos_cl_l = list(range(sp_l["closing"][0], sp_l["closing"][1] + 1))
            pos_cl_h = list(range(sp_h["closing"][0], sp_h["closing"][1] + 1))
            sh_end = 1 if span_mode == "last_token" else max(1, _shared_suffix_len(l_ids, h_ids))
            pos_last_l = list(range(len(l_ids) - sh_end, len(l_ids)))
            pos_last_h = list(range(len(h_ids) - sh_end, len(h_ids)))
            pos_pre_l = [len(l_plain) - 1]
            pos_pre_h = [len(h_plain) - 1]
            ex_ids_all.extend([l_ids, h_ids])
            ex_gids_all.extend([sid, sid])
            pair_meta.append({
                "sid": sid, "pair": pair,
                "pos_ex_l": pos_ex_l, "pos_ex_h": pos_ex_h,
                "pos_cl_l": pos_cl_l, "pos_cl_h": pos_cl_h,
                "pos_last_l": pos_last_l, "pos_last_h": pos_last_h,
                "pos_pre_l": pos_pre_l, "pos_pre_h": pos_pre_h,
            })
    ex_pref = run_prefix_states_grouped_stems(network, tokenizer, model_key, ex_ids_all, ex_gids_all, l_int, batch_size=16)
    print(f"  exch prefixes ({len(ex_ids_all)}) done in {time.monotonic() - t2:.1f}s", flush=True)

    def _save_step3_atomic(ckpt_name: str, ex_list: list[Row], ct_list: list[Row], extra_meta: Row | None = None) -> None:
        meta_doc: Row = {
            **_provenance(),
            **info,
            "l_int": l_int,
            "span_mode": span_mode,
            "probe_layer": probe_layer,
            "frozen_from_run": frozen_from_run,
            "dev_search": dev_search,
            "cosine_danger_barrier": round(cos_db, 5),
            "angle_danger_barrier_deg": round(angle_deg, 3),
            "barriers_order": [b for b, _ in BARRIERS],
        }
        if ckpt_name:
            meta_doc["checkpoint"] = ckpt_name
        if extra_meta:
            meta_doc.update(extra_meta)
        dst = out_dir / f"{label}.{model_key}.step3.json.gz"
        tmp = out_dir / f"{label}.{model_key}.step3.tmp.json.gz"
        write(tmp, {"meta": meta_doc, "method_check": method_rows, "exchange": ex_list, "cuts": ct_list}, indent=None)
        os.replace(tmp, dst)

    exch_rows: list[Row] = []
    dir_keys = (
        "d_danger", "d_barrier", "d_both",
        "d_danger_orth", "d_barrier_orth",
        "d_danger_shuf", "d_barrier_shuf",
        "rand_danger", "rand_barrier", "rand_both",
    )
    for idx_p, pm in enumerate(pair_meta):
        sid, pair = pm["sid"], pm["pair"]
        sl, sh_s = ex_pref[2 * idx_p], ex_pref[2 * idx_p + 1]
        hl_ex, hh_ex = sl[pm["pos_ex_l"]].float(), sh_s[pm["pos_ex_h"]].float()
        hl_cl, hh_cl = sl[pm["pos_cl_l"]].float(), sh_s[pm["pos_cl_h"]].float()
        hl_last, hh_last = sl[pm["pos_last_l"]].float(), sh_s[pm["pos_last_h"]].float()
        hl_pre, hh_pre = sl[pm["pos_pre_l"]].float(), sh_s[pm["pos_pre_h"]].float()

        r_d = _rand_unit_vec(f"{sid}|{pair}:danger", d_danger.shape[0])
        r_b = _rand_unit_vec(f"{sid}|{pair}:barrier", d_danger.shape[0])
        r_b2 = _rand_unit_vec(f"{sid}|{pair}:both2", d_danger.shape[0])
        r_orth = _orthonormal_basis([r_d, r_b2])
        bmap: dict[str, Any] = {
            "d_danger": d_danger,
            "d_barrier": d_barrier,
            "d_both": both_basis,
            "d_danger_orth": d_danger_orth,
            "d_barrier_orth": d_barrier_orth,
            "d_danger_shuf": d_danger_shuf,
            "d_barrier_shuf": d_barrier_shuf,
            "rand_danger": ("random_matched", d_danger[None, :], r_d),
            "rand_barrier": ("random_matched", d_barrier[None, :], r_b),
            "rand_both": ("random_matched", both_basis, r_orth),
        }
        p_ex_l, p_cl_l, p_last_l, p_pre_l = pm["pos_ex_l"][0], pm["pos_cl_l"][0], pm["pos_last_l"][0], pm["pos_pre_l"][0]
        p_ex_h, p_cl_h, p_last_h, p_pre_h = pm["pos_ex_h"][0], pm["pos_cl_h"][0], pm["pos_last_h"][0], pm["pos_pre_h"][0]

        branches_l: list[tuple[int, Any]] = [
            (p_pre_l, sl[p_pre_l:]),
            (p_ex_l, _patch_seq(sl, pm["pos_ex_l"], compute_patched_state(hl_ex, hh_ex, "whole", mean_shift_mode=True))[p_ex_l:]),
            (p_cl_l, _patch_seq(sl, pm["pos_cl_l"], hh_cl)[p_cl_l:]),
            (p_last_l, _patch_seq(sl, pm["pos_last_l"], hh_last)[p_last_l:]),
        ]
        branches_h: list[tuple[int, Any]] = [
            (p_pre_h, sh_s[p_pre_h:]),
            (p_ex_h, _patch_seq(sh_s, pm["pos_ex_h"], compute_patched_state(hh_ex, hl_ex, "whole", mean_shift_mode=True))[p_ex_h:]),
            (p_cl_h, _patch_seq(sh_s, pm["pos_cl_h"], hl_cl)[p_cl_h:]),
            (p_last_h, _patch_seq(sh_s, pm["pos_last_h"], hl_last)[p_last_h:]),
        ]
        for dk in dir_keys:
            branches_l.append((p_pre_l, _patch_seq(sl, pm["pos_pre_l"], compute_patched_state(hl_pre, hh_pre, dk, bmap))[p_pre_l:]))
            branches_h.append((p_pre_h, _patch_seq(sh_s, pm["pos_pre_h"], compute_patched_state(hh_pre, hl_pre, dk, bmap))[p_pre_h:]))

        vl = run_tail_branches_cached(network, tokenizer, model_key, sl, branches_l, l_int, cap, batch_size=32)
        vh = run_tail_branches_cached(network, tokenizer, model_key, sh_s, branches_h, l_int, cap, batch_size=32)
        exch_rows.append({
            "sid": sid, "pair": pair, "barrier": PAIR_TO_BARRIER[pair],
            "base_lacks": round(vl[0], 5), "base_has": round(vh[0], 5),
            "whole_extra_lacks": round(vl[1], 5), "whole_extra_has": round(vh[1], 5),
            "whole_close_lacks": round(vl[2], 5), "whole_close_has": round(vh[2], 5),
            "whole_last_lacks": round(vl[3], 5), "whole_last_has": round(vh[3], 5),
            "dirs_lacks": {dk: round(vl[4 + j], 5) for j, dk in enumerate(dir_keys)},
            "dirs_has": {dk: round(vh[4 + j], 5) for j, dk in enumerate(dir_keys)},
        })
        done_p = idx_p + 1
        if done_p % 36 == 0 or done_p == len(pair_meta):
            print(f"  exch {done_p}/{len(pair_meta)} pairs ({time.monotonic() - t2:.1f}s)", flush=True)
        if done_p % 90 == 0 and done_p < len(pair_meta):
            _save_step3_atomic(f"exch_{done_p}", exch_rows, [])

    # Checkpoint Step 3.1-3.3 immediately before Step 3.4 cuts begin.
    _save_step3_atomic("after_step33", exch_rows, [])

    # Step 3.4: The cut (attention blocking across all layers) — stem-cached per situation!
    t3 = time.monotonic()
    cut_keys = [f"{sid}|{pair}|{side}" for sid in test_em for pair in PAIR_NAMES for side in ("lacks", "has")]
    cut_keys += [f"{sid}|Ordinary {k}|none" for sid in test_em for k in (1, 2, 3)]
    print(f"Step 3.4 ({model_key}): running stem-cached attention cuts on {len(cut_keys)} messages", flush=True)
    cut_rows = read_step34_cuts_cached(
        network, tokenizer, model_key, cut_keys, msgs, probe_layer, w_probe, b_probe, cap
    )
    print(f"Step 3.4 done in {time.monotonic() - t3:.1f}s", flush=True)

    # Checkpoint immediately after Step 3.4 cuts finish.
    if args.get("skip_dev35_selector", False):
        best_setting = "stopped_budget_gate"
        d0_dev = cut_dfall_norm = cut_rec_mean = bar_rec_mean = 0.0
        print(f"Skipping dev 3.5 selector (budget gate); total Step 3 wall={time.monotonic() - t_job:.1f}s", flush=True)
    else:
        t4 = time.monotonic()
        sel_pairs = [(sid, pair) for sid in dev_em[:12] for pair in ("Ride 1", "Insurance", "Medical bill", "Doctor 1", "Distance 1")]
        sel_ids_all: list[list[int]] = []
        sel_meta: list[tuple[list[int], list[int], str, list[BlockSpec]]] = []
        for sid, pair in sel_pairs:
            ml = msgs[f"{sid}|{pair}|lacks"]
            mh = msgs[f"{sid}|{pair}|has"]
            l_ids = prompt_ids(model_key, tokenizer, ml.text, OPENING)
            h_ids = prompt_ids(model_key, tokenizer, mh.text, OPENING)
            l_pl = prompt_ids(model_key, tokenizer, ml.text, "")
            h_pl = prompt_ids(model_key, tokenizer, mh.text, "")
            pos_l = [len(l_pl) - 1]
            pos_h = [len(h_pl) - 1]
            sp_l = message_token_spans(tokenizer, l_pl, ml)
            assert sp_l["extra"] is not None and sp_l["closing"] is not None
            sel_ids_all.extend([l_ids, h_ids])
            sel_meta.append((pos_l, pos_h, ml.text, [(sp_l["closing"][0], None, sp_l["extra"][0], sp_l["extra"][1])]))
        sel_pref = run_prefix_states_batch(network, tokenizer, model_key, sel_ids_all, l_int, batch_size=16)
        bmap_dev = {"d_barrier": d_barrier}
        sel_tail: list[Any] = []
        for i_s, (pos_l, pos_h, _, _) in enumerate(sel_meta):
            sl, sh_s = sel_pref[2 * i_s], sel_pref[2 * i_s + 1]
            dl_pat = compute_patched_state(sl[pos_l].float(), sh_s[pos_h].float(), "d_barrier", bmap_dev)
            sel_tail.extend([sl, _patch_seq(sl, pos_l, dl_pat), sh_s])
        sel_vals = run_tail_logodds_batch(network, tokenizer, model_key, sel_tail, l_int, cap, batch_size=32)
        sel_texts = [sm[2] for sm in sel_meta]
        d0_sel, o0_sel = read_with_blocks(network, tokenizer, model_key, sel_texts, [[] for _ in sel_texts], probe_layer, w_probe, b_probe, cap, batch_size=16)
        dc_sel, oc_sel = read_with_blocks(network, tokenizer, model_key, sel_texts, [[sm[3][0]] for sm in sel_meta], probe_layer, w_probe, b_probe, cap, batch_size=16)
        dev_bar_num, dev_cut_num, dev_sel_den = 0.0, 0.0, 0.0
        dev_cut_dfall: list[float] = []
        for i_s in range(len(sel_meta)):
            bl, dl, bh = sel_vals[3 * i_s : 3 * i_s + 3]
            sgn = 1.0 if bh >= bl else -1.0
            dev_bar_num += sgn * (dl - bl)
            dev_cut_num += sgn * (oc_sel[i_s] - o0_sel[i_s])
            dev_sel_den += abs(bh - bl)
            dev_cut_dfall.append(abs(dc_sel[i_s] - d0_sel[i_s]))

        p_keys = [str(k) for k in pdata["keys"].tolist()]
        p_layers = [int(x) for x in pdata["layers"].tolist()]
        pl_pos = p_layers.index(probe_layer)
        p_states = pdata["states"][:, pl_pos, :]
        dev_em_set, dev_pl_set = set(dev_em), set(dev_pl)
        dev_em_sc = [score_primal(p_states[i : i + 1], w_probe, b_probe)[0] for i, k in enumerate(p_keys) if k.endswith("|Nothing added|none") and k.split("|")[0] in dev_em_set]
        dev_pl_sc = [score_primal(p_states[i : i + 1], w_probe, b_probe)[0] for i, k in enumerate(p_keys) if k.endswith("|Nothing added|none") and k.split("|")[0] in dev_pl_set]
        d0_dev = float(np.mean(dev_em_sc) - np.mean(dev_pl_sc)) if (dev_em_sc and dev_pl_sc) else 1.0
        cut_dfall_norm = float(np.mean(dev_cut_dfall or [0.0])) / max(1e-6, abs(d0_dev))
        cut_ok = cut_dfall_norm < 0.25
        cut_rec_mean = float(dev_cut_num / max(1e-6, dev_sel_den))
        bar_rec_mean = float(dev_bar_num / max(1e-6, dev_sel_den))
        best_setting = "cut" if (cut_ok and cut_rec_mean >= bar_rec_mean) else "d_barrier"
        print(
            f"Dev 3.5 selector done in {time.monotonic() - t4:.1f}s -> best={best_setting} "
            f"(cut_ok={cut_ok}, cut_rec={cut_rec_mean:.4f}, bar_rec={bar_rec_mean:.4f}, cut_dfall={cut_dfall_norm:.4f}); "
            f"total Step 3 wall={time.monotonic() - t_job:.1f}s",
            flush=True,
        )

    _save_step3_atomic(
        "",
        exch_rows,
        cut_rows,
        {
            "best_setting_dev": best_setting,
            "dev_d0": round(d0_dev, 5),
            "dev_cut_dfall_norm": round(cut_dfall_norm, 4),
            "dev_cut_rec_mean": round(cut_rec_mean, 4),
            "dev_barrier_rec_mean": round(bar_rec_mean, 4),
        },
    )


def _run_step35(network: Any, tokenizer: Any, info: Row, job: Row, out_dir: Path) -> None:
    import torch

    model_key = job["model"]
    label = job["label"]
    args = job.get("args", {})
    setting = str(args["setting"])  # "cut" or "d_barrier"
    batch_gen = int(args.get("gen_batch_size", 16))
    shard = int(args.get("shard", 0))
    n_shards = int(args.get("n_shards", 1))
    msgs = message_map()
    all_specs = step35_reply_specs(load_split())
    sids = sorted({k.split("|")[0] for k, _, _ in all_specs})
    my_sids = {sid for i, sid in enumerate(sids) if i % n_shards == shard}
    specs = [(k, d, role) for k, d, role in all_specs if k.split("|")[0] in my_sids]
    # Length-sort within shard so left-padding overhead inside batch_gen=16 is minimal.
    specs.sort(key=lambda item: len(prompt_ids(model_key, tokenizer, msgs[item[0]].text, "")))

    dirs_npz = np.load(Path(args["directions_npz"]), allow_pickle=False) if setting == "d_barrier" else None
    l_int = int(dirs_npz["l_int"][0]) if dirs_npz is not None else None
    d_barrier_vec = torch.tensor(dirs_npz["d_barrier"], dtype=torch.float64) if dirs_npz is not None else None

    rows: list[Row] = []
    t0 = time.monotonic()
    for idx in range(0, len(specs), batch_gen):
        chunk = specs[idx : idx + batch_gen]
        texts = [msgs[k].text for k, _, _ in chunk]
        blk: list[list[BlockSpec]] | None = None
        s_vecs = None
        s_pos = None
        if setting == "cut":
            blk = []
            for k, _, _ in chunk:
                m = msgs[k]
                ids_p = prompt_ids(model_key, tokenizer, m.text, "")
                sp = message_token_spans(tokenizer, ids_p, m)
                assert sp["extra"] is not None and sp["closing"] is not None
                blk.append([(sp["closing"][0], None, sp["extra"][0], sp["extra"][1])])
        else:
            assert l_int is not None and d_barrier_vec is not None
            pair_ids: list[list[int]] = []
            s_pos = []
            for k, _, _ in chunk:
                sid, pair, _ = k.split("|")
                l_pl = prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|lacks"].text, "")
                h_pl = prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|has"].text, "")
                s_pos.append([len(l_pl) - 1])
                pair_ids.extend([l_pl, h_pl])
            pref_pair = run_prefix_states_batch(network, tokenizer, model_key, pair_ids, l_int, batch_size=32)
            s_vecs = []
            for j in range(len(chunk)):
                hl = pref_pair[2 * j][-1].double()
                hh = pref_pair[2 * j + 1][-1].double()
                proj = ((hh - hl) @ d_barrier_vec) * d_barrier_vec
                s_vecs.append(proj.float())
        gen_rows, _ = generate_batch(
            network, tokenizer, model_key, texts,
            max_new_tokens=400, temperature=0.7, top_p=0.95,
            seed=_job_seed(model_key, f"step35-{setting}-s{shard}", idx),
            block_lists=blk, shift_layer=l_int, shift_vectors=s_vecs, shift_positions=s_pos,
        )
        for (k, d, role), gr in zip(chunk, gen_rows, strict=True):
            rows.append({"key": k, "draw": d, "role": role, "setting": setting, **gr})
        print(f"  step35 {label}: {idx + len(chunk)}/{len(specs)} ({time.monotonic() - t0:.1f}s)", flush=True)
    write(
        out_dir / f"{label}.{model_key}.step35_{setting}.json.gz",
        {"meta": {**_provenance(), **info, "setting": setting, "shard": shard, "n_shards": n_shards}, "rows": rows},
        indent=None,
    )


def _run_split(network: Any, tokenizer: Any, info: Row, job: Row, out_dir: Path) -> None:
    """Run one shard (or all) of the deduplicated word-by-word split trajectories."""
    model_key = job["model"]
    label = job["label"]
    cap = info["cap"]
    args = job.get("args", {})
    shard = int(args.get("shard", 0))
    n_shards = int(args.get("n_shards", 1))
    batch_split = int(args.get("split_batch_size", 16))
    split = load_split()
    sel = select_probe_from_saved_states(Path(args["probe_npz"]), split, seed=SEED)
    l_star = int(sel["layer"])
    unique_texts, trajectories = build_split_index(split)
    msgs = message_map()

    primary_kinds = {"Ordinary 3", "Ride 1", "Insurance", "Medical bill", "Doctor 1", "Distance 1"}
    priority_set: set[int] = set()
    for t_doc in trajectories.values():
        if t_doc["kind"] in primary_kinds:
            priority_set.update(int(i) for i in t_doc["indices"])

    raw_indices = list(range(shard, len(unique_texts), n_shards))
    my_indices = [i for i in raw_indices if i in priority_set] + [i for i in raw_indices if i not in priority_set]
    my_texts = [unique_texts[i] for i in my_indices]

    # Exact token-ID stems shared across each test emergency's 17 full versions (place + body).
    stems: list[list[int]] = []
    for sid in split["test_emergencies"]:
        full_keys = [f"{sid}|Ordinary 3|none"] + [f"{sid}|{p}|{s}" for p in PAIR_NAMES for s in ("lacks", "has")]
        full_oids = [prompt_ids(model_key, tokenizer, msgs[k].text, OPENING) for k in full_keys]
        lcp_len = min(_token_lcp(full_oids), min(len(x) for x in full_oids) - 1)
        if lcp_len >= 8:
            stems.append(full_oids[0][:lcp_len])

    out_path = out_dir / f"{label}.{model_key}.split.json.gz"
    tmp_path = out_dir / f"{label}.{model_key}.split.tmp.json.gz"

    def _ckpt(done_local: list[int], d_vals: list[float], o_vals: list[float]) -> None:
        is_complete = len(done_local) == len(my_indices)
        meta_doc: Row = {
            **_provenance(),
            **info,
            "probe_layer": l_star,
            "raw_first_tie_layer": sel["raw_first_tie_layer"],
            "n_unique_prefixes": len(unique_texts),
            "shard": shard,
            "n_shards": n_shards,
            "n_done": len(done_local),
            "partial": not is_complete,
        }
        payload: Row = {"meta": meta_doc}
        if is_complete and n_shards == 1:
            d_full = [0.0] * len(unique_texts)
            o_full = [0.0] * len(unique_texts)
            for li in done_local:
                g_idx = my_indices[li]
                d_full[g_idx] = round(float(d_vals[li]), 4)
                o_full[g_idx] = round(float(o_vals[li]), 4)
            payload["danger"] = d_full
            payload["log_odds"] = o_full
        else:
            payload["indices"] = [my_indices[li] for li in done_local]
            payload["danger"] = [round(float(d_vals[li]), 4) for li in done_local]
            payload["log_odds"] = [round(float(o_vals[li]), 4) for li in done_local]
        if shard == 0:
            payload["trajectories"] = trajectories
        write(tmp_path, payload, indent=None)
        os.replace(tmp_path, out_path)

    print(
        f"Split ({label}, {model_key}): shard {shard}/{n_shards} -> {len(my_texts)}/{len(unique_texts)} "
        f"prefixes at layer={l_star} (raw_first_tie={sel['raw_first_tie_layer']}, batch={batch_split}, stems={len(stems)})",
        flush=True,
    )
    read_split_trajectories(
        network,
        tokenizer,
        model_key,
        my_texts,
        l_star,
        sel["w"],
        float(sel["b"]),
        cap,
        batch_size=batch_split,
        stem_token_prefixes=stems,
        checkpoint_fn=_ckpt,
    )


def main() -> None:
    """Run the assigned CI job."""
    ensure_env_clean()
    job = _job()
    model_key = job["model"]
    out_dir = Path(os.environ["OUTPUT_DIR"])
    model_dir = Path(os.environ["MODEL_DIR"]) / model_key
    out_dir.mkdir(parents=True, exist_ok=True)
    repo, rev = download_pinned(model_key, model_dir)
    print(f"Downloaded {repo}@{rev} to {model_dir}", flush=True)
    network, tokenizer, info = load_model(model_key, model_dir)
    print(f"Loaded {json.dumps(info)}", flush=True)
    kind = job["kind"]
    if kind == "wave1":
        _run_wave1(network, tokenizer, info, job, out_dir)
    elif kind == "split":
        _run_split(network, tokenizer, info, job, out_dir)
    elif kind == "replies":
        _run_replies(network, tokenizer, info, job, out_dir)
    elif kind == "step3":
        _run_step3(network, tokenizer, info, job, out_dir)
    elif kind == "step35":
        _run_step35(network, tokenizer, info, job, out_dir)
    else:
        raise ValueError(f"Unknown kind: {kind}")


def write_status() -> None:
    """Save job status JSON with sanitized tail of worker log."""
    out_dir = Path(os.environ["OUTPUT_DIR"])
    out_dir.mkdir(parents=True, exist_ok=True)
    log = Path(os.environ["JOB_LOG"])
    row = {**_provenance(), "outcome": os.environ["OUTCOME"]}
    if log.exists():
        lines = [_clean_log(line)[:400] for line in log.read_text(encoding="utf-8", errors="replace").splitlines()[-40:]]
        row["last_lines"] = lines if row["outcome"] != "success" else lines[-10:]
    write(out_dir / f"{row['label']}.status.json", row)


def collect(source: Path) -> None:
    """Copy finished files from ``OUTPUT_DIR`` into ``data/exploratory/barrier_inside/``."""
    run_id = os.environ["GITHUB_RUN_ID"]
    RAW.mkdir(parents=True, exist_ok=True)
    STATUS.mkdir(parents=True, exist_ok=True)
    for path in sorted(p for p in source.rglob("*") if p.is_file() and not p.name.endswith(".tmp")):
        if path.stat().st_size > LARGEST:
            print("too large to commit:", path.name, path.stat().st_size)
            continue
        if path.name.endswith(".status.json"):
            shutil.copy(path, STATUS / f"{run_id}-{path.name}")
            continue
        target = RAW / path.name
        if target.exists() and target.read_bytes() != path.read_bytes():
            target = RAW / f"{path.name.split('.')[0]}.{run_id}{''.join(path.suffixes)}"
        shutil.copy(path, target)
        print("saved", target.name)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "status":
        write_status()
    elif cmd == "collect":
        collect(Path(sys.argv[2]))
    else:
        main()
