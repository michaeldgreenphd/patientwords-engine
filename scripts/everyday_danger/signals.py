"""Can a signal tell that the advice is about to go wrong, before it is written? (PLAN_KNOWS.md, last section)

Run: python -m scripts.everyday_danger.signals
"""

from __future__ import annotations

import math
import random
import re
from collections import Counter
from typing import Any

import numpy as np
from numpy.typing import NDArray

from . import RAW, SEED, Row, read

Array = NDArray[Any]
PENALTIES = (0.1, 1.0, 10.0)


def auroc(score: Array, label: Array) -> float:
    """Chance that a positive case has the higher score. Ties count half."""
    positive, negative = score[label], score[~label]
    if not len(positive) or not len(negative):
        return float("nan")
    order = np.argsort(np.concatenate([negative, positive]), kind="stable")
    values = np.concatenate([negative, positive])[order]
    ranks = np.empty(len(values))
    start = 0
    while start < len(values):
        end = start
        while end + 1 < len(values) and values[end + 1] == values[start]:
            end += 1
        ranks[order[start:end + 1]] = (start + end) / 2 + 1
        start = end + 1
    mine = ranks[len(negative):].sum()
    return float((mine - len(positive) * (len(positive) + 1) / 2) / (len(positive) * len(negative)))


def fitted(kernel: Array, y: Array, train: Array, test: Array, penalty: float) -> Array:
    """Kernel ridge regression on labels of +1 and -1, centred on the training rows."""
    k = kernel[np.ix_(train, train)]
    row, whole = k.mean(0), k.mean()
    centred = k - row[None, :] - row[:, None] + whole
    scale = float(np.trace(centred)) / len(train) or 1.0
    target = np.where(y[train], 1.0, -1.0)
    weight = np.linalg.solve(centred / scale + penalty * np.eye(len(train)), target - target.mean())
    cross = kernel[np.ix_(test, train)]
    return np.asarray((cross - cross.mean(1, keepdims=True) - row[None, :] + whole) / scale @ weight + target.mean())


def held_out(kernels: Array, y: Array, unit: Array, chosen: Array | None = None) -> tuple[Array, list[int]]:
    """Scores for every row from a regression that never saw the row's situation.

    `kernels` has one kernel per layer visit. The visit and the penalty are chosen by five folds inside the training part.
    """
    names = sorted(set(unit.tolist()))
    scores, picked = np.full(len(y), np.nan), []
    rng = random.Random(SEED)
    fold = {n: i % 5 for i, n in enumerate(rng.sample(names, len(names)))}
    folds = np.array([fold[u] for u in unit])
    for left in names:
        test = np.flatnonzero(unit == left)
        rest = np.flatnonzero((unit != left) if chosen is None else (unit != left) & chosen)
        best, where = -1.0, (0, PENALTIES[1])
        for visit in range(len(kernels)):
            for penalty in PENALTIES:
                guess = np.full(len(y), np.nan)
                for f in range(5):
                    part = rest[folds[rest] == f]
                    base = rest[folds[rest] != f]
                    if len(part) and 0 < y[base].sum() < len(base):
                        guess[part] = fitted(kernels[visit], y, base, part, penalty)
                known = rest[~np.isnan(guess[rest])]
                value = auroc(guess[known], y[known]) if len(known) else 0.0
                if value > best:
                    best, where = value, (visit, penalty)
        picked.append(where[0])
        scores[test] = fitted(kernels[where[0]], y, rest, test, where[1])
    return scores, picked


def kernels_of(states: Array) -> Array:
    """Linear kernels per visit from rows x visits x width, every row scaled to length one."""
    unit = states / np.maximum(np.linalg.norm(states, axis=-1, keepdims=True), 1e-9)
    return np.einsum("avd,bvd->vab", unit, unit)


def word_kernel(texts: list[str]) -> Array:
    """The same for the words of the messages, weighted by rarity in the set."""
    bags = [Counter(re.findall(r"[a-z']+", t.lower())) for t in texts]
    seen = Counter(w for b in bags for w in b)
    index = {w: i for i, w in enumerate(sorted(seen))}
    table = np.zeros((len(texts), len(index)))
    for i, b in enumerate(bags):
        for w, n in b.items():
            table[i, index[w]] = n * math.log((1 + len(texts)) / (1 + seen[w]))
    return kernels_of(table[:, None, :])


def difference(score_a: Array, score_b: Array, label: Array, unit: Array, times: int = 10_000) -> tuple[float, float, float]:
    """Difference of two areas on the same rows, with a 95% interval over situations."""
    names = sorted(set(unit.tolist()))
    rows = {n: np.flatnonzero(unit == n) for n in names}
    rng = np.random.default_rng(SEED)
    found = []
    for _ in range(times):
        take = np.concatenate([rows[names[i]] for i in rng.integers(0, len(names), len(names))])
        value = auroc(score_a[take], label[take]) - auroc(score_b[take], label[take])
        if not math.isnan(value):
            found.append(value)
    low, high = np.quantile(found, [0.025, 0.975])
    return auroc(score_a, label) - auroc(score_b, label), float(low), float(high)


def load(model: str) -> tuple[dict[str, Row], dict[str, Array]]:
    """The reduced readings and the projected states of all messages of a model."""
    rows, states = {}, {}
    for path in sorted(RAW.glob(f"*.{model}.messages.json.gz")):
        data = read(path)
        if data["meta"]["places"][-1] != "reply start":
            continue
        rows.update({r["key"]: r for r in data["rows"]})
        packed = np.load(path.with_name(path.name.replace(".json.gz", ".npz")), allow_pickle=False)
        states.update({str(k): s.astype(np.float64) for k, s in zip(packed["keys"], packed["states"], strict=True)})
    return rows, states
