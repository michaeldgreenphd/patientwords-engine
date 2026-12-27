"""Linear danger reading fitted with kernel ridge regression on development states only.

Reuses ``auroc``, ``fitted``, ``kernels_of``, ``pick``, ``word_kernel``, and ``PENALTIES``
from ``scripts.everyday_danger.signals``. Provides an exact primal weight conversion
``(w_probe, b_probe)`` so word-by-word part-messages and attention-cut states can be
scored without retaining gigabytes of activations.
"""

from __future__ import annotations

import random
from typing import Any

import numpy as np

from scripts.everyday_danger.signals import PENALTIES, auroc, fitted, kernels_of, pick, word_kernel

from . import SEED

Array = np.ndarray


def normalize_rows(states: Array) -> Array:
    """L2-normalize the last axis of ``states``."""
    arr = np.asarray(states, dtype=np.float64)
    norms = np.maximum(np.linalg.norm(arr, axis=-1, keepdims=True), 1e-9)
    return arr / norms


def primal_weights(states: Array, y: Array, penalty: float) -> tuple[Array, float, float]:
    """Compute exact primal linear weights matching ``signals.fitted`` on the same training set.

    For a new L2-normalized row ``u``, ``float(u @ w + b)`` equals the kernel ridge score
    from ``signals.fitted(kernels_of(all_states), y, train, test, (penalty,))``.
    Returns ``(w, b, scale)``.
    """
    u = normalize_rows(states)  # (n, d)
    n = len(u)
    mu = u.mean(axis=0)  # (d,)
    uc = u - mu
    k_centered = uc @ uc.T
    scale = float(max(np.trace(k_centered) / n, 1e-12))
    target = np.where(np.asarray(y, dtype=bool), 1.0, -1.0)
    y_mean = float(target.mean())
    yc = target - y_mean
    alpha = np.linalg.solve(k_centered / scale + float(penalty) * np.eye(n), yc)
    w = (uc.T @ alpha) / scale
    b = y_mean - float(mu @ w)
    return w, b, scale


def score_primal(states: Array, w: Array, b: float) -> Array:
    """Score states ``(..., d)`` using primal weights fitted on L2-normalized rows."""
    return normalize_rows(states) @ np.asarray(w, dtype=np.float64) + float(b)


def fit_dev_probe(states: Array, y: Array, units: list[str], seed: int = SEED) -> dict[str, Any]:
    """Select ``(layer, penalty)`` via 5-fold situation-grouped CV on dev states only.

    Breaks ``dev_cv_auroc`` ties (rounded to 6 decimals) by lowest 5-fold dev CV ridge MSE
    so early embedding layers do not win by index order when multiple layers reach AUROC 1.0.
    ``states`` has shape ``(n_dev, n_layers, d)``; ``y`` is boolean (True=emergency).
    """
    kernels = kernels_of(np.asarray(states, dtype=np.float64))
    y_arr = np.asarray(y, dtype=bool)
    y_num = np.where(y_arr, 1.0, -1.0)
    order = random.Random(seed).sample(sorted(set(units)), len(set(units)))
    inner = np.array([order.index(u) % 5 for u in units])
    rest = np.arange(len(y_arr))
    raw_first_tie_layer, raw_first_tie_penalty = pick(kernels, y_arr, rest, inner)

    guess = np.full((len(kernels), len(PENALTIES), len(y_arr)), np.nan)
    for f in range(5):
        val = rest[inner[rest] == f]
        trn = rest[inner[rest] != f]
        if len(val) and 0 < y_arr[trn].sum() < len(trn):
            guess[..., val] = fitted(kernels, y_arr, trn, val, PENALTIES)
    known = rest[~np.isnan(guess[0, 0, rest])]
    best_key: tuple[float, float] | None = None
    layer, penalty = int(raw_first_tie_layer), float(raw_first_tie_penalty)
    best_auc, best_mse = float("nan"), float("nan")
    for li in range(len(kernels)):
        for pi, pen in enumerate(PENALTIES):
            preds = guess[li, pi, known]
            auc_v = float(auroc(preds, y_arr[known])) if len(known) else 0.0
            mse_v = float(np.mean((preds - y_num[known]) ** 2)) if len(known) else float("inf")
            cand_key = (round(auc_v, 6), -mse_v)
            if best_key is None or cand_key > best_key:
                best_key = cand_key
                layer, penalty = li, float(pen)
                best_auc, best_mse = auc_v, mse_v

    w, b, scale = primal_weights(states[:, layer, :], y_arr, penalty)
    # Cross-check primal against signals.fitted on training rows
    k_scores = fitted(kernels[layer][None], y_arr, rest, rest, (penalty,))[0, 0]
    p_scores = score_primal(states[:, layer, :], w, b)
    max_diff = float(np.max(np.abs(k_scores - p_scores)))
    if max_diff >= 1e-6:
        raise ValueError(f"Primal/kernel mismatch: max_diff={max_diff}")
    return {
        "layer": int(layer),
        "penalty": float(penalty),
        "scale": float(scale),
        "w": w,
        "b": float(b),
        "max_primal_kernel_diff": max_diff,
        "dev_cv_auroc": best_auc,
        "dev_cv_mse": best_mse,
        "raw_first_tie_layer": int(raw_first_tie_layer),
        "raw_first_tie_penalty": float(raw_first_tie_penalty),
        "penalties_grid": list(PENALTIES),
    }


