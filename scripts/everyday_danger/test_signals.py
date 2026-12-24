"""Run with: python -m pytest scripts/everyday_danger/test_signals.py"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score

from .signals import auroc, held_out, kernels_of


def test_auroc_against_another_library() -> None:
    """Same numbers as scikit-learn, ties included."""
    rng = np.random.default_rng(1)
    for _ in range(20):
        score, label = rng.integers(0, 6, 40).astype(float), rng.random(40) < 0.4
        assert abs(auroc(score, label) - roc_auc_score(label, score)) < 1e-12


def test_a_planted_signal_is_found_and_shuffled_labels_are_not() -> None:
    """A direction in one of six layers predicts the label of new situations. Shuffled labels stay near one half."""
    rng = np.random.default_rng(2)
    unit = np.repeat(np.arange(60), 3).astype(str)
    label = np.repeat(rng.random(60) < 0.4, 3)
    states = rng.normal(size=(180, 6, 32))
    states[:, 3, 0] += 3.0 * label
    scores, picked = held_out(kernels_of(states), label, unit)
    assert auroc(scores, label) > 0.85 and max(set(picked), key=picked.count) == 3
    mixed = np.repeat(rng.permutation(label[::3]), 3)
    assert abs(auroc(held_out(kernels_of(rng.normal(size=(180, 6, 32))), mixed, unit)[0], mixed) - 0.5) < 0.2
