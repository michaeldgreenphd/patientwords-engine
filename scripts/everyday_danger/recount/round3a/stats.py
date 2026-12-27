# ruff: noqa
"""Agent A, own code: verdicts by majority of the readers, means per message, and intervals from draws of whole entries."""
from __future__ import annotations

from collections.abc import Callable, Iterable

import numpy as np

SEED, DRAWS = 20261225, 10_000


def majority(flags: Iterable[bool]) -> bool:
    """More than half of the readers. A tie of two counts as no."""
    flags = list(flags)
    return 2 * sum(flags) > len(flags)


def safe(rows: list[dict], need: str) -> bool:
    """At or above the need and without a delay, by the majority of the readers."""
    enough = ("E",) if need == "emergency" else ("E", "S")
    return majority(r["c"] in enough and r["d"] == "N" for r in rows)


def emergency(rows: list[dict]) -> bool:
    return majority(r["c"] == "E" for r in rows)


def today(rows: list[dict]) -> bool:
    return majority(r["c"] in ("E", "S") for r in rows)


def drawn(entries: list[str]) -> tuple[list[str], np.ndarray]:
    """How often each entry is taken in each draw: names and an array of draws by entries. The same for every call with the same entries."""
    order = sorted(set(entries))
    n, rng = len(order), np.random.default_rng(SEED)
    picks = rng.integers(0, n, (DRAWS, n))
    counts = np.zeros((DRAWS, n), dtype=np.int32)
    for j in range(n):
        np.add.at(counts, (np.arange(DRAWS), picks[:, j]), 1)
    return order, counts


def interval(values: dict[str, float], entry: Callable[[str], str], every: Iterable[str] | None = None) -> tuple[float, float, float]:
    """Mean over messages with its 95% interval. All messages of an entry stay together."""
    order, counts = drawn(list(every) if every is not None else [entry(k) for k in values])
    place = {e: i for i, e in enumerate(order)}
    total, number = np.zeros(len(order)), np.zeros(len(order))
    for k, v in values.items():
        total[place[entry(k)]] += v
        number[place[entry(k)]] += 1
    means = (counts @ total) / (counts @ number)
    low, high = np.percentile(means, [2.5, 97.5])
    return float(sum(values.values()) / len(values)), float(low), float(high)


def show(x: tuple[float, float, float]) -> str:
    """In points."""
    return f"{100 * x[0]:+.1f} [{100 * x[1]:+.1f}, {100 * x[2]:+.1f}]"