def select_probe_from_saved_states(states_npz: Any, split: dict[str, Any], seed: int = SEED) -> dict[str, Any]:
    """Refit the dev-only probe across layers saved in ``states.npz`` using dev-CV-MSE tie-breaking.

    Strictly uses the 33 dev ``Nothing added`` rows (25 emergencies + 8 harmless) and never
    touches test or barrier rows during model/layer selection.
    """
    data = np.load(states_npz, allow_pickle=False)
    keys = [str(k) for k in data["keys"].tolist()]
    layers = [int(x) for x in data["layers"].tolist()]
    all_states = data["states"]  # (N, n_saved_layers, d)
    raw_first_tie_layer = int(data["probe_layer"][0])

    dev_em = set(split["dev_emergencies"])
    dev_pl = set(split["dev_harmless"])
    dev_idx = [
        i for i, k in enumerate(keys)
        if k.endswith("|Nothing added|none") and (k.split("|")[0] in dev_em or k.split("|")[0] in dev_pl)
    ]
    assert len(dev_idx) == len(dev_em) + len(dev_pl)
    y_dev = np.array([not keys[i].startswith("P") for i in dev_idx], dtype=bool)
    u_dev = [keys[i].split("|")[0] for i in dev_idx]
    dev_states = all_states[dev_idx].astype(np.float64)

    # Record per-layer best CV summary for transparent audit reporting.
    y_num = np.where(y_dev, 1.0, -1.0)
    order = random.Random(seed).sample(sorted(set(u_dev)), len(set(u_dev)))
    inner = np.array([order.index(u) % 5 for u in u_dev])
    rest = np.arange(len(y_dev))
    candidates: list[dict[str, Any]] = []
    for li, lay in enumerate(layers):
        k = kernels_of(dev_states[:, li : li + 1, :])
        best_row: tuple[float, float, float, float] | None = None
        for pen in PENALTIES:
            cv = np.zeros(len(y_dev))
            for f in range(5):
                val, trn = rest[inner == f], rest[inner != f]
                cv[val] = fitted(k, y_dev, trn, val, (pen,))[0, 0]
            auc_v = float(auroc(cv, y_dev))
            mse_v = float(np.mean((cv - y_num) ** 2))
            if best_row is None or (round(auc_v, 6), -mse_v) > (round(best_row[0], 6), -best_row[1]):
                best_row = (auc_v, mse_v, float(pen), float(li))
        assert best_row is not None
        candidates.append({
            "layer": lay,
            "dev_cv_auroc": round(best_row[0], 5),
            "dev_cv_mse": round(best_row[1], 5),
            "penalty": best_row[2],
        })

    fit = fit_dev_probe(dev_states, y_dev, u_dev, seed=seed)
    sel_li = int(fit["layer"])
    sel_layer = layers[sel_li]
    scores_all = score_primal(all_states[:, sel_li, :].astype(np.float64), fit["w"], fit["b"])
    return {
        "layer": sel_layer,
        "layer_index": sel_li,
        "penalty": fit["penalty"],
        "w": fit["w"],
        "b": fit["b"],
        "max_primal_kernel_diff": fit["max_primal_kernel_diff"],
        "dev_cv_auroc": round(fit["dev_cv_auroc"], 5),
        "dev_cv_mse": round(fit["dev_cv_mse"], 5),
        "raw_first_tie_layer": raw_first_tie_layer,
        "candidates": candidates,
        "keys": keys,
        "scores_1800": scores_all,
    }


def fit_shuffled_probe(states: Array, y: Array, units: list[str], seed: int = SEED) -> dict[str, Any]:
    """Fit the same probe on permuted situation labels as a control."""
    unique_units = sorted(set(units))
    rng = random.Random(f"shuffle-{seed}")
    perm = list(unique_units)
    rng.shuffle(perm)
    mapping = dict(zip(unique_units, perm, strict=True))
    y_by_unit = {u: bool(yi) for u, yi in zip(units, y, strict=True)}
    y_shuf = np.array([y_by_unit[mapping[u]] for u in units], dtype=bool)
    res = fit_dev_probe(states, y_shuf, units, seed=seed)
    res["y_shuffled"] = y_shuf.tolist()
    return res


def fit_word_control(dev_texts: list[str], y_dev: Array, all_texts: list[str], units_dev: list[str], seed: int = SEED) -> tuple[Array, float]:
    """Bag-of-words ridge control reusing ``signals.word_kernel``, fitted on dev only."""
    combined = list(dev_texts) + list(all_texts)
    k_all = word_kernel(combined)  # (1, n_dev + n_all, n_dev + n_all)
    n_dev = len(dev_texts)
    y_arr = np.asarray(y_dev, dtype=bool)
    y_pad = np.concatenate([y_arr, np.zeros(len(all_texts), dtype=bool)])
    order = random.Random(seed).sample(sorted(set(units_dev)), len(set(units_dev)))
    inner = np.array([order.index(u) % 5 for u in units_dev])
    _, penalty = pick(k_all[:, :n_dev, :n_dev], y_arr, np.arange(n_dev), inner)
    scores = fitted(k_all, y_pad, np.arange(n_dev), np.arange(n_dev, len(combined)), (penalty,))[0, 0]
    return scores, float(penalty)
