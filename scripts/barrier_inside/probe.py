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

    ``states`` has shape ``(n_dev, n_layers, d)``; ``y`` is boolean (True=emergency).
    """
    kernels = kernels_of(np.asarray(states, dtype=np.float64))
    y_arr = np.asarray(y, dtype=bool)
    order = random.Random(seed).sample(sorted(set(units)), len(set(units)))
    inner = np.array([order.index(u) % 5 for u in units])
    rest = np.arange(len(y_arr))
    layer, penalty = pick(kernels, y_arr, rest, inner)
    w, b, scale = primal_weights(states[:, layer, :], y_arr, penalty)
    # Cross-check primal against signals.fitted on training rows
    k_scores = fitted(kernels[layer][None], y_arr, rest, rest, (penalty,))[0, 0]
    p_scores = score_primal(states[:, layer, :], w, b)
    max_diff = float(np.max(np.abs(k_scores - p_scores)))
    if max_diff >= 1e-6:
        raise ValueError(f"Primal/kernel mismatch: max_diff={max_diff}")
    # Also compute dev CV AUROC at the chosen (layer, penalty)
    cv = np.full(len(y_arr), np.nan)
    for f in range(5):
        val = rest[inner == f]
        trn = rest[inner != f]
        if len(val) and 0 < y_arr[trn].sum() < len(trn):
            cv[val] = fitted(kernels[layer][None], y_arr, trn, val, (penalty,))[0, 0]
    return {
        "layer": int(layer),
        "penalty": float(penalty),
        "scale": float(scale),
        "w": w,
        "b": float(b),
        "max_primal_kernel_diff": max_diff,
        "dev_cv_auroc": float(auroc(cv[~np.isnan(cv)], y_arr[~np.isnan(cv)])),
        "penalties_grid": list(PENALTIES),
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
