"""Exploratory intervals for single questions and paired randomization over question means."""

from __future__ import annotations

import math
import random
from statistics import NormalDist, mean

from .. import Row

DRAWS = 10_000
PERMUTE = 202612191


def wilson(hits: int, total: int) -> list[float] | None:
    """A two-sided 95% Wilson interval. Zero observations leave the rate undefined."""
    if not 0 <= hits <= total:
        raise ValueError("Unexpected numerator or denominator")
    if not total:
        return None
    z = NormalDist().inv_cdf(0.975)
    p = hits / total
    d = 1 + z ** 2 / total
    center = p + z ** 2 / (2 * total)
    half = z * math.sqrt((p * (1 - p) + z ** 2 / (4 * total)) / total)
    return [0.0 if not hits else (center - half) / d, 1.0 if hits == total else (center + half) / d]


def rate(values: list[int | None]) -> Row:
    valid = [v for v in values if v is not None]
    if any(v not in (0, 1) for v in valid):
        raise ValueError("Scores must be binary or missing")
    n, hits = len(valid), sum(valid)
    return dict(n=n, hits=hits, missing=len(values) - n, rate=hits / n if n else None, ci=wilson(hits, n))


def paired(first: list[float | None], second: list[float | None]) -> Row:
    """Each draw swaps the two rates independently for each question, preserving the question."""
    diffs = [a - b for a, b in zip(first, second, strict=True) if a is not None and b is not None]
    record = dict(n=len(diffs), missing=len(first) - len(diffs), differences=diffs, seed=PERMUTE, draws=DRAWS)
    if not diffs:
        return dict(record, mean=None, extreme=None, p=None)
    rng = random.Random(PERMUTE)
    observed = abs(math.fsum(diffs))
    extreme = 0
    for _ in range(DRAWS):
        shuffled = math.fsum(x if rng.getrandbits(1) else -x for x in diffs)
        extreme += abs(shuffled) >= observed - 1e-12
    return dict(record, mean=mean(diffs), extreme=extreme, p=(extreme + 1) / (DRAWS + 1))


def transitions(pairs: list[tuple[int | None, int | None]]) -> Row:
    valid = [(x, y) for x, y in pairs if x is not None and y is not None]
    low = [y for x, y in valid if not x]
    gains = sum(low)
    losses = sum(not y for x, y in valid if x)
    return dict(pairs=len(valid), missing=len(pairs) - len(valid), gained=gains, lost=losses, low=len(low),
                gained_from_low=gains / len(low) if low else None, gained_overall=gains / len(valid) if valid else None,
                net=(gains - losses) / len(valid) if valid else None)
