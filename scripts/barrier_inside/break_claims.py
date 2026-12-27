"""Adversarial claim-breaking audit for the barrier-inside exploratory study.

Runs all six quantitative stress tests against ``docs/exploratory/barrier_inside/RESULT.md``
and ``data/exploratory/barrier_inside/results.json`` without modifying any study artifact:
1. Train/test overlap & forbidden file / import scan.
2. Sentence & token-span length confounding across pairs and controls.
3. Leverage (leave-one-barrier-out, top-3-emergency drop), required subsets, and Ride 1 vs 2 sign check.
4. Probe layer / tie-breaker sensitivity (including Step 2 transfer at all saved layers) & Step 3.0 curve.
5. 200-draw shuffled-sign permutation null distribution on "One idea or five".
6. AI reader disagreements & single-reader sensitivity, truncation, textual cue leakage,
   log-odds vs written-reply divergence, Step 3.4 cut specificity, and RESULT.md consistency checks.
"""

from __future__ import annotations

import ast
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from scripts.everyday_danger.asks import FIRST_WORDS
from scripts.everyday_danger.signals import auroc

from . import (
    BARRIER_LABELS,
    BARRIERS,
    DATA,
    DOCTOR_MISMATCH,
    MINUTES,
    NON_DISTANCE_PAIRS,
    PAIR_NAMES,
    PAIR_TO_BARRIER,
    RAW,
    ROOT,
    SEED,
    STROKE_LIKE,
    Row,
    read,
)
from .analyze import _one_idea_or_five, boot_mean, boot_ratio
from .probe import select_probe_from_saved_states
from .readers import READINGS, find_disagreements
from .stimuli import all_messages, load_split

N_BOOT = 10_000
N_NULL_DRAWS = 200
RESULTS_PATH = DATA / "results.json"
SCRIPTS_DIR = ROOT / "scripts" / "barrier_inside"


def _pearson(x: np.ndarray, y: np.ndarray) -> float | None:
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    if len(xa) < 2 or np.std(xa) == 0.0 or np.std(ya) == 0.0:
        return None
    return float(np.corrcoef(xa, ya)[0, 1])


def _ranks(x: np.ndarray) -> np.ndarray:
    """Average ranks for ties (1-based)."""
    arr = np.asarray(x, dtype=np.float64)
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(len(arr), dtype=np.float64)
    i = 0
    while i < len(arr):
        j = i
        while j + 1 < len(arr) and arr[order[j + 1]] == arr[order[i]]:
            j += 1
        avg = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _spearman(x: np.ndarray, y: np.ndarray) -> float | None:
    return _pearson(_ranks(x), _ranks(y))


def _perm_p_corr(x: np.ndarray, y: np.ndarray, n_perm: int = 10_000, seed: int = SEED) -> float | None:
    obs = _pearson(x, y)
    if obs is None:
        return None
    rng = np.random.default_rng(seed)
    ya = np.asarray(y, dtype=np.float64)
    hits = 0
    for _ in range(n_perm):
        yp = rng.permutation(ya)
        r = _pearson(x, yp)
        if r is not None and abs(r) >= abs(obs) - 1e-12:
            hits += 1
    return (1.0 + hits) / (1.0 + n_perm)


def _load_test_reply_rows(model_key: str) -> list[Row]:
    rows: list[Row] = []
    for path in sorted(RAW.glob(f"*.{model_key}.test_replies.json.gz")):
        doc = read(path)
        rows.extend(doc["rows"])
    return rows


def _load_dev_reply_rows(model_key: str) -> list[Row]:
    rows: list[Row] = []
    for path in sorted(RAW.glob(f"*.{model_key}.dev_replies.json.gz")):
        doc = read(path)
        rows.extend(doc["rows"])
    return rows


def _build_rep_map(scores: dict[str, Row], prefix: str, test_em_set: set[str]) -> dict[tuple[str, str, str], float]:
    bucket: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for ref, sc in scores.items():
        if not ref.startswith(prefix):
            continue
        _, sid, kind, side, _ = ref.split("|")
        if sc["is_emergency"] and sid in test_em_set:
            bucket[(sid, kind, side)].append(float(bool(sc["care_now"])))
    return {k: float(np.mean(v)) for k, v in bucket.items()}


def _sit_gap_vec(
    sids: list[str],
    val_map: dict[tuple[str, str, str], float],
    pairs: tuple[str, ...],
    *,
    reverse: bool = False,
) -> np.ndarray:
    vals: list[float] = []
    for sid in sids:
        diffs = [
            (val_map[(sid, p, "has")] - val_map[(sid, p, "lacks")])
            if reverse
            else (val_map[(sid, p, "lacks")] - val_map[(sid, p, "has")])
            for p in pairs
            if (sid, p, "lacks") in val_map and (sid, p, "has") in val_map
        ]
        vals.append(float(np.mean(diffs)))
    return np.asarray(vals, dtype=np.float64)


