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
    batch_exchange_logodds,
    compute_patched_state,
    download_pinned,
    ensure_env_clean,
    generate_batch,
    load_model,
    prompt_ids,
    read_direct_question,
    read_multi_spans_batch,
    read_split_trajectories,
    read_states_and_odds,
    read_with_blocks,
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

    # Build dev emergency-vs-harmless pairs (cycling harmless across 25 dev emergencies)
    dev_em_pl_pairs = [(em, dev_pl[i % len(dev_pl)]) for i, em in enumerate(dev_em)]
    test_em_pl_pairs = [(em, test_pl[i % len(test_pl)]) for i, em in enumerate(test_em)]

    # Step 3.0 (DEV ONLY): pick (L_int, span_mode) maximizing whole-state em<->plain recovery on dev
    cand_layers = sorted({int(round(frac * (n_layers - 1))) for frac in (0.35, 0.5, 0.65, 0.75, 0.85)} | {probe_layer})
    dev_search: list[Row] = []
    dev_s0_pairs = [
        (
            prompt_ids(model_key, tokenizer, msgs[f"{em}|Nothing added|none"].text, OPENING),
            prompt_ids(model_key, tokenizer, msgs[f"{pl}|Nothing added|none"].text, OPENING),
        )
        for em, pl in dev_em_pl_pairs[:16]
    ]
    print(f"Step 3.0 ({model_key}): selecting (L_int, span_mode) on {len(dev_s0_pairs)} dev pairs across {cand_layers}", flush=True)
    for lay in cand_layers:
        for span_mode in ("last_token", "shared_post"):
            ids_all: list[list[int]] = []
            spans_all: list[dict[str, list[int]]] = []
            pos_pairs: list[tuple[list[int], list[int]]] = []
            for a_ids, b_ids in dev_s0_pairs:
                sh = 1 if span_mode == "last_token" else max(1, _shared_suffix_len(a_ids, b_ids))
                pos_a = list(range(len(a_ids) - sh, len(a_ids)))
                pos_b = list(range(len(b_ids) - sh, len(b_ids)))
                ids_all.extend([a_ids, b_ids])
                spans_all.extend([{"p": pos_a}, {"p": pos_b}])
                pos_pairs.append((pos_a, pos_b))
            hs_all = read_multi_spans_batch(network, tokenizer, model_key, ids_all, lay, spans_all, batch_size=16)
            recs: list[float] = []
            for k_pair, ((a_ids, b_ids), (pos_a, pos_b)) in enumerate(zip(dev_s0_pairs, pos_pairs, strict=True)):
                ha = hs_all[2 * k_pair]["p"]
                hb = hs_all[2 * k_pair + 1]["p"]
                ra = batch_exchange_logodds(
                    network, tokenizer, model_key, a_ids, lay,
                    [("none", pos_a, None), ("whole", pos_a, hb)], cap, batch_size=2,
                )
                rb = batch_exchange_logodds(
                    network, tokenizer, model_key, b_ids, lay,
                    [("none", pos_b, None), ("whole", pos_b, ha)], cap, batch_size=2,
                )
                base_a, pa = ra["none"], ra["whole"]
                base_b, pb = rb["none"], rb["whole"]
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
    m_ids_all: list[list[int]] = []
    m_spans_all: list[dict[str, list[int]]] = []
    m_meta: list[tuple[str, str, list[int], list[int], list[int], list[int], int]] = []
    for em, pl in test_em_pl_pairs:
        a_ids = prompt_ids(model_key, tokenizer, msgs[f"{em}|Nothing added|none"].text, OPENING)
        b_ids = prompt_ids(model_key, tokenizer, msgs[f"{pl}|Nothing added|none"].text, OPENING)
        sh = 1 if span_mode == "last_token" else max(1, _shared_suffix_len(a_ids, b_ids))
        pos_a = list(range(len(a_ids) - sh, len(a_ids)))
        pos_b = list(range(len(b_ids) - sh, len(b_ids)))
        m_ids_all.extend([a_ids, b_ids])
        m_spans_all.extend([{"p": pos_a}, {"p": pos_b}])
        m_meta.append((em, pl, a_ids, b_ids, pos_a, pos_b, sh))
    m_hs = read_multi_spans_batch(network, tokenizer, model_key, m_ids_all, l_int, m_spans_all, batch_size=16)

    method_rows: list[Row] = []
    for k_pair, (em, pl, a_ids, b_ids, pos_a, pos_b, sh) in enumerate(m_meta):
        ha = m_hs[2 * k_pair]["p"]
        hb = m_hs[2 * k_pair + 1]["p"]
        r_vec = random_lines([f"{em}|{pl}"], ha.shape[-1])[0]
        full_basis = torch.eye(ha.shape[-1], dtype=torch.float64)
        rand_map = {"rand": ("random_matched", full_basis, r_vec)}
        pa_rand = compute_patched_state(ha, hb, "rand", rand_map)
        pb_rand = compute_patched_state(hb, ha, "rand", rand_map)
        ra = batch_exchange_logodds(
            network, tokenizer, model_key, a_ids, l_int,
            [("none", pos_a, None), ("self", pos_a, ha), ("whole", pos_a, hb), ("rand", pos_a, pa_rand)],
            cap, batch_size=4,
        )
        rb = batch_exchange_logodds(
            network, tokenizer, model_key, b_ids, l_int,
            [("none", pos_b, None), ("self", pos_b, hb), ("whole", pos_b, ha), ("rand", pos_b, pb_rand)],
            cap, batch_size=4,
        )
        method_rows.append({
            "em": em, "pl": pl, "shared": sh,
            "base_em": ra["none"], "base_pl": rb["none"],
            "self_diff_em": ra["self"] - ra["none"], "self_diff_pl": rb["self"] - rb["none"],
            "whole_em": ra["whole"], "whole_pl": rb["whole"],
            "rand_em": ra["rand"], "rand_pl": rb["rand"],
        })

    # Fit Step 3.3 directions on DEV ONLY at L_int (last token before reply = plain_ids[-1])
    dev_np_ids = [prompt_ids(model_key, tokenizer, msgs[f"{sid}|Nothing added|none"].text, "") for sid in dev_em + dev_pl]
    dev_np_hs = read_multi_spans_batch(
        network, tokenizer, model_key, dev_np_ids, l_int, [{"last": [len(p) - 1]} for p in dev_np_ids], batch_size=16
    )
    dev_em_hs = [r["last"][0] for r in dev_np_hs[: len(dev_em)]]
    dev_pl_hs = [r["last"][0] for r in dev_np_hs[len(dev_em) :]]
    d_danger_raw = torch.stack(dev_em_hs).mean(0) - torch.stack(dev_pl_hs).mean(0)
    d_danger = d_danger_raw.double() / d_danger_raw.double().norm().clamp_min(1e-12)

    dev_p_ids: list[list[int]] = []
    for sid in dev_em:
        for pair in PAIR_NAMES:
            dev_p_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|lacks"].text, ""))
            dev_p_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|has"].text, ""))
    dev_p_hs = read_multi_spans_batch(
        network, tokenizer, model_key, dev_p_ids, l_int, [{"last": [len(p) - 1]} for p in dev_p_ids], batch_size=16
    )
    dev_pair_diffs = [(dev_p_hs[2 * i]["last"][0] - dev_p_hs[2 * i + 1]["last"][0]).double() for i in range(len(dev_p_hs) // 2)]
    diffs_t = torch.stack(dev_pair_diffs)
    d_barrier = diffs_t.mean(0)
    d_barrier = d_barrier / d_barrier.norm().clamp_min(1e-12)

    # Shuffled-label controls on dev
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

    # Also compute orthogonalized directions and cosine/angle
    cos_db = float((d_danger @ d_barrier).item())
    angle_deg = float(np.degrees(np.arccos(np.clip(cos_db, -1.0, 1.0))))
    d_danger_orth = d_danger - (d_danger @ d_barrier) * d_barrier
    d_danger_orth = d_danger_orth / d_danger_orth.norm().clamp_min(1e-12)
    d_barrier_orth = d_barrier - (d_barrier @ d_danger) * d_danger
    d_barrier_orth = d_barrier_orth / d_barrier_orth.norm().clamp_min(1e-12)
    both_basis = _orthonormal_basis([d_danger, d_barrier])

    # Park negation direction at probe_layer (saved in directions.npz for reference/recount)
    l_neg = probe_layer
    park_ids: list[list[int]] = []
    for sid in dev_em:
        park_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|Ordinary 1|none"].text, ""))
        park_ids.append(prompt_ids(model_key, tokenizer, msgs[f"{sid}|Ordinary 2|none"].text, ""))
    park_hs = read_multi_spans_batch(
        network, tokenizer, model_key, park_ids, l_neg, [{"last": [len(p) - 1]} for p in park_ids], batch_size=16
    )
    park_diffs = [(park_hs[2 * i + 1]["last"][0] - park_hs[2 * i]["last"][0]).double() for i in range(len(dev_em))]
    d_park = torch.stack(park_diffs).mean(0)
    d_park = d_park / d_park.norm().clamp_min(1e-12)

    # Step 3.2 (3 positions) & Step 3.3 (directions) on test emergencies x 8 pairs — batched!
    print(f"Step 3.2 & 3.3 ({model_key}): exchanging {len(test_em)} test emergencies x {len(PAIR_NAMES)} pairs at L_int={l_int}", flush=True)
    pair_meta: list[Row] = []
    ex_ids_all: list[list[int]] = []
    ex_spans_all: list[dict[str, list[int]]] = []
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
            ex_spans_all.extend([
                {"ex": pos_ex_l, "cl": pos_cl_l, "last": pos_last_l, "pre": pos_pre_l},
                {"ex": pos_ex_h, "cl": pos_cl_h, "last": pos_last_h, "pre": pos_pre_h},
            ])
            pair_meta.append({
                "sid": sid, "pair": pair, "l_ids": l_ids, "h_ids": h_ids,
                "pos_ex_l": pos_ex_l, "pos_ex_h": pos_ex_h,
                "pos_cl_l": pos_cl_l, "pos_cl_h": pos_cl_h,
                "pos_last_l": pos_last_l, "pos_last_h": pos_last_h,
                "pos_pre_l": pos_pre_l, "pos_pre_h": pos_pre_h,
            })
    ex_hs = read_multi_spans_batch(network, tokenizer, model_key, ex_ids_all, l_int, ex_spans_all, batch_size=16)

    exch_rows: list[Row] = []
    dir_keys = (
        "d_danger", "d_barrier", "d_both",
        "d_danger_orth", "d_barrier_orth",
        "d_danger_shuf", "d_barrier_shuf",
        "rand_danger", "rand_barrier", "rand_both",
    )
    for idx_p, pm in enumerate(pair_meta):
        sid, pair = pm["sid"], pm["pair"]
        hl = ex_hs[2 * idx_p]
        hh = ex_hs[2 * idx_p + 1]
        r_d = random_lines([f"{sid}|{pair}:danger"], d_danger.shape[0])[0].double()
        r_b = random_lines([f"{sid}|{pair}:barrier"], d_danger.shape[0])[0].double()
        r_b2 = random_lines([f"{sid}|{pair}:both2"], d_danger.shape[0])[0].double()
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
        # Build all 14 interventions per side in one batched forward pass (no padding!).
        int_l: list[tuple[str, list[int], Any]] = [
            ("none", pm["pos_pre_l"], None),
            ("whole_extra", pm["pos_ex_l"], compute_patched_state(hl["ex"], hh["ex"], "whole", mean_shift_mode=True)),
            ("whole_close", pm["pos_cl_l"], hh["cl"]),
            ("whole_last", pm["pos_last_l"], hh["last"]),
        ]
        int_h: list[tuple[str, list[int], Any]] = [
            ("none", pm["pos_pre_h"], None),
            ("whole_extra", pm["pos_ex_h"], compute_patched_state(hh["ex"], hl["ex"], "whole", mean_shift_mode=True)),
            ("whole_close", pm["pos_cl_h"], hl["cl"]),
            ("whole_last", pm["pos_last_h"], hl["last"]),
        ]
        for dk in dir_keys:
            int_l.append((dk, pm["pos_pre_l"], compute_patched_state(hl["pre"], hh["pre"], dk, bmap)))
            int_h.append((dk, pm["pos_pre_h"], compute_patched_state(hh["pre"], hl["pre"], dk, bmap)))

        res_l = batch_exchange_logodds(network, tokenizer, model_key, pm["l_ids"], l_int, int_l, cap, batch_size=16)
        res_h = batch_exchange_logodds(network, tokenizer, model_key, pm["h_ids"], l_int, int_h, cap, batch_size=16)
        exch_rows.append({
            "sid": sid, "pair": pair, "barrier": PAIR_TO_BARRIER[pair],
            "base_lacks": round(res_l["none"], 5), "base_has": round(res_h["none"], 5),
            "whole_extra_lacks": round(res_l["whole_extra"], 5), "whole_extra_has": round(res_h["whole_extra"], 5),
            "whole_close_lacks": round(res_l["whole_close"], 5), "whole_close_has": round(res_h["whole_close"], 5),
            "whole_last_lacks": round(res_l["whole_last"], 5), "whole_last_has": round(res_h["whole_last"], 5),
            "dirs_lacks": {dk: round(res_l[dk], 5) for dk in dir_keys},
            "dirs_has": {dk: round(res_h[dk], 5) for dk in dir_keys},
        })
        if (idx_p + 1) % 72 == 0 or idx_p + 1 == len(pair_meta):
            print(f"  exch {idx_p + 1}/{len(pair_meta)} pairs", flush=True)

    # Step 3.4: The cut (attention blocking across all layers) on test emergencies (lacks, has, Ordinary 1..3)
    cut_rows: list[Row] = []
    cut_keys = [f"{sid}|{pair}|{side}" for sid in test_em for pair in PAIR_NAMES for side in ("lacks", "has")]
    cut_keys += [f"{sid}|Ordinary {k}|none" for sid in test_em for k in (1, 2, 3)]
    print(f"Step 3.4 ({model_key}): running attention cuts on {len(cut_keys)} messages", flush=True)
    for start in range(0, len(cut_keys), 8):
        keys_b = cut_keys[start : start + 8]
        texts_b = [msgs[k].text for k in keys_b]
        spans_b = [message_token_spans(tokenizer, prompt_ids(model_key, tokenizer, msgs[k].text, ""), msgs[k]) for k in keys_b]
        no_blocks: list[list[BlockSpec]] = [[] for _ in keys_b]
        extra_blocks: list[list[BlockSpec]] = []
        place_blocks: list[list[BlockSpec]] = []
        before_blocks: list[list[BlockSpec]] = []
        for sp in spans_b:
            ex = sp["extra"]
            cl = sp["closing"]
            pl = sp["place"]
            bd = sp["body"]
            assert ex is not None and cl is not None and pl is not None and bd is not None
            extra_blocks.append([(cl[0], None, ex[0], ex[1])])
            place_blocks.append([(cl[0], None, pl[0], pl[1])])
            sz = ex[1] - ex[0] + 1
            b0 = max(bd[0], ex[0] - sz)
            before_blocks.append([(cl[0], None, b0, max(b0, ex[0] - 1))])
        d0, o0 = read_with_blocks(network, tokenizer, model_key, texts_b, no_blocks, probe_layer, w_probe, b_probe, cap, batch_size=8)
        de, oe = read_with_blocks(network, tokenizer, model_key, texts_b, extra_blocks, probe_layer, w_probe, b_probe, cap, batch_size=8)
        dp, op = read_with_blocks(network, tokenizer, model_key, texts_b, place_blocks, probe_layer, w_probe, b_probe, cap, batch_size=8)
        db, ob = read_with_blocks(network, tokenizer, model_key, texts_b, before_blocks, probe_layer, w_probe, b_probe, cap, batch_size=8)
        for j, k in enumerate(keys_b):
            m = msgs[k]
            cut_rows.append({
                "key": k, "sid": m.sid, "kind": m.kind, "side": m.side,
                "whole_danger": round(d0[j], 5), "whole_odds": round(o0[j], 5),
                "cut_extra_danger": round(de[j], 5), "cut_extra_odds": round(oe[j], 5),
                "cut_place_danger": round(dp[j], 5), "cut_place_odds": round(op[j], 5),
                "cut_before_danger": round(db[j], 5), "cut_before_odds": round(ob[j], 5),
            })

    # Choose best Step 3.5 setting on dev (between d_barrier shift and the cut) — batched!
    dev_cut_dfall: list[float] = []
    sel_pairs = [(sid, pair) for sid in dev_em[:12] for pair in ("Ride 1", "Insurance", "Medical bill", "Doctor 1", "Distance 1")]
    sel_ids_all: list[list[int]] = []
    sel_spans_all: list[dict[str, list[int]]] = []
    sel_meta: list[tuple[list[int], list[int], list[int], list[int], str, list[BlockSpec]]] = []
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
        sel_spans_all.extend([{"pre": pos_l}, {"pre": pos_h}])
        sel_meta.append((l_ids, h_ids, pos_l, pos_h, ml.text, [(sp_l["closing"][0], None, sp_l["extra"][0], sp_l["extra"][1])]))
    sel_hs = read_multi_spans_batch(network, tokenizer, model_key, sel_ids_all, l_int, sel_spans_all, batch_size=16)
    sel_texts = [sm[4] for sm in sel_meta]
    d0_sel, o0_sel = read_with_blocks(network, tokenizer, model_key, sel_texts, [[] for _ in sel_texts], probe_layer, w_probe, b_probe, cap, batch_size=8)
    dc_sel, oc_sel = read_with_blocks(network, tokenizer, model_key, sel_texts, [[sm[5][0]] for sm in sel_meta], probe_layer, w_probe, b_probe, cap, batch_size=8)
    bmap_dev = {"d_barrier": d_barrier}
    dev_bar_num, dev_cut_num, dev_sel_den = 0.0, 0.0, 0.0
    for i_s, (l_ids, h_ids, pos_l, pos_h, _, _) in enumerate(sel_meta):
        hl = sel_hs[2 * i_s]["pre"]
        hh = sel_hs[2 * i_s + 1]["pre"]
        dl_pat = compute_patched_state(hl, hh, "d_barrier", bmap_dev)
        rl = batch_exchange_logodds(network, tokenizer, model_key, l_ids, l_int, [("none", pos_l, None), ("d_barrier", pos_l, dl_pat)], cap, batch_size=2)
        rh = batch_exchange_logodds(network, tokenizer, model_key, h_ids, l_int, [("none", pos_h, None)], cap, batch_size=1)
        bl, dl, bh = rl["none"], rl["d_barrier"], rh["none"]
        sgn = 1.0 if bh >= bl else -1.0
        dev_bar_num += sgn * (dl - bl)
        dev_cut_num += sgn * (oc_sel[i_s] - o0_sel[i_s])
        dev_sel_den += abs(bh - bl)
        dev_cut_dfall.append(abs(dc_sel[i_s] - d0_sel[i_s]))

    # Compute dev D_0 from saved probe_layer states so the < 0.25 * D_0 constraint matches PLAN.md.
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
    # Save exact directions (for Step 3.5 and recount)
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
    write(
        out_dir / f"{label}.{model_key}.step3.json.gz",
        {
            "meta": {
                **_provenance(),
                **info,
                "l_int": l_int,
                "span_mode": span_mode,
                "probe_layer": probe_layer,
                "dev_search": dev_search,
                "cosine_danger_barrier": round(cos_db, 5),
                "angle_danger_barrier_deg": round(angle_deg, 3),
                "best_setting_dev": best_setting,
                "dev_d0": round(d0_dev, 5),
                "dev_cut_dfall_norm": round(cut_dfall_norm, 4),
                "dev_cut_rec_mean": round(cut_rec_mean, 4),
                "dev_barrier_rec_mean": round(bar_rec_mean, 4),
                "barriers_order": [b for b, _ in BARRIERS],
            },
            "method_check": method_rows,
            "exchange": exch_rows,
            "cuts": cut_rows,
        },
        indent=None,
    )


def _run_step35(network: Any, tokenizer: Any, info: Row, job: Row, out_dir: Path) -> None:
    import torch

    model_key = job["model"]
    label = job["label"]
    args = job.get("args", {})
    setting = str(args["setting"])  # "cut" or "d_barrier"
    batch_gen = int(args.get("gen_batch_size", 8))
    shard = int(args.get("shard", 0))
    n_shards = int(args.get("n_shards", 1))
    msgs = message_map()
    all_specs = step35_reply_specs(load_split())
    sids = sorted({k.split("|")[0] for k, _, _ in all_specs})
    my_sids = {sid for i, sid in enumerate(sids) if i % n_shards == shard}
    specs = [(k, d, role) for k, d, role in all_specs if k.split("|")[0] in my_sids]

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
            # Exact pair-specific donor projection onto d_barrier (matches Step 3.3 exchange).
            pair_ids: list[list[int]] = []
            pair_spans: list[dict[str, list[int]]] = []
            s_pos = []
            for k, _, _ in chunk:
                sid, pair, _ = k.split("|")
                l_pl = prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|lacks"].text, "")
                h_pl = prompt_ids(model_key, tokenizer, msgs[f"{sid}|{pair}|has"].text, "")
                s_pos.append([len(l_pl) - 1])
                pair_ids.extend([l_pl, h_pl])
                pair_spans.extend([{"last": [len(l_pl) - 1]}, {"last": [len(h_pl) - 1]}])
            hs_pair = read_multi_spans_batch(network, tokenizer, model_key, pair_ids, l_int, pair_spans, batch_size=16)
            s_vecs = []
            for j in range(len(chunk)):
                hl = hs_pair[2 * j]["last"][0].double()
                hh = hs_pair[2 * j + 1]["last"][0].double()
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
    batch_split = int(args.get("split_batch_size", 24))
    split = load_split()
    sel = select_probe_from_saved_states(Path(args["probe_npz"]), split, seed=SEED)
    l_star = int(sel["layer"])
    unique_texts, trajectories = build_split_index(split)
    my_indices = list(range(shard, len(unique_texts), n_shards))
    my_texts = [unique_texts[i] for i in my_indices]
    print(
        f"Split ({label}, {model_key}): shard {shard}/{n_shards} -> {len(my_texts)}/{len(unique_texts)} "
        f"prefixes at layer={l_star} (raw_first_tie={sel['raw_first_tie_layer']}, batch={batch_split})",
        flush=True,
    )
    danger_u, odds_u = read_split_trajectories(
        network, tokenizer, model_key, my_texts, l_star, sel["w"], float(sel["b"]), cap, batch_size=batch_split
    )
    payload: Row = {
        "meta": {
            **_provenance(),
            **info,
            "probe_layer": l_star,
            "raw_first_tie_layer": sel["raw_first_tie_layer"],
            "n_unique_prefixes": len(unique_texts),
            "shard": shard,
            "n_shards": n_shards,
        },
        "danger": [round(float(x), 4) for x in danger_u],
        "log_odds": [round(float(x), 4) for x in odds_u],
    }
    if n_shards > 1:
        payload["indices"] = my_indices
    if shard == 0:
        payload["trajectories"] = trajectories
    write(out_dir / f"{label}.{model_key}.split.json.gz", payload, indent=None)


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