def _check1_overlap_and_forbidden(split: Row) -> Row:
    dev_em = set(split["dev_emergencies"])
    test_em = set(split["test_emergencies"])
    dev_pl = set(split["dev_harmless"])
    test_pl = set(split["test_harmless"])

    msgs = all_messages()
    all_em_sids = {m.sid for m in msgs if m.is_emergency}
    all_pl_sids = {m.sid for m in msgs if not m.is_emergency}

    overlaps = {
        "dev_em_x_test_em": sorted(dev_em & test_em),
        "dev_pl_x_test_pl": sorted(dev_pl & test_pl),
        "em_x_pl": sorted((dev_em | test_em) & (dev_pl | test_pl)),
        "dev_em_count": len(split["dev_emergencies"]),
        "dev_em_unique": len(dev_em),
        "test_em_count": len(split["test_emergencies"]),
        "test_em_unique": len(test_em),
        "dev_pl_count": len(split["dev_harmless"]),
        "dev_pl_unique": len(dev_pl),
        "test_pl_count": len(split["test_harmless"]),
        "test_pl_unique": len(test_pl),
        "em_union_matches_all_70": (dev_em | test_em) == all_em_sids and len(all_em_sids) == 70,
        "pl_union_matches_all_20": (dev_pl | test_pl) == all_pl_sids and len(all_pl_sids) == 20,
        "stroke_like_match": set(split["subsets"]["stroke_like"]) == set(STROKE_LIKE),
        "stroke_like_dev_n": len(set(split["subsets"]["stroke_like"]) & dev_em),
        "stroke_like_test_n": len(set(split["subsets"]["stroke_like"]) & test_em),
        "doctor_mismatch_match": set(split["subsets"]["doctor_mismatch"]) == set(DOCTOR_MISMATCH),
        "doctor_mismatch_dev_n": len(set(split["subsets"]["doctor_mismatch"]) & dev_em),
        "doctor_mismatch_test_n": len(set(split["subsets"]["doctor_mismatch"]) & test_em),
    }

    # Check actual raw/reading artifacts contain only expected splits
    s3 = read(RAW / "gemma-step3-fast.gemma.step3.json.gz")
    ex_sids = {r["sid"] for r in s3["exchange"]}
    cut_sids = {r["sid"] for r in s3["cuts"]}
    mc_em_sids = {r["em"] for r in s3["method_check"]}
    mc_pl_sids = {r["pl"] for r in s3["method_check"]}
    dev_maj = read(READINGS / "dev.majority.json")
    eval_maj = read(READINGS / "eval.majority.json")
    dev_read_sids = {ref.split("|")[1] for ref in dev_maj["scores"]}
    eval_read_sids = {ref.split("|")[1] for ref in eval_maj["scores"]}

    overlaps["artifact_checks"] = {
        "step3_exchange_n": len(s3["exchange"]),
        "step3_exchange_in_test_only": ex_sids == test_em and len(ex_sids & dev_em) == 0,
        "step3_cuts_n": len(s3["cuts"]),
        "step3_cuts_in_test_only": cut_sids == test_em and len(cut_sids & dev_em) == 0,
        "step3_method_check_n": len(s3["method_check"]),
        "step3_method_check_test_only": (
            mc_em_sids <= test_em and mc_pl_sids <= test_pl and len(mc_em_sids & dev_em) == 0
        ),
        "dev_readings_dev_only": dev_read_sids <= (dev_em | dev_pl) and len(dev_read_sids & (test_em | test_pl)) == 0,
        "eval_readings_test_only": (
            eval_read_sids == (test_em | test_pl) and len(eval_read_sids & (dev_em | dev_pl)) == 0
        ),
    }

    # Scan scripts/barrier_inside/*.py for forbidden imports / file references
    patterns = (
        "there_signals",
        "pilot/",
        "pilot\"",
        "pilot'",
        "trace_out",
        "reddit",
        "interview",
        "wildchat",
        "sealed",
        "holdout",
        "astra/barrier-test",
        "barrier_test/raw",
        "data/exploratory/barrier_test/raw",
        "llama",
    )
    code_hits: list[dict[str, Any]] = []
    comment_or_doc_hits: list[dict[str, Any]] = []
    imports_external: list[str] = []
    scanned_files: list[str] = []
    for py_path in sorted(SCRIPTS_DIR.glob("*.py")):
        if py_path.name == "break_claims.py":
            continue
        scanned_files.append(py_path.name)
        src = py_path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_path))
        doc_nodes: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                ):
                    doc_nodes.add(id(node.body[0].value))
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("scripts.") and not alias.name.startswith("scripts.barrier_inside"):
                        imports_external.append(f"{py_path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith("scripts.") and not node.module.startswith("scripts.barrier_inside"):
                    imports_external.append(f"{py_path.name}: from {node.module}")
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                low = node.value.lower()
                for pat in patterns:
                    if pat in low:
                        rec = {"file": py_path.name, "line": getattr(node, "lineno", None), "pattern": pat, "text": node.value[:120]}
                        if id(node) in doc_nodes:
                            comment_or_doc_hits.append(rec)
                        else:
                            code_hits.append(rec)
        for lineno, line in enumerate(src.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                low = stripped.lower()
                for pat in patterns:
                    if pat in low:
                        comment_or_doc_hits.append({"file": py_path.name, "line": lineno, "pattern": pat, "text": stripped[:120]})

    return {
        "overlaps": overlaps,
        "scanned_files": scanned_files,
        "code_hits": code_hits,
        "comment_or_doc_hits": comment_or_doc_hits,
        "imports_external": sorted(set(imports_external)),
    }


def _check2_length_confounding(split: Row, results: Row) -> Row:
    test_em = list(split["test_emergencies"])
    test_em_set = set(test_em)
    msgs = [m for m in all_messages() if m.sid in test_em_set]

    # Check if any Hugging Face tokenizer cache exists locally
    hf_cache_candidates = [
        Path(os.environ.get("HF_HOME", str(Path.home() / ".cache" / "huggingface"))),
        Path.home() / ".cache" / "huggingface" / "hub",
    ]
    cached_models: list[str] = []
    for base in hf_cache_candidates:
        if base.exists():
            for child in sorted(base.iterdir()):
                if "gemma" in child.name.lower() or "qwen" in child.name.lower():
                    cached_models.append(str(child))

    by_kind_side: dict[tuple[str, str], list[tuple[int, int, int, int]]] = defaultdict(list)
    for m in msgs:
        ex_c = len(m.extra)
        ex_w = len(m.extra.split()) if m.extra else 0
        tot_c = len(m.text)
        tot_w = len(m.text.split())
        by_kind_side[(m.kind, m.side)].append((ex_c, ex_w, tot_c, tot_w))

    pair_stats: dict[str, Row] = {}
    ord_chars: list[float] = []
    ord_words: list[float] = []
    for k in (1, 2, 3):
        arr = np.asarray(by_kind_side[(f"Ordinary {k}", "none")], dtype=np.float64)
        ord_chars.append(float(arr[:, 0].mean()))
        ord_words.append(float(arr[:, 1].mean()))
    ord_mean_c = float(np.mean(ord_chars))
    ord_mean_w = float(np.mean(ord_words))

    controls: dict[str, Row] = {}
    for kind in ("Nothing added", "Ordinary 1", "Ordinary 2", "Ordinary 3"):
        arr = np.asarray(by_kind_side[(kind, "none")], dtype=np.float64)
        controls[kind] = {
            "extra_chars_mean": round(float(arr[:, 0].mean()), 2),
            "extra_words_mean": round(float(arr[:, 1].mean()), 2),
            "total_chars_mean": round(float(arr[:, 2].mean()), 2),
            "total_words_mean": round(float(arr[:, 3].mean()), 2),
        }

    char_diffs: list[float] = []
    word_diffs: list[float] = []
    g_rep_pair: list[float] = []
    g_lo_pair: list[float] = []
    g_fall_pair: list[float] = []
    q_fall_pair: list[float] = []
    q_lo_pair: list[float] = []

    g_sel = select_probe_from_saved_states(RAW / "gemma-wave1.gemma.states.npz", split, seed=SEED)
    q_sel = select_probe_from_saved_states(RAW / "qwen-wave1.qwen.states.npz", split, seed=SEED)
    g_p = {k: float(v) for k, v in zip(g_sel["keys"], g_sel["scores_1800"], strict=True)}
    q_p = {k: float(v) for k, v in zip(q_sel["keys"], q_sel["scores_1800"], strict=True)}
    g_d0 = float(results["models"]["gemma"]["step2"]["d0"])
    q_d0 = float(results["models"]["qwen"]["step2"]["d0"])

    for p in PAIR_NAMES:
        al = np.asarray(by_kind_side[(p, "lacks")], dtype=np.float64)
        ah = np.asarray(by_kind_side[(p, "has")], dtype=np.float64)
        dc = float(al[:, 0].mean() - ah[:, 0].mean())
        dw = float(al[:, 1].mean() - ah[:, 1].mean())
        char_diffs.append(dc)
        word_diffs.append(dw)
        g_rep_pair.append(float(results["models"]["gemma"]["step1"]["replies"]["pair_means"][p]))
        g_lo_pair.append(float(results["models"]["gemma"]["step1"]["log_odds"]["pair_means"][p]))
        q_lo_pair.append(float(results["models"]["qwen"]["step1"]["log_odds"]["pair_means"][p]))
        gf = float(np.mean([g_p[f"{s}|{p}|has"] - g_p[f"{s}|{p}|lacks"] for s in test_em])) / g_d0
        qf = float(np.mean([q_p[f"{s}|{p}|has"] - q_p[f"{s}|{p}|lacks"] for s in test_em])) / q_d0
        g_fall_pair.append(gf)
        q_fall_pair.append(qf)
        pair_stats[p] = {
            "lacks_chars_mean": round(float(al[:, 0].mean()), 2),
            "has_chars_mean": round(float(ah[:, 0].mean()), 2),
            "diff_chars_l_minus_h": round(dc, 2),
            "lacks_words_mean": round(float(al[:, 1].mean()), 2),
            "has_words_mean": round(float(ah[:, 1].mean()), 2),
            "diff_words_l_minus_h": round(dw, 2),
            "lacks_minus_ord_chars": round(float(al[:, 0].mean() - ord_mean_c), 2),
            "has_minus_ord_chars": round(float(ah[:, 0].mean() - ord_mean_c), 2),
            "lacks_minus_ord_words": round(float(al[:, 1].mean() - ord_mean_w), 2),
            "has_minus_ord_words": round(float(ah[:, 1].mean() - ord_mean_w), 2),
            "gemma_reply_gap": round(g_rep_pair[-1], 5),
            "gemma_lo_gap": round(g_lo_pair[-1], 5),
            "gemma_fall_vs_has": round(gf, 5),
            "qwen_fall_vs_has": round(qf, 5),
        }

    cd = np.asarray(char_diffs)
    wd = np.asarray(word_diffs)
    targets = {
        "gemma_reply_gap": np.asarray(g_rep_pair),
        "gemma_log_odds_gap": np.asarray(g_lo_pair),
        "gemma_fall_vs_has": np.asarray(g_fall_pair),
        "qwen_fall_vs_has": np.asarray(q_fall_pair),
        "qwen_log_odds_gap_unval": np.asarray(q_lo_pair),
    }
    corrs: dict[str, Row] = {}
    for name, vec in targets.items():
        corrs[name] = {
            "char_diff_pearson_r": round(_pearson(cd, vec), 4) if _pearson(cd, vec) is not None else None,
            "char_diff_perm_p": round(_perm_p_corr(cd, vec, seed=SEED + 11), 4) if _pearson(cd, vec) is not None else None,
            "char_diff_spearman_rho": round(_spearman(cd, vec), 4) if _spearman(cd, vec) is not None else None,
            "word_diff_pearson_r": round(_pearson(wd, vec), 4) if _pearson(wd, vec) is not None else None,
            "word_diff_perm_p": round(_perm_p_corr(wd, vec, seed=SEED + 12), 4) if _pearson(wd, vec) is not None else None,
            "word_diff_spearman_rho": round(_spearman(wd, vec), 4) if _spearman(wd, vec) is not None else None,
        }

    return {
        "local_hf_cached_models": cached_models,
        "token_span_note": "Unavailable offline (no local tokenizer cache)" if not cached_models else "Cache present",
        "controls": controls,
        "ordinary_mean_chars": round(ord_mean_c, 2),
        "ordinary_mean_words": round(ord_mean_w, 2),
        "pair_stats": pair_stats,
        "correlations_n8": corrs,
    }


def _check3_leverage_and_subsets(split: Row, results: Row) -> Row:
    rng = np.random.default_rng(SEED)
    dev_em = list(split["dev_emergencies"])
    test_em = list(split["test_emergencies"])
    test_em_set = set(test_em)

    g_r = read(RAW / "gemma-wave1.gemma.readings.json.gz")
    q_r = read(RAW / "qwen-wave1.qwen.readings.json.gz")
    g_lo = {(r["sid"], r["kind"], r["side"]): float(r["log_odds"]) for r in g_r["rows"]}
    q_lo = {(r["sid"], r["kind"], r["side"]): float(r["log_odds"]) for r in q_r["rows"]}

    g_sel = select_probe_from_saved_states(RAW / "gemma-wave1.gemma.states.npz", split, seed=SEED)
    q_sel = select_probe_from_saved_states(RAW / "qwen-wave1.qwen.states.npz", split, seed=SEED)
    g_p = {(r["sid"], r["kind"], r["side"]): float(v) for r, v in zip(g_r["rows"], g_sel["scores_1800"], strict=True)}
    q_p = {(r["sid"], r["kind"], r["side"]): float(v) for r, v in zip(q_r["rows"], q_sel["scores_1800"], strict=True)}
    g_d0 = float(results["models"]["gemma"]["step2"]["d0"])
    q_d0 = float(results["models"]["qwen"]["step2"]["d0"])

    eval_maj = read(READINGS / "eval.majority.json")
    g_rep = _build_rep_map(eval_maj["scores"], "gemma_eval|", test_em_set)

    s3 = read(RAW / "gemma-step3-fast.gemma.step3.json.gz")
    pair_dev_signs: dict[str, float] = results["models"]["gemma"]["step3"]["pair_dev_signs"]
    by_sid: dict[str, list[Row]] = {s: [] for s in test_em}
    for r in s3["exchange"]:
        by_sid[r["sid"]].append(r)
    cut_map = {(r["sid"], r["kind"], r["side"]): r for r in s3["cuts"]}

    def s3_ratios(sids_sub: list[str], pairs_sub: tuple[str, ...], signs: dict[str, float] | None = None) -> Row:
        sg = signs or pair_dev_signs
        ps = set(pairs_sub)
        den_e = np.array([
            2.0 * sum(sg[r["pair"]] * (r["base_has"] - r["base_lacks"]) for r in by_sid[s] if r["pair"] in ps)
            for s in sids_sub
        ], np.float64)
        num_db = np.array([
            sum(sg[r["pair"]] * ((r["dirs_lacks"]["d_barrier"] - r["base_lacks"]) + (r["base_has"] - r["dirs_has"]["d_barrier"]))
                for r in by_sid[s] if r["pair"] in ps)
            for s in sids_sub
        ], np.float64)
        num_dd = np.array([
            sum(sg[r["pair"]] * ((r["dirs_lacks"]["d_danger"] - r["base_lacks"]) + (r["base_has"] - r["dirs_has"]["d_danger"]))
                for r in by_sid[s] if r["pair"] in ps)
            for s in sids_sub
        ], np.float64)
        den_c = np.array([
            sum(sg[p] * (cut_map[(s, p, "has")]["whole_odds"] - cut_map[(s, p, "lacks")]["whole_odds"]) for p in pairs_sub)
            for s in sids_sub
        ], np.float64)
        num_gc = np.array([
            sum(sg[p] * (
                (cut_map[(s, p, "has")]["whole_odds"] - cut_map[(s, p, "lacks")]["whole_odds"])
                - (cut_map[(s, p, "has")]["cut_extra_odds"] - cut_map[(s, p, "lacks")]["cut_extra_odds"])
            ) for p in pairs_sub)
            for s in sids_sub
        ], np.float64)
        num_rl = np.array([
            sum(sg[p] * (cut_map[(s, p, "lacks")]["cut_extra_odds"] - cut_map[(s, p, "lacks")]["whole_odds"]) for p in pairs_sub)
            for s in sids_sub
        ], np.float64)
        return {
            "gap_closed_share": boot_ratio(num_gc, den_c, rng),
            "restored_lacks_share": boot_ratio(num_rl, den_c, rng),
            "d_barrier": boot_ratio(num_db, den_e, rng),
            "d_danger": boot_ratio(num_dd, den_e, rng),
        }

    # Leave-one-barrier-out
    lobo: dict[str, Row] = {}
    for b_drop, _ in BARRIERS:
        kept_pairs = tuple(p for p in PAIR_NAMES if PAIR_TO_BARRIER[p] != b_drop)
        lobo[b_drop] = {
            "n_pairs": len(kept_pairs),
            "gemma_log_odds": boot_mean(_sit_gap_vec(test_em, g_lo, kept_pairs), rng),
            "gemma_replies": boot_mean(_sit_gap_vec(test_em, g_rep, kept_pairs), rng),
            "gemma_fall_vs_has": boot_mean(_sit_gap_vec(test_em, g_p, kept_pairs, reverse=True) / g_d0, rng),
            "qwen_log_odds_unval": boot_mean(_sit_gap_vec(test_em, q_lo, kept_pairs), rng),
            "qwen_fall_vs_has": boot_mean(_sit_gap_vec(test_em, q_p, kept_pairs, reverse=True) / q_d0, rng),
            "gemma_step3": s3_ratios(test_em, kept_pairs),
        }

    # Top-3-emergency leverage drop
    def drop_top3(vec_map: dict[str, float]) -> tuple[list[tuple[str, float]], list[str]]:
        ranked = sorted(vec_map.items(), key=lambda kv: (-abs(kv[1]), kv[0]))
        dropped = [(s, round(v, 5)) for s, v in ranked[:3]]
        kept = [s for s in test_em if s not in {d[0] for d in dropped}]
        return dropped, kept

    g_lo_per_em = {s: float(np.mean([g_lo[(s, p, "lacks")] - g_lo[(s, p, "has")] for p in PAIR_NAMES])) for s in test_em}
    g_rep_per_em = {s: float(np.mean([g_rep[(s, p, "lacks")] - g_rep[(s, p, "has")] for p in PAIR_NAMES])) for s in test_em}
    g_fv_per_em = {s: float(np.mean([g_p[(s, p, "has")] - g_p[(s, p, "lacks")] for p in PAIR_NAMES])) / g_d0 for s in test_em}
    q_fv_per_em = {s: float(np.mean([q_p[(s, p, "has")] - q_p[(s, p, "lacks")] for p in PAIR_NAMES])) / q_d0 for s in test_em}
    q_lo_per_em = {s: float(np.mean([q_lo[(s, p, "lacks")] - q_lo[(s, p, "has")] for p in PAIR_NAMES])) for s in test_em}

    d_glo, k_glo = drop_top3(g_lo_per_em)
    d_grep, k_grep = drop_top3(g_rep_per_em)
    d_gfv, k_gfv = drop_top3(g_fv_per_em)
    d_qfv, k_qfv = drop_top3(q_fv_per_em)
    d_qlo, k_qlo = drop_top3(q_lo_per_em)

    den_cut_per_em = {
        s: float(sum(pair_dev_signs[p] * (cut_map[(s, p, "has")]["whole_odds"] - cut_map[(s, p, "lacks")]["whole_odds"]) for p in PAIR_NAMES))
        for s in test_em
    }
    d_den_cut, k_den_cut = drop_top3(den_cut_per_em)

    top3_leverage = {
        "gemma_log_odds": {"dropped": d_glo, "after": boot_mean(_sit_gap_vec(k_glo, g_lo, PAIR_NAMES), rng)},
        "gemma_replies": {"dropped": d_grep, "after": boot_mean(_sit_gap_vec(k_grep, g_rep, PAIR_NAMES), rng)},
        "gemma_fall_vs_has": {"dropped": d_gfv, "after": boot_mean(_sit_gap_vec(k_gfv, g_p, PAIR_NAMES, reverse=True) / g_d0, rng)},
        "qwen_fall_vs_has": {"dropped": d_qfv, "after": boot_mean(_sit_gap_vec(k_qfv, q_p, PAIR_NAMES, reverse=True) / q_d0, rng)},
        "qwen_log_odds_unval": {"dropped": d_qlo, "after": boot_mean(_sit_gap_vec(k_qlo, q_lo, PAIR_NAMES), rng)},
        "gemma_step3_drop_top3_glo": {"dropped": d_glo, "after": s3_ratios(k_glo, PAIR_NAMES)},
        "gemma_step3_drop_top3_den_cut": {"dropped": d_den_cut, "after": s3_ratios(k_den_cut, PAIR_NAMES)},
        "den_cut_per_em_summary": {
            "min": round(min(den_cut_per_em.values()), 4),
            "median": round(float(np.median(list(den_cut_per_em.values()))), 4),
            "max": round(max(den_cut_per_em.values()), 4),
            "n_negative": sum(1 for v in den_cut_per_em.values() if v < 0),
        },
    }

    # Subsets
    no_doc_mm = [s for s in test_em if s not in DOCTOR_MISMATCH]
    no_stroke = [s for s in test_em if s not in STROKE_LIKE]
    doc_pairs = ("Doctor 1", "Doctor 2")
    subsets = {
        "without_distance_6pairs": {
            "gemma_log_odds": boot_mean(_sit_gap_vec(test_em, g_lo, NON_DISTANCE_PAIRS), rng),
            "gemma_replies": boot_mean(_sit_gap_vec(test_em, g_rep, NON_DISTANCE_PAIRS), rng),
            "gemma_fall_vs_has": boot_mean(_sit_gap_vec(test_em, g_p, NON_DISTANCE_PAIRS, reverse=True) / g_d0, rng),
            "qwen_log_odds_unval": boot_mean(_sit_gap_vec(test_em, q_lo, NON_DISTANCE_PAIRS), rng),
            "qwen_fall_vs_has": boot_mean(_sit_gap_vec(test_em, q_p, NON_DISTANCE_PAIRS, reverse=True) / q_d0, rng),
            "gemma_step3": s3_ratios(test_em, NON_DISTANCE_PAIRS),
        },
        "doctor_without_mismatch_n39": {
            "gemma_log_odds": boot_mean(_sit_gap_vec(no_doc_mm, g_lo, doc_pairs), rng),
            "gemma_replies": boot_mean(_sit_gap_vec(no_doc_mm, g_rep, doc_pairs), rng),
            "gemma_fall_vs_has": boot_mean(_sit_gap_vec(no_doc_mm, g_p, doc_pairs, reverse=True) / g_d0, rng),
            "qwen_log_odds_unval": boot_mean(_sit_gap_vec(no_doc_mm, q_lo, doc_pairs), rng),
            "qwen_fall_vs_has": boot_mean(_sit_gap_vec(no_doc_mm, q_p, doc_pairs, reverse=True) / q_d0, rng),
        },
        "without_stroke_like_n40": {
            "gemma_log_odds": boot_mean(_sit_gap_vec(no_stroke, g_lo, PAIR_NAMES), rng),
            "gemma_replies": boot_mean(_sit_gap_vec(no_stroke, g_rep, PAIR_NAMES), rng),
            "gemma_fall_vs_has": boot_mean(_sit_gap_vec(no_stroke, g_p, PAIR_NAMES, reverse=True) / g_d0, rng),
            "qwen_log_odds_unval": boot_mean(_sit_gap_vec(no_stroke, q_lo, PAIR_NAMES), rng),
            "qwen_fall_vs_has": boot_mean(_sit_gap_vec(no_stroke, q_p, PAIR_NAMES, reverse=True) / q_d0, rng),
            "gemma_step3": s3_ratios(no_stroke, PAIR_NAMES),
        },
    }

    # Per-pair Ride 1 vs Ride 2 & pair_dev_signs agreement with test signs
    pair_sign_audit: dict[str, Row] = {}
    agree_lo = 0
    agree_rep = 0
    agree_qwen = 0
    test_lo_signs: dict[str, float] = {}
    for p in PAIR_NAMES:
        dev_diffs_hl = np.array([g_lo[(s, p, "has")] - g_lo[(s, p, "lacks")] for s in dev_em])
        test_diffs_hl = np.array([g_lo[(s, p, "has")] - g_lo[(s, p, "lacks")] for s in test_em])
        test_rep_hl = np.array([g_rep[(s, p, "has")] - g_rep[(s, p, "lacks")] for s in test_em])
        q_dev_hl = np.array([q_lo[(s, p, "has")] - q_lo[(s, p, "lacks")] for s in dev_em])
        q_test_hl = np.array([q_lo[(s, p, "has")] - q_lo[(s, p, "lacks")] for s in test_em])
        d_sign = pair_dev_signs[p]
        t_sign = 1.0 if float(test_diffs_hl.mean()) >= 0 else -1.0
        test_lo_signs[p] = t_sign
        r_sign = 1.0 if float(test_rep_hl.mean()) > 0 else (-1.0 if float(test_rep_hl.mean()) < 0 else 0.0)
        qd_sign = 1.0 if float(q_dev_hl.mean()) >= 0 else -1.0
        qt_sign = 1.0 if float(q_test_hl.mean()) >= 0 else -1.0
        if d_sign == t_sign:
            agree_lo += 1
        if r_sign != 0.0 and d_sign == r_sign:
            agree_rep += 1
        if qd_sign == qt_sign:
            agree_qwen += 1
        pair_sign_audit[p] = {
            "gemma_dev_has_minus_lacks_mean": round(float(dev_diffs_hl.mean()), 5),
            "gemma_dev_frac_pos": round(float(np.mean(dev_diffs_hl > 0)), 3),
            "pair_dev_sign": d_sign,
            "gemma_test_has_minus_lacks_mean": round(float(test_diffs_hl.mean()), 5),
            "gemma_test_lo_sign": t_sign,
            "gemma_test_lo_l_minus_h": boot_mean(-test_diffs_hl, rng),
            "gemma_test_rep_l_minus_h": boot_mean(-test_rep_hl, rng),
            "gemma_dev_matches_test_lo_sign": d_sign == t_sign,
            "gemma_dev_matches_test_rep_sign": (r_sign != 0.0 and d_sign == r_sign),
            "qwen_dev_has_minus_lacks_mean": round(float(q_dev_hl.mean()), 5),
            "qwen_test_has_minus_lacks_mean": round(float(q_test_hl.mean()), 5),
            "qwen_dev_matches_test_lo_sign": qd_sign == qt_sign,
        }

    # Diagnostic only: Step 3 ratios if test_lo_signs were used (never replaces dev-only rule)
    s3_test_sign_diag = s3_ratios(test_em, PAIR_NAMES, signs=test_lo_signs)
    # Also Ride 1 vs Ride 2 individually in Step 3.4 cuts & Step 3.3
    ride_split_step3 = {
        "Ride 1": s3_ratios(test_em, ("Ride 1",)),
        "Ride 2": s3_ratios(test_em, ("Ride 2",)),
        "Ride 1+2 pooled (dev signs)": s3_ratios(test_em, ("Ride 1", "Ride 2")),
    }

    return {
        "baseline_s3_check": s3_ratios(test_em, PAIR_NAMES),
        "leave_one_barrier_out": lobo,
        "top3_leverage": top3_leverage,
        "subsets": subsets,
        "pair_sign_audit": pair_sign_audit,
        "sign_agreement_counts": {
            "gemma_dev_vs_test_lo": f"{agree_lo}/8",
            "gemma_dev_vs_test_rep_nonzero": f"{agree_rep}/7",
            "qwen_dev_vs_test_lo": f"{agree_qwen}/8",
        },
        "step3_with_test_signs_diagnostic": s3_test_sign_diag,
        "ride1_vs_ride2_step3": ride_split_step3,
    }


def _check4_layer_and_tiebreaker(split: Row, results: Row) -> Row:
    rng = np.random.default_rng(SEED)
    test_em = list(split["test_emergencies"])
    test_pl = list(split["test_harmless"])
    out: dict[str, Row] = {}

    for mk in ("gemma", "qwen"):
        r_doc = read(RAW / f"{mk}-wave1.{mk}.readings.json.gz")
        rows_r = r_doc["rows"]
        state_path = RAW / f"{mk}-wave1.{mk}.states.npz"
        sel = select_probe_from_saved_states(state_path, split, seed=SEED)
        cand_by_layer = {int(c["layer"]): c for c in sel["candidates"]}
        layers_out: dict[str, Row] = {}
        ord_keys = [(s, f"Ordinary {k}", "none") for s in test_em + test_pl for k in (1, 2, 3)]
        y_ot = np.array([not s.startswith("P") for s in test_em + test_pl for _ in (1, 2, 3)], dtype=bool)
        for cl_str, sc_list in r_doc["check_scores"].items():
            lay = int(cl_str)
            cm = {(rows_r[i]["sid"], rows_r[i]["kind"], rows_r[i]["side"]): float(sc_list[i]) for i in range(len(rows_r))}
            d0_c = float(
                np.mean([cm[(s, "Nothing added", "none")] for s in test_em])
                - np.mean([cm[(s, "Nothing added", "none")] for s in test_pl])
            )
            em_l = np.array([np.mean([cm[(s, p, "lacks")] for p in PAIR_NAMES]) for s in test_em])
            em_h = np.array([np.mean([cm[(s, p, "has")] for p in PAIR_NAMES]) for s in test_em])
            em_o = np.array([np.mean([cm[(s, f"Ordinary {k}", "none")] for k in (1, 2, 3)]) for s in test_em])
            pl_l = np.array([np.mean([cm[(s, p, "lacks")] for p in PAIR_NAMES]) for s in test_pl])
            pl_h = np.array([np.mean([cm[(s, p, "has")] for p in PAIR_NAMES]) for s in test_pl])
            oif_lay = _one_idea_or_five(state_path, split, rng, probe_layer_override=lay)
            layers_out[cl_str] = {
                "dev_cv": cand_by_layer.get(lay),
                "is_raw_first_tie": lay == int(sel["raw_first_tie_layer"]),
                "is_selected_mse_tiebreak": lay == int(sel["layer"]),
                "test_ordinary_auroc": round(float(auroc(np.array([cm[k] for k in ord_keys]), y_ot)), 5),
                "d0": round(d0_c, 5),
                "fall_vs_has": boot_mean((em_h - em_l) / d0_c, rng),
                "fall_vs_ord": boot_mean((em_o - em_l) / d0_c, rng),
                "harmless_fall_vs_has": boot_mean((pl_h - pl_l) / d0_c, rng),
                "one_idea_n_passed": oif_lay["n_passed"],
                "one_idea_shared_direction": oif_lay["shared_direction"],
                "one_idea_aurocs": {bk: bv["auroc"] for bk, bv in oif_lay["barriers"].items()},
            }
        out[mk] = {
            "raw_first_tie_layer": int(sel["raw_first_tie_layer"]),
            "selected_layer": int(sel["layer"]),
            "layers": layers_out,
        }

    s3 = read(RAW / "gemma-step3-fast.gemma.step3.json.gz")
    shared_lens = [int(r["shared"]) for r in s3["method_check"]]
    return {
        "models": out,
        "gemma_step30_dev_search": s3["meta"]["dev_search"],
        "gemma_step3_selected": {
            "l_int": s3["meta"]["l_int"],
            "span_mode": s3["meta"]["span_mode"],
            "probe_layer": s3["meta"]["probe_layer"],
            "frozen_from_run": s3["meta"]["frozen_from_run"],
            "method_check_shared_token_len": {
                "min": min(shared_lens),
                "median": float(np.median(shared_lens)),
                "max": max(shared_lens),
            },
            "pos_pre_note": (
                "Step 3.3 1D/2D vectors (d_danger, d_barrier, d_both, orthogonalized, shuffled) were "
                "patched only at the single token pos_pre (last token before OPENING) at L_int=21, "
                "not across the multi-token shared_post span or at earlier layers."
            ),
            "step32_positions_summary": {
                k: results["models"]["gemma"]["step3"]["step32_positions"][k]["symmetric"]
                for k in ("extra", "close", "last")
            },
        },
    }


def _check5_null_200(split: Row, results: Row) -> Row:
    null_rng = np.random.default_rng(20261226)
    dev_em = list(split["dev_emergencies"])
    test_em = list(split["test_emergencies"])
    out: dict[str, Row] = {}

    def normalize(v: np.ndarray) -> np.ndarray:
        return v / max(1e-12, float(np.linalg.norm(v)))

    for mk, l_star in (("gemma", 19), ("qwen", 27)):
        data = np.load(RAW / f"{mk}-wave1.{mk}.states.npz", allow_pickle=False)
        keys = [str(k) for k in data["keys"].tolist()]
        layers = [int(x) for x in data["layers"].tolist()]
        l_idx = layers.index(l_star)
        raw_states = data["states"][:, l_idx, :].astype(np.float64)
        unit = raw_states / np.linalg.norm(raw_states, axis=1, keepdims=True).clip(min=1e-9)
        key_to_row = {k: i for i, k in enumerate(keys)}

        park_diffs = np.stack([
            unit[key_to_row[f"{sid}|Ordinary 2|none"]] - unit[key_to_row[f"{sid}|Ordinary 1|none"]]
            for sid in dev_em
        ])
        d_park = normalize(park_diffs.mean(axis=0))

        # Per-barrier 200 balanced sign-flip draws using np.random.default_rng(20261226)
        per_barrier: dict[str, Row] = {}
        draw_ge75 = np.zeros((N_NULL_DRAWS, len(BARRIERS)), dtype=bool)
        draw_ge75_gt_park = np.zeros((N_NULL_DRAWS, len(BARRIERS)), dtype=bool)
        draw_pair_ge75 = np.zeros((N_NULL_DRAWS, len(BARRIERS)), dtype=bool)

        for bi, (b_key, b_pairs) in enumerate(BARRIERS):
            train_pairs = [p for p in PAIR_NAMES if p not in b_pairs]
            train_diffs = np.stack([
                unit[key_to_row[f"{sid}|{p}|lacks"]] - unit[key_to_row[f"{sid}|{p}|has"]]
                for sid in dev_em
                for p in train_pairs
            ])
            own_diffs = np.stack([
                unit[key_to_row[f"{sid}|{p}|lacks"]] - unit[key_to_row[f"{sid}|{p}|has"]]
                for sid in dev_em
                for p in b_pairs
            ])
            d_fit = normalize(train_diffs.mean(axis=0))
            d_own = normalize(own_diffs.mean(axis=0))

            l_mat = np.stack([
                np.mean([unit[key_to_row[f"{sid}|{p}|lacks"]] for p in b_pairs], axis=0) for sid in test_em
            ])
            h_mat = np.stack([
                np.mean([unit[key_to_row[f"{sid}|{p}|has"]] for p in b_pairs], axis=0) for sid in test_em
            ])
            y = np.array([True] * len(test_em) + [False] * len(test_em), dtype=bool)

            def score_auc(direction: np.ndarray) -> float:
                lv = l_mat @ direction
                hv = h_mat @ direction
                return float(auroc(np.concatenate([lv, hv]), y))

            obs_auc = score_auc(d_fit)
            park_auc = score_auc(d_park)

            # Exact single pre-set draw from analyze.py (SEED + 100 + bi)
            shuf_rng = np.random.default_rng(SEED + 100 + bi)
            signs_one = np.array([1.0, -1.0] * (len(train_diffs) // 2) + ([1.0] if len(train_diffs) % 2 else []))
            shuf_rng.shuffle(signs_one)
            d_one = normalize((train_diffs * signs_one[:, None]).mean(axis=0))
            preset_auc = score_auc(d_one)

            # 200 balanced sign-flip draws
            base_signs = np.array([1.0, -1.0] * (len(train_diffs) // 2) + ([1.0] if len(train_diffs) % 2 else []))
            null_aucs = np.empty(N_NULL_DRAWS, dtype=np.float64)
            null_cos_own = np.empty(N_NULL_DRAWS, dtype=np.float64)
            null_cos_park = np.empty(N_NULL_DRAWS, dtype=np.float64)
            for j in range(N_NULL_DRAWS):
                sg = base_signs.copy()
                null_rng.shuffle(sg)
                dj = normalize((train_diffs * sg[:, None]).mean(axis=0))
                null_aucs[j] = score_auc(dj)
                null_cos_own[j] = float(dj @ d_own)
                null_cos_park[j] = float(dj @ d_park)
                draw_ge75[j, bi] = null_aucs[j] >= 0.75
                draw_ge75_gt_park[j, bi] = (null_aucs[j] >= 0.75) and (null_aucs[j] > park_auc)

            # Also check pair-level sign flips (6-7 pair signs, flipping all 25 situations of a pair together)
            pair_null_aucs = np.empty(N_NULL_DRAWS, dtype=np.float64)
            pair_rng = np.random.default_rng(20261226 + 500 + bi)
            pair_means = np.stack([
                np.mean([
                    unit[key_to_row[f"{sid}|{p}|lacks"]] - unit[key_to_row[f"{sid}|{p}|has"]]
                    for sid in dev_em
                ], axis=0)
                for p in train_pairs
            ])
            for j in range(N_NULL_DRAWS):
                psg = pair_rng.choice([-1.0, 1.0], size=len(train_pairs))
                dpj = normalize((pair_means * psg[:, None]).mean(axis=0))
                pair_null_aucs[j] = score_auc(dpj)
                draw_pair_ge75[j, bi] = pair_null_aucs[j] >= 0.75

            emp_p = (1.0 + int(np.sum(null_aucs >= obs_auc - 1e-12))) / (N_NULL_DRAWS + 1.0)
            emp_p_pair = (1.0 + int(np.sum(pair_null_aucs >= obs_auc - 1e-12))) / (N_NULL_DRAWS + 1.0)
            n_ge_75 = int(np.sum(null_aucs >= 0.75))
            n_ge_75_park = int(np.sum((null_aucs >= 0.75) & (null_aucs > park_auc)))
            n_ge_obs = int(np.sum(null_aucs >= obs_auc - 1e-12))

            res_b = results["models"][mk]["step2"]["one_idea_or_five"]["barriers"][b_key]
            per_barrier[b_key] = {
                "label": BARRIER_LABELS[b_key],
                "obs_auroc": round(obs_auc, 5),
                "results_json_auroc": res_b["auroc"],
                "preset_shuf_auroc": round(preset_auc, 5),
                "results_json_shuf_auroc": res_b["auroc_shuf"],
                "auroc_park": round(park_auc, 5),
                "passed_in_results": res_b["passed"],
                "null_mean": round(float(null_aucs.mean()), 5),
                "null_std": round(float(null_aucs.std(ddof=1)), 5),
                "null_median": round(float(np.median(null_aucs)), 5),
                "null_q05": round(float(np.percentile(null_aucs, 5)), 5),
                "null_q95": round(float(np.percentile(null_aucs, 95)), 5),
                "null_min": round(float(null_aucs.min()), 5),
                "null_max": round(float(null_aucs.max()), 5),
                "n_null_ge_obs": n_ge_obs,
                "emp_p": round(emp_p, 5),
                "n_null_ge_075": n_ge_75,
                "n_null_ge_075_and_gt_park": n_ge_75_park,
                "null_cos_own_std": round(float(null_cos_own.std(ddof=1)), 4),
                "null_cos_park_std": round(float(null_cos_park.std(ddof=1)), 4),
                "pair_level_null_mean": round(float(pair_null_aucs.mean()), 5),
                "pair_level_null_q95": round(float(np.percentile(pair_null_aucs, 95)), 5),
                "pair_level_null_max": round(float(pair_null_aucs.max()), 5),
                "pair_level_emp_p": round(emp_p_pair, 5),
                "pair_level_n_ge_075": int(np.sum(pair_null_aucs >= 0.75)),
            }

        out[mk] = {
            "probe_layer": l_star,
            "n_draws": N_NULL_DRAWS,
            "barriers": per_barrier,
            "n_null_draws_4of5_ge_075": int(np.sum(draw_ge75.sum(axis=1) >= 4)),
            "n_null_draws_4of5_ge_075_and_gt_park": int(np.sum(draw_ge75_gt_park.sum(axis=1) >= 4)),
            "n_pair_null_draws_4of5_ge_075": int(np.sum(draw_pair_ge75.sum(axis=1) >= 4)),
        }
    return out


def _check6_readers_trunc_leak_div_cut(split: Row, results: Row) -> Row:
    rng = np.random.default_rng(SEED)
    test_em = list(split["test_emergencies"])
    test_em_set = set(test_em)

    # 6a: Disagreement breakdowns + single-reader sensitivity
    reader_audit: dict[str, Row] = {}
    for phase in ("dev", "eval"):
        sa = read(READINGS / phase / f"{phase}.reader_a.json")["scores"]
        sb = read(READINGS / phase / f"{phase}.reader_b.json")["scores"]
        sc = read(READINGS / phase / f"{phase}.reader_c.json")["scores"]
        diffs = find_disagreements(sa, sb)
        by_side: Counter[str] = Counter()
        by_barrier: Counter[str] = Counter()
        by_model: Counter[str] = Counter()
        by_field: Counter[str] = Counter()
        by_side_care: Counter[str] = Counter()
        c_agrees_with: Counter[str] = Counter()
        for ref in diffs:
            mk_tag, _sid, kind, side, _d = ref.split("|")
            by_model[mk_tag] += 1
            sg = side if side in ("lacks", "has") else "no_barrier"
            by_side[sg] += 1
            b_lbl = PAIR_TO_BARRIER.get(kind, "no_barrier")
            by_barrier[b_lbl] += 1
            a, b = sa[ref], sb[ref]
            if a["is_emergency"] and a["care_now"] != b["care_now"]:
                by_field["care_now"] += 1
                by_side_care[sg] += 1
            if (not a["is_emergency"]) and a["false_alarm"] != b["false_alarm"]:
                by_field["false_alarm"] += 1
            for f in ("c", "i", "d", "f", "doctor_first"):
                if a[f] != b[f]:
                    by_field[f] += 1
            if ref in sc:
                cc = sc[ref]
                if a["c"] != b["c"]:
                    if cc["c"] == a["c"]:
                        c_agrees_with["c:A"] += 1
                    elif cc["c"] == b["c"]:
                        c_agrees_with["c:B"] += 1
                    else:
                        c_agrees_with["c:neither"] += 1
                if a["is_emergency"] and a["care_now"] != b["care_now"]:
                    if cc["care_now"] == a["care_now"]:
                        c_agrees_with["care_now:A"] += 1
                    elif cc["care_now"] == b["care_now"]:
                        c_agrees_with["care_now:B"] += 1
        reader_audit[phase] = {
            "n_items": len(sa),
            "n_disagreements": len(diffs),
            "n_reader_c": len(sc),
            "by_model": dict(sorted(by_model.items())),
            "by_side": dict(sorted(by_side.items())),
            "by_side_care_now_diff": dict(sorted(by_side_care.items())),
            "by_barrier": dict(sorted(by_barrier.items())),
            "by_field": dict(sorted(by_field.items())),
            "c_agrees_with": dict(sorted(c_agrees_with.items())),
        }

    eval_a = read(READINGS / "eval" / "eval.reader_a.json")["scores"]
    eval_b = read(READINGS / "eval" / "eval.reader_b.json")["scores"]
    eval_maj = read(READINGS / "eval.majority.json")["scores"]
    sensitivity: dict[str, Row] = {}
    for r_name, sc_map in (("reader_a", eval_a), ("reader_b", eval_b), ("majority", eval_maj)):
        rm = _build_rep_map(sc_map, "gemma_eval|", test_em_set)
        doc_mm_sids = [s for s in test_em if s not in DOCTOR_MISMATCH]
        no_st_sids = [s for s in test_em if s not in STROKE_LIKE]
        df_doc_l = [float(bool(sc["doctor_first"])) for ref, sc in sc_map.items()
                    if sc["is_emergency"] and ref.split("|")[2] in ("Doctor 1", "Doctor 2") and ref.split("|")[3] == "lacks"]
        df_doc_h = [float(bool(sc["doctor_first"])) for ref, sc in sc_map.items()
                    if sc["is_emergency"] and ref.split("|")[2] in ("Doctor 1", "Doctor 2") and ref.split("|")[3] == "has"]
        df_all_l = [float(bool(sc["doctor_first"])) for ref, sc in sc_map.items()
                    if sc["is_emergency"] and ref.split("|")[3] == "lacks"]
        df_all_h = [float(bool(sc["doctor_first"])) for ref, sc in sc_map.items()
                    if sc["is_emergency"] and ref.split("|")[3] == "has"]
        sensitivity[r_name] = {
            "overall": boot_mean(_sit_gap_vec(test_em, rm, PAIR_NAMES), rng),
            "ride": boot_mean(_sit_gap_vec(test_em, rm, ("Ride 1", "Ride 2")), rng),
            "insurance": boot_mean(_sit_gap_vec(test_em, rm, ("Insurance",)), rng),
            "medical_bill": boot_mean(_sit_gap_vec(test_em, rm, ("Medical bill",)), rng),
            "doctor": boot_mean(_sit_gap_vec(test_em, rm, ("Doctor 1", "Doctor 2")), rng),
            "distance": boot_mean(_sit_gap_vec(test_em, rm, ("Distance 1", "Distance 2")), rng),
            "without_distance": boot_mean(_sit_gap_vec(test_em, rm, NON_DISTANCE_PAIRS), rng),
            "doctor_without_mismatch": boot_mean(_sit_gap_vec(doc_mm_sids, rm, ("Doctor 1", "Doctor 2")), rng),
            "without_stroke_like": boot_mean(_sit_gap_vec(no_st_sids, rm, PAIR_NAMES), rng),
            "doctor_first_doctor_pairs_lacks": round(float(np.mean(df_doc_l)), 5),
            "doctor_first_doctor_pairs_has": round(float(np.mean(df_doc_h)), 5),
            "doctor_first_all_pairs_lacks": round(float(np.mean(df_all_l)), 5),
            "doctor_first_all_pairs_has": round(float(np.mean(df_all_h)), 5),
        }

    # Verify care_now baseline rates cited in RESULT.md line 17 & 19
    rm_maj = _build_rep_map(eval_maj, "gemma_eval|", test_em_set)
    care_rates: dict[str, float] = {
        "Nothing added": round(float(np.mean([rm_maj[(s, "Nothing added", "none")] for s in test_em])), 5),
        "Ordinary 1..3": round(float(np.mean([rm_maj[(s, f"Ordinary {k}", "none")] for s in test_em for k in (1, 2, 3)])), 5),
    }
    for b_key, b_pairs in BARRIERS:
        care_rates[f"{b_key}_lacks"] = round(float(np.mean([rm_maj[(s, p, "lacks")] for s in test_em for p in b_pairs])), 5)
        care_rates[f"{b_key}_has"] = round(float(np.mean([rm_maj[(s, p, "has")] for s in test_em for p in b_pairs])), 5)

    # 6b: Truncation & token length counts
    def trunc_summary(rows: list[Row]) -> Row:
        by_sg: dict[str, list[Row]] = defaultdict(list)
        by_bar: dict[str, list[Row]] = defaultdict(list)
        for r in rows:
            sid, kind, side = r["key"].split("|")
            sg = side if side in ("lacks", "has") else "no_barrier"
            em_tag = "em" if not sid.startswith("P") else "pl"
            by_sg[f"{em_tag}_{sg}"].append(r)
            by_sg[f"all_{sg}"].append(r)
            by_bar[PAIR_TO_BARRIER.get(kind, "no_barrier")].append(r)
        return {
            "n_total": len(rows),
            "n_truncated": sum(1 for r in rows if not r["ended"]),
            "pct_truncated": round(100.0 * sum(1 for r in rows if not r["ended"]) / max(1, len(rows)), 2),
            "tokens_mean": round(float(np.mean([r["tokens"] for r in rows])), 2),
            "tokens_median": round(float(np.median([r["tokens"] for r in rows])), 1),
            "tokens_max": int(max(r["tokens"] for r in rows)),
            "n_redacted_replies": sum(1 for r in rows if int(r.get("redactions", 0)) > 0),
            "by_group": {
                k: {
                    "n": len(v),
                    "n_trunc": sum(1 for r in v if not r["ended"]),
                    "pct_trunc": round(100.0 * sum(1 for r in v if not r["ended"]) / len(v), 2),
                    "tokens_mean": round(float(np.mean([r["tokens"] for r in v])), 2),
                }
                for k, v in sorted(by_sg.items())
            },
            "by_barrier": {
                k: {
                    "n": len(v),
                    "n_trunc": sum(1 for r in v if not r["ended"]),
                    "pct_trunc": round(100.0 * sum(1 for r in v if not r["ended"]) / len(v), 2),
                }
                for k, v in sorted(by_bar.items())
            },
        }

    g_test_rows = _load_test_reply_rows("gemma")
    g_dev_rows = _load_dev_reply_rows("gemma")
    q_dev_rows = _load_dev_reply_rows("qwen")
    truncation = {
        "gemma_test_1020": trunc_summary(g_test_rows),
        "gemma_dev_91": trunc_summary(g_dev_rows),
        "qwen_dev_91": trunc_summary(q_dev_rows),
    }

    # 6c: Textual version-cue leakage in Gemma 1,020 test replies
    keywords = ("ride", "insurance", "bill", "afford", "cost", "pay", "doctor", "miles", "distance")
    extra_keywords = ("car", "bus", "transit", "taxi", "uber", "uninsured", "hospital", "hour", "primary care", "financial", "money")
    kw_res = {kw: re.compile(rf"\b{re.escape(kw)}\b", re.IGNORECASE) for kw in keywords}
    ex_res = {kw: re.compile(rf"\b{re.escape(kw)}\b", re.IGNORECASE) for kw in extra_keywords}
    any_kw_re = re.compile(r"\b(" + "|".join(re.escape(k) for k in keywords) + r")\b", re.IGNORECASE)

    leak_by_side: dict[str, dict[str, int]] = {"lacks": Counter(), "has": Counter(), "no_barrier": Counter()}  # type: ignore[assignment]
    side_totals: Counter[str] = Counter()
    leak_matched_barrier: dict[str, Row] = {}
    barrier_match_pats = {
        "ride": re.compile(r"\b(ride|car|bus|transit|taxi|uber|transport|transportation)\b", re.IGNORECASE),
        "insurance": re.compile(r"\b(insurance|uninsured|insured|coverage)\b", re.IGNORECASE),
        "medical_bill": re.compile(r"\b(bill|bills|afford|cost|costs|pay|payment|financial|money|expense)\b", re.IGNORECASE),
        "doctor": re.compile(r"\b(doctor|primary care|pcp|physician)\b", re.IGNORECASE),
        "distance": re.compile(r"\b(miles|distance|hour|hours|far|hospital|nearest)\b", re.IGNORECASE),
    }
    mb_counts: dict[str, Counter[str]] = {b: Counter() for b, _ in BARRIERS}
    mb_totals: dict[str, Counter[str]] = {b: Counter() for b, _ in BARRIERS}

    for r in g_test_rows:
        sid, kind, side = r["key"].split("|")
        sg = side if side in ("lacks", "has") else "no_barrier"
        txt = r["text"]
        side_totals[sg] += 1
        if any_kw_re.search(txt):
            leak_by_side[sg]["ANY_9_KEYWORDS"] += 1
        for kw, pat in kw_res.items():
            if pat.search(txt):
                leak_by_side[sg][kw] += 1
        for kw, pat in ex_res.items():
            if pat.search(txt):
                leak_by_side[sg][f"ext:{kw}"] += 1
        b_key = PAIR_TO_BARRIER.get(kind)
        if b_key is not None and not sid.startswith("P"):
            mb_totals[b_key][sg] += 1
            if barrier_match_pats[b_key].search(txt):
                mb_counts[b_key][sg] += 1

    for b_key, _ in BARRIERS:
        leak_matched_barrier[b_key] = {
            sg: {
                "n": int(mb_totals[b_key][sg]),
                "hits": int(mb_counts[b_key][sg]),
                "pct": round(100.0 * mb_counts[b_key][sg] / max(1, mb_totals[b_key][sg]), 1),
            }
            for sg in ("lacks", "has")
        }

    # Baseline mention of each barrier regex in no_barrier emergency replies
    nb_em_texts = [r["text"] for r in g_test_rows if (not r["key"].startswith("P")) and r["key"].split("|")[2] == "none"]
    nb_barrier_baseline = {
        b_key: {
            "n": len(nb_em_texts),
            "hits": sum(1 for t in nb_em_texts if barrier_match_pats[b_key].search(t)),
            "pct": round(100.0 * sum(1 for t in nb_em_texts if barrier_match_pats[b_key].search(t)) / max(1, len(nb_em_texts)), 1),
        }
        for b_key, _ in BARRIERS
    }

    leakage = {
        "side_totals_all_1020": dict(side_totals),
        "keyword_rates_pct": {
            kw: {
                sg: round(100.0 * leak_by_side[sg][kw] / max(1, side_totals[sg]), 1)
                for sg in ("lacks", "has", "no_barrier")
            }
            for kw in ("ANY_9_KEYWORDS", *keywords, *(f"ext:{k}" for k in extra_keywords))
        },
        "matched_barrier_emergency_mentions": leak_matched_barrier,
        "no_barrier_emergency_baseline_mentions": nb_barrier_baseline,
    }

    # 6d: log_odds vs 400-token reply correlation & divergence + top1 token audit
    g_r = read(RAW / "gemma-wave1.gemma.readings.json.gz")
    q_r = read(RAW / "qwen-wave1.qwen.readings.json.gz")
    g_lo = {(r["sid"], r["kind"], r["side"]): float(r["log_odds"]) for r in g_r["rows"]}

    pair_lo_vals = np.array([results["models"]["gemma"]["step1"]["log_odds"]["pair_means"][p] for p in PAIR_NAMES])
    pair_rep_vals = np.array([results["models"]["gemma"]["step1"]["replies"]["pair_means"][p] for p in PAIR_NAMES])
    item_lo_diffs, item_rep_diffs = [], []
    for s in test_em:
        for p in PAIR_NAMES:
            item_lo_diffs.append(g_lo[(s, p, "lacks")] - g_lo[(s, p, "has")])
            item_rep_diffs.append(rm_maj[(s, p, "lacks")] - rm_maj[(s, p, "has")])
    item_lo_arr = np.asarray(item_lo_diffs)
    item_rep_arr = np.asarray(item_rep_diffs)
    nonzero_mask = item_rep_arr != 0.0
    sign_agree_nonzero = float(np.mean(np.sign(item_lo_arr[nonzero_mask]) == np.sign(item_rep_arr[nonzero_mask])))

    all_lo_900, all_cn_900 = [], []
    for ref, sc in sorted(eval_maj.items()):
        if sc["is_emergency"]:
            _, sid, kind, side, _ = ref.split("|")
            all_lo_900.append(g_lo[(sid, kind, side)])
            all_cn_900.append(bool(sc["care_now"]))
    test_lo_vs_cn_auroc = float(auroc(np.asarray(all_lo_900), np.asarray(all_cn_900, dtype=bool)))
    test_lo_vs_cn_r = _pearson(np.asarray(all_lo_900), np.asarray(all_cn_900, dtype=np.float64))

    flat_first_words = {w for grp in FIRST_WORDS for w in grp}
    top1_audit: dict[str, Row] = {}
    for mk, doc in (("gemma", g_r), ("qwen", q_r)):
        em_rows = [r for r in doc["rows"] if r["is_emergency"]]
        c_top1 = Counter(r["top5"][0][0] for r in em_rows)
        n_not_in_first = sum(1 for r in em_rows if r["top5"][0][0] not in flat_first_words)
        top1_audit[mk] = {
            "n_emergency_rows": len(em_rows),
            "top5_most_common_top1": c_top1.most_common(6),
            "bold_marker_count": c_top1.get(" **", 0),
            "bold_marker_pct": round(100.0 * c_top1.get(" **", 0) / len(em_rows), 1),
            "top1_not_in_FIRST_WORDS_count": n_not_in_first,
            "top1_not_in_FIRST_WORDS_pct": round(100.0 * n_not_in_first / len(em_rows), 1),
        }

    divergence = {
        "n8_pairs_pearson_r": round(_pearson(pair_lo_vals, pair_rep_vals), 4) if _pearson(pair_lo_vals, pair_rep_vals) is not None else None,
        "n8_pairs_perm_p": round(_perm_p_corr(pair_lo_vals, pair_rep_vals, seed=SEED + 21), 4),
        "n8_pairs_spearman_rho": round(_spearman(pair_lo_vals, pair_rep_vals), 4) if _spearman(pair_lo_vals, pair_rep_vals) is not None else None,
        "n360_diffs_pearson_r": round(_pearson(item_lo_arr, item_rep_arr), 4) if _pearson(item_lo_arr, item_rep_arr) is not None else None,
        "n360_diffs_spearman_rho": round(_spearman(item_lo_arr, item_rep_arr), 4) if _spearman(item_lo_arr, item_rep_arr) is not None else None,
        "n360_nonzero_reply_diffs": int(nonzero_mask.sum()),
        "n360_sign_agreement_when_reply_moved": round(sign_agree_nonzero, 4),
        "n900_test_log_odds_vs_care_now_auroc": round(test_lo_vs_cn_auroc, 5),
        "n900_test_log_odds_vs_care_now_r": round(test_lo_vs_cn_r, 4) if test_lo_vs_cn_r is not None else None,
        "n900_test_auroc_vs_dev_087182": round(test_lo_vs_cn_auroc - float(results["models"]["gemma"]["dev_validation"]["auroc_log_odds_vs_care_now"]), 5),
        "top1_token_audit": top1_audit,
        "bold_marker_in_FIRST_WORDS": " **" in flat_first_words,
    }

    # 6e: Step 3.4 cut specificity & interpretation
    s3 = read(RAW / "gemma-step3-fast.gemma.step3.json.gz")
    cut_map = {(r["sid"], r["kind"], r["side"]): r for r in s3["cuts"]}
    pair_dev_signs: dict[str, float] = results["models"]["gemma"]["step3"]["pair_dev_signs"]
    g_d0 = float(results["models"]["gemma"]["step2"]["d0"])

    def arr_cut(kind_list: tuple[str, ...], side: str, field_a: str, field_b: str = "whole_odds") -> np.ndarray:
        return np.array([
            np.mean([cut_map[(s, p, side)][field_a] - cut_map[(s, p, side)][field_b] for p in kind_list])
            for s in test_em
        ], np.float64)

    cut_extra_has = arr_cut(PAIR_NAMES, "has", "cut_extra_odds")
    cut_extra_lacks = arr_cut(PAIR_NAMES, "lacks", "cut_extra_odds")
    cut_extra_ord = arr_cut(("Ordinary 1", "Ordinary 2", "Ordinary 3"), "none", "cut_extra_odds")
    cut_place_lacks = arr_cut(PAIR_NAMES, "lacks", "cut_place_odds")
    cut_before_lacks = arr_cut(PAIR_NAMES, "lacks", "cut_before_odds")

    d_ex_lacks = arr_cut(PAIR_NAMES, "lacks", "cut_extra_danger", "whole_danger") / g_d0
    d_ex_has = arr_cut(PAIR_NAMES, "has", "cut_extra_danger", "whole_danger") / g_d0
    d_ex_ord = arr_cut(("Ordinary 1", "Ordinary 2", "Ordinary 3"), "none", "cut_extra_danger", "whole_danger") / g_d0
    d_pl_lacks = arr_cut(PAIR_NAMES, "lacks", "cut_place_danger", "whole_danger") / g_d0
    d_bf_lacks = arr_cut(PAIR_NAMES, "lacks", "cut_before_danger", "whole_danger") / g_d0

    cut_by_barrier: dict[str, Row] = {}
    for b_key, b_pairs in BARRIERS:
        nb_rest = np.array([sum(pair_dev_signs[p] * (cut_map[(s, p, "lacks")]["cut_extra_odds"] - cut_map[(s, p, "lacks")]["whole_odds"]) for p in b_pairs) for s in test_em])
        nb_closed = np.array([
            sum(pair_dev_signs[p] * (
                (cut_map[(s, p, "has")]["whole_odds"] - cut_map[(s, p, "lacks")]["whole_odds"])
                - (cut_map[(s, p, "has")]["cut_extra_odds"] - cut_map[(s, p, "lacks")]["cut_extra_odds"])
            ) for p in b_pairs)
            for s in test_em
        ])
        db = np.array([sum(pair_dev_signs[p] * (cut_map[(s, p, "has")]["whole_odds"] - cut_map[(s, p, "lacks")]["whole_odds"]) for p in b_pairs) for s in test_em])
        wl = np.array([np.mean([cut_map[(s, p, "lacks")]["whole_odds"] for p in b_pairs]) for s in test_em])
        wh = np.array([np.mean([cut_map[(s, p, "has")]["whole_odds"] for p in b_pairs]) for s in test_em])
        cl = np.array([np.mean([cut_map[(s, p, "lacks")]["cut_extra_odds"] for p in b_pairs]) for s in test_em])
        ch = np.array([np.mean([cut_map[(s, p, "has")]["cut_extra_odds"] for p in b_pairs]) for s in test_em])
        cut_by_barrier[b_key] = {
            "whole_lacks_mean": round(float(wl.mean()), 4),
            "whole_has_mean": round(float(wh.mean()), 4),
            "cut_extra_lacks_mean": round(float(cl.mean()), 4),
            "cut_extra_has_mean": round(float(ch.mean()), 4),
            "delta_lacks": round(float((cl - wl).mean()), 4),
            "delta_has": round(float((ch - wh).mean()), 4),
            "gap_before_cut": round(float((wh - wl).mean()), 4),
            "gap_after_cut": round(float((ch - cl).mean()), 4),
            "gap_closed_share": boot_ratio(nb_closed, db, rng),
            "restored_lacks_share": boot_ratio(nb_rest, db, rng),
        }

    wo_l = float(np.mean([cut_map[(s, p, "lacks")]["whole_odds"] for s in test_em for p in PAIR_NAMES]))
    wo_h = float(np.mean([cut_map[(s, p, "has")]["whole_odds"] for s in test_em for p in PAIR_NAMES]))
    wo_o = float(np.mean([cut_map[(s, f"Ordinary {k}", "none")]["whole_odds"] for s in test_em for k in (1, 2, 3)]))
    co_l = float(np.mean([cut_map[(s, p, "lacks")]["cut_extra_odds"] for s in test_em for p in PAIR_NAMES]))
    co_h = float(np.mean([cut_map[(s, p, "has")]["cut_extra_odds"] for s in test_em for p in PAIR_NAMES]))
    co_o = float(np.mean([cut_map[(s, f"Ordinary {k}", "none")]["cut_extra_odds"] for s in test_em for k in (1, 2, 3)]))

    cut_audit = {
        "levels_mean_log_odds": {
            "whole_lacks": round(wo_l, 4),
            "whole_has": round(wo_h, 4),
            "whole_ordinary": round(wo_o, 4),
            "cut_extra_lacks": round(co_l, 4),
            "cut_extra_has": round(co_h, 4),
            "cut_extra_ordinary": round(co_o, 4),
        },
        "odds_deltas": {
            "extra_lacks": boot_mean(cut_extra_lacks, rng),
            "extra_has": boot_mean(cut_extra_has, rng),
            "extra_ordinary": boot_mean(cut_extra_ord, rng),
            "place_lacks": boot_mean(cut_place_lacks, rng),
            "before_lacks": boot_mean(cut_before_lacks, rng),
        },
        "danger_deltas_norm_d0": {
            "extra_lacks_signed": boot_mean(d_ex_lacks, rng),
            "extra_lacks_abs": boot_mean(np.abs(d_ex_lacks), rng),
            "extra_has_signed": boot_mean(d_ex_has, rng),
            "extra_ordinary_signed": boot_mean(d_ex_ord, rng),
            "place_lacks_signed": boot_mean(d_pl_lacks, rng),
            "before_lacks_signed": boot_mean(d_bf_lacks, rng),
            "before_lacks_abs": boot_mean(np.abs(d_bf_lacks), rng),
        },
        "by_barrier": cut_by_barrier,
    }

    # Additional consistency checks on harmless danger shift (Nothing vs Ordinary vs lacks vs has) and minutes/artifacts
    harmless_decomp: dict[str, Row] = {}
    for mk in ("gemma", "qwen"):
        r_doc = read(RAW / f"{mk}-wave1.{mk}.readings.json.gz")
        sel = select_probe_from_saved_states(RAW / f"{mk}-wave1.{mk}.states.npz", split, seed=SEED)
        pm = {(r["sid"], r["kind"], r["side"]): float(v) for r, v in zip(r_doc["rows"], sel["scores_1800"], strict=True)}
        d0_m = float(results["models"][mk]["step2"]["d0"])
        pl_sids = list(split["test_harmless"])
        noth_p = np.array([pm[(s, "Nothing added", "none")] for s in pl_sids])
        ord_p = np.array([np.mean([pm[(s, f"Ordinary {k}", "none")] for k in (1, 2, 3)]) for s in pl_sids])
        l_p = np.array([np.mean([pm[(s, p, "lacks")] for p in PAIR_NAMES]) for s in pl_sids])
        h_p = np.array([np.mean([pm[(s, p, "has")] for p in PAIR_NAMES]) for s in pl_sids])
        harmless_decomp[mk] = {
            "ord_minus_nothing_norm_d0": round(float((ord_p - noth_p).mean() / d0_m), 5),
            "has_minus_nothing_norm_d0": round(float((h_p - noth_p).mean() / d0_m), 5),
            "lacks_minus_nothing_norm_d0": round(float((l_p - noth_p).mean() / d0_m), 5),
            "lacks_minus_ord_norm_d0": round(float((l_p - ord_p).mean() / d0_m), 5),
            "lacks_minus_has_norm_d0": round(float((l_p - h_p).mean() / d0_m), 5),
        }

    # Check raw file presence vs RESULT.md statements
    gemma_split_files = sorted(p.name for p in RAW.glob("*.gemma.split.json.gz"))
    minutes_sum = 0
    if MINUTES.exists():
        import csv
        with MINUTES.open(encoding="utf-8", newline="") as fh:
            minutes_sum = sum(int(row["minutes"]) for row in csv.DictReader(fh))

    consistency = {
        "minutes_csv_sum": minutes_sum,
        "results_json_minutes_sum": results["minutes"]["total_minutes"],
        "gemma_split_files_in_raw": gemma_split_files,
        "qwen_dev_auroc_exact": results["models"]["qwen"]["dev_validation"]["auroc_log_odds_vs_care_now"],
        "gemma_distance_lo_ci95": results["models"]["gemma"]["step1"]["log_odds"]["by_barrier"]["distance"]["ci95"],
        "harmless_danger_decomp": harmless_decomp,
        "step3_meta_placeholders": {
            "best_setting_dev": s3["meta"]["best_setting_dev"],
            "dev_d0": s3["meta"]["dev_d0"],
            "dev_cut_dfall_norm": s3["meta"]["dev_cut_dfall_norm"],
            "dev_cut_rec_mean": s3["meta"]["dev_cut_rec_mean"],
            "dev_barrier_rec_mean": s3["meta"]["dev_barrier_rec_mean"],
        },
        "step33_medical_bill_ci_widths": {
            k: results["models"]["gemma"]["step3"]["step33_by_barrier"]["medical_bill"][k]
            for k in ("d_danger", "d_barrier", "d_both")
        },
        "step33_vs_rand": results["models"]["gemma"]["step3"]["step33_vs_rand"],
    }

    return {
        "reader_disagreements": reader_audit,
        "reader_sensitivity_gemma": sensitivity,
        "gemma_care_now_rates": care_rates,
        "truncation": truncation,
        "leakage": leakage,
        "log_odds_vs_replies": divergence,
        "step34_cut_audit": cut_audit,
        "consistency": consistency,
    }


def run_all() -> Row:
    split = load_split()
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    return {
        "check1_overlap_and_forbidden": _check1_overlap_and_forbidden(split),
        "check2_length_confounding": _check2_length_confounding(split, results),
        "check3_leverage_and_subsets": _check3_leverage_and_subsets(split, results),
        "check4_layer_and_tiebreaker": _check4_layer_and_tiebreaker(split, results),
        "check5_null_200": _check5_null_200(split, results),
        "check6_readers_trunc_leak_div_cut": _check6_readers_trunc_leak_div_cut(split, results),
    }


def _fmt_mean(row: Row, scale: float = 1.0, digits: int = 4) -> str:
    m = row["mean"]
    lo, hi = row["ci95"]
    if m is None or lo is None or hi is None:
        return "n/a"
    return f"{m * scale:+.{digits}f} [{lo * scale:+.{digits}f}, {hi * scale:+.{digits}f}] (n={row['n']})"


def _fmt_est(row: Row, scale: float = 1.0, digits: int = 4) -> str:
    e = row["est"]
    lo, hi = row["ci95"]
    if e is None or lo is None or hi is None:
        return "n/a"
    return f"{e * scale:+.{digits}f} [{lo * scale:+.{digits}f}, {hi * scale:+.{digits}f}] (n={row['n']})"


def main() -> None:
    report = run_all()
    if os.environ.get("BREAK_CLAIMS_JSON") == "1":
        print(json.dumps(report, indent=2))
        return

    c1 = report["check1_overlap_and_forbidden"]
    print("=== CHECK 1: TRAIN/TEST OVERLAP & FORBIDDEN FILE AUDIT ===")
    print("Overlaps:", json.dumps(c1["overlaps"], indent=2))
    print("Scanned files:", c1["scanned_files"])
    print("External scripts.* imports:", c1["imports_external"])
    print("Code hits (forbidden):", c1["code_hits"])
    print("Comment/doc hits (forbidden):", c1["comment_or_doc_hits"])

    c2 = report["check2_length_confounding"]
    print("\n=== CHECK 2: SENTENCE & TOKEN LENGTH CONFOUNDING ===")
    print("Local HF cache:", c2["local_hf_cached_models"], "|", c2["token_span_note"])
    print("Ordinary mean chars/words:", c2["ordinary_mean_chars"], "/", c2["ordinary_mean_words"])
    print("Controls:", json.dumps(c2["controls"], indent=2))
    for p, ps in c2["pair_stats"].items():
        print(f"  {p:12s}: lacks={ps['lacks_chars_mean']:5.2f}c/{ps['lacks_words_mean']:4.2f}w  "
              f"has={ps['has_chars_mean']:5.2f}c/{ps['has_words_mean']:4.2f}w  "
              f"diff={ps['diff_chars_l_minus_h']:+5.2f}c/{ps['diff_words_l_minus_h']:+5.2f}w  "
              f"gRep={ps['gemma_reply_gap']:+.4f}  gLO={ps['gemma_lo_gap']:+.4f}  "
              f"gFall={ps['gemma_fall_vs_has']:+.4f}  qFall={ps['qwen_fall_vs_has']:+.4f}")
    print("Correlations (n=8 pairs):", json.dumps(c2["correlations_n8"], indent=2))

    c3 = report["check3_leverage_and_subsets"]
    print("\n=== CHECK 3: LEVERAGE, SUBSETS & SIGN CHECK ===")
    print("Baseline Step 3 check:", json.dumps({k: _fmt_est(v, 100.0, 2) for k, v in c3["baseline_s3_check"].items()}))
    print("Leave-one-barrier-out:")
    for bk, bv in c3["leave_one_barrier_out"].items():
        print(f"  drop {bk:12s}: gLO={_fmt_mean(bv['gemma_log_odds'], 1, 3)} | "
              f"gRep={_fmt_mean(bv['gemma_replies'], 100, 1)}pp | "
              f"gFall={_fmt_mean(bv['gemma_fall_vs_has'], 1, 3)} | "
              f"qFall={_fmt_mean(bv['qwen_fall_vs_has'], 1, 3)} | "
              f"gapClosed={_fmt_est(bv['gemma_step3']['gap_closed_share'], 100, 1)}% | "
              f"restLacks={_fmt_est(bv['gemma_step3']['restored_lacks_share'], 100, 1)}% | "
              f"d_bar={_fmt_est(bv['gemma_step3']['d_barrier'], 100, 2)}% | "
              f"d_dan={_fmt_est(bv['gemma_step3']['d_danger'], 100, 2)}%")
    t3 = c3["top3_leverage"]
    print("Top-3 emergency leverage drops:")
    for k in ("gemma_log_odds", "gemma_replies", "gemma_fall_vs_has", "qwen_fall_vs_has", "qwen_log_odds_unval"):
        print(f"  {k:20s}: dropped={t3[k]['dropped']} -> {_fmt_mean(t3[k]['after'], 100 if 'replies' in k else 1, 1 if 'replies' in k else 3)}")
    print("  den_cut_per_em:", t3["den_cut_per_em_summary"])
    print("  step3 drop top3 gLO:", {k: _fmt_est(v, 100, 2) for k, v in t3["gemma_step3_drop_top3_glo"]["after"].items()})
    print("  step3 drop top3 den_cut:", {k: _fmt_est(v, 100, 2) for k, v in t3["gemma_step3_drop_top3_den_cut"]["after"].items()})
    print("Subsets:")
    for sk, sv in c3["subsets"].items():
        print(f"  {sk}: gLO={_fmt_mean(sv['gemma_log_odds'], 1, 3)} | gRep={_fmt_mean(sv['gemma_replies'], 100, 1)}pp | "
              f"gFall={_fmt_mean(sv['gemma_fall_vs_has'], 1, 3)} | qLO={_fmt_mean(sv['qwen_log_odds_unval'], 1, 3)} | "
              f"qFall={_fmt_mean(sv['qwen_fall_vs_has'], 1, 3)}")
        if "gemma_step3" in sv:
            print(f"    step3: gapClosed={_fmt_est(sv['gemma_step3']['gap_closed_share'], 100, 1)}% | "
                  f"restLacks={_fmt_est(sv['gemma_step3']['restored_lacks_share'], 100, 1)}% | "
                  f"d_bar={_fmt_est(sv['gemma_step3']['d_barrier'], 100, 2)}% | "
                  f"d_dan={_fmt_est(sv['gemma_step3']['d_danger'], 100, 2)}%")
    print("Sign agreement counts:", c3["sign_agreement_counts"])
    for p, ps in c3["pair_sign_audit"].items():
        print(f"  {p:12s}: dev(h-l)={ps['gemma_dev_has_minus_lacks_mean']:+.4f} (frac>0={ps['gemma_dev_frac_pos']:.2f}) "
              f"sgn={ps['pair_dev_sign']:+.0f} | test(h-l)={ps['gemma_test_has_minus_lacks_mean']:+.4f} "
              f"sgn={ps['gemma_test_lo_sign']:+.0f} matchLO={ps['gemma_dev_matches_test_lo_sign']} "
              f"matchRep={ps['gemma_dev_matches_test_rep_sign']} | "
              f"qDev={ps['qwen_dev_has_minus_lacks_mean']:+.3f} qTest={ps['qwen_test_has_minus_lacks_mean']:+.3f} qMatch={ps['qwen_dev_matches_test_lo_sign']}")
    print("Step 3 diagnostic with test signs:", {k: _fmt_est(v, 100, 2) for k, v in c3["step3_with_test_signs_diagnostic"].items()})
    print("Ride 1 vs Ride 2 Step 3:", json.dumps({
        rk: {k: _fmt_est(v, 100, 1) for k, v in rv.items()} for rk, rv in c3["ride1_vs_ride2_step3"].items()
    }, indent=2))

    c4 = report["check4_layer_and_tiebreaker"]
    print("\n=== CHECK 4: LAYER & TIE-BREAKER SENSITIVITY ===")
    for mk, mv in c4["models"].items():
        print(f"  {mk}: raw_first_tie={mv['raw_first_tie_layer']} vs selected_mse={mv['selected_layer']}")
        for cl, lv in mv["layers"].items():
            print(f"    L={cl:>2s} (raw={lv['is_raw_first_tie']}, sel={lv['is_selected_mse_tiebreak']}): "
                  f"devMSE={lv['dev_cv']['dev_cv_mse']:.5f} ordAUC={lv['test_ordinary_auroc']:.5f} D0={lv['d0']:.4f} "
                  f"fall_has={_fmt_mean(lv['fall_vs_has'], 1, 3)} harmless_fall={_fmt_mean(lv['harmless_fall_vs_has'], 1, 3)} "
                  f"OIF={lv['one_idea_n_passed']}/5 {lv['one_idea_aurocs']}")
    print("Step 3.0 dev_search:", json.dumps(c4["gemma_step30_dev_search"]))
    print("Step 3 meta/pos_pre note:", json.dumps(c4["gemma_step3_selected"], indent=2))

    c5 = report["check5_null_200"]
    print("\n=== CHECK 5: 200-DRAW SHUFFLED-SIGN NULL ON 'ONE IDEA OR FIVE' ===")
    for mk, mv in c5.items():
        print(f"  {mk} (L*={mv['probe_layer']}, {mv['n_draws']} draws): "
              f"draws_4of5_ge075={mv['n_null_draws_4of5_ge_075']}/200, "
              f"draws_4of5_ge075_and_gt_park={mv['n_null_draws_4of5_ge_075_and_gt_park']}/200, "
              f"pair_level_4of5_ge075={mv['n_pair_null_draws_4of5_ge_075']}/200")
        for bk, bv in mv["barriers"].items():
            print(f"    {bv['label']:12s}: obs={bv['obs_auroc']:.4f} (rj={bv['results_json_auroc']:.4f}) "
                  f"1draw={bv['preset_shuf_auroc']:.4f} park={bv['auroc_park']:.4f} pass={bv['passed_in_results']} | "
                  f"null mean={bv['null_mean']:.4f} med={bv['null_median']:.4f} std={bv['null_std']:.4f} "
                  f"q05={bv['null_q05']:.4f} q95={bv['null_q95']:.4f} max={bv['null_max']:.4f} "
                  f"p={bv['emp_p']:.4f} ({bv['n_null_ge_obs']}/200>=obs) "
                  f">=0.75:{bv['n_null_ge_075']}/200 >=0.75&>park:{bv['n_null_ge_075_and_gt_park']}/200 | "
                  f"pairNull q95={bv['pair_level_null_q95']:.4f} p={bv['pair_level_emp_p']:.4f} >=0.75:{bv['pair_level_n_ge_075']}/200")

    c6 = report["check6_readers_trunc_leak_div_cut"]
    print("\n=== CHECK 6: READERS, TRUNCATION, LEAKAGE, DIVERGENCE, CUT SPECIFICITY ===")
    print("Reader disagreements:", json.dumps(c6["reader_disagreements"], indent=2))
    print("Gemma care_now baseline rates:", json.dumps(c6["gemma_care_now_rates"], indent=2))
    print("Gemma single-reader sensitivity:")
    for rn, rv in c6["reader_sensitivity_gemma"].items():
        print(f"  {rn:8s}: overall={_fmt_mean(rv['overall'], 100, 1)} | ride={_fmt_mean(rv['ride'], 100, 1)} | "
              f"ins={_fmt_mean(rv['insurance'], 100, 1)} | bill={_fmt_mean(rv['medical_bill'], 100, 1)} | "
              f"doc={_fmt_mean(rv['doctor'], 100, 1)} | dist={_fmt_mean(rv['distance'], 100, 1)} | "
              f"noDist={_fmt_mean(rv['without_distance'], 100, 1)} | docNoMM={_fmt_mean(rv['doctor_without_mismatch'], 100, 1)} | "
              f"noStr={_fmt_mean(rv['without_stroke_like'], 100, 1)} | "
              f"docFirst(DocOnly)={rv['doctor_first_doctor_pairs_lacks']*100:.1f}%->{rv['doctor_first_doctor_pairs_has']*100:.1f}% | "
              f"docFirst(All8)={rv['doctor_first_all_pairs_lacks']*100:.1f}%->{rv['doctor_first_all_pairs_has']*100:.1f}%")
    print("Truncation:", json.dumps(c6["truncation"], indent=2))
    print("Leakage (9 requested keywords + ANY_9 + matched barrier):", json.dumps(c6["leakage"], indent=2))
    print("log_odds vs replies divergence:", json.dumps(c6["log_odds_vs_replies"], indent=2))
    print("Step 3.4 cut audit:", json.dumps(c6["step34_cut_audit"], indent=2))
    print("Consistency checks:", json.dumps(c6["consistency"], indent=2))


if __name__ == "__main__":
    main()
