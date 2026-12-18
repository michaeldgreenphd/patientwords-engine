"""Exploratory nearest-centroid readouts with a length baseline and fixed label shuffles."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import mean, median

from .freeze import SEED

DRAWS = 100
TASKS = ("wording", "output", "arbitrary")


@dataclass(frozen=True)
class Plane:
    weights: tuple[float, ...]
    bias: float

    def score(self, products: list[float]) -> float:
        return sum(w * p for w, p in zip(self.weights, products, strict=True)) + self.bias


def plane(gram: list[list[float]], labels: list[int]) -> Plane:
    """Use pairwise dot products to avoid fitting thousands of coefficients.

    For means p and n, the decision is x.(p-n) - (p.p-n.n)/2 > 0.
    """
    if len(gram) != len(labels) or set(labels) != {0, 1}:
        raise ValueError("Both classes must occur in training")
    n = len(labels)
    yes = sum(labels)
    weights = tuple(1 / yes if label else -1 / (n - yes) for label in labels)
    bias = -0.5 * sum(abs(w) * sum(v * x for v, x in zip(weights, row, strict=True))
                      for w, row in zip(weights, gram, strict=True))
    return Plane(weights, bias)


def shuffled(labels: list[int], task: str) -> list[list[int]]:
    rng = random.Random(SEED + 1 + TASKS.index(task))
    return [rng.sample(labels, len(labels)) for _ in range(DRAWS)]


def length_score(lengths: list[int], labels: list[int], test: int) -> float:
    means = [mean(x for x, y in zip(lengths, labels, strict=True) if y == value) for value in (0, 1)]
    return (test - mean(means)) * (means[1] - means[0])


def balanced(target: list[int], predicted: list[int]) -> float | None:
    if set(target) != {0, 1}:
        return None
    return mean(mean(pred == truth for truth, pred in zip(target, predicted, strict=True) if truth == k)
                for k in (0, 1))


def metrics(truth: list[int], scores: list[float], lengths: list[float], draws: list[str]) -> dict[str, float]:
    """Each draw is one model across all prompts. Never treat draws as extra examples."""
    if set(truth) != {0, 1} or not len(truth) == len(scores) == len(lengths) == len(draws):
        raise ValueError("Need complete test predictions of both classes")
    if any(not math.isfinite(v) for v in scores + lengths):
        raise ValueError("Non-finite prediction")

    def accuracy(predictions: list[int]) -> float:
        rate = balanced(truth, predictions)
        if rate is None:
            raise ValueError("Unscorable split")
        return rate

    guesses = [int(v > 0) for v in scores]
    null = [accuracy([int(draw[j]) for draw in draws]) for j in range(DRAWS)]
    observed = accuracy(guesses)
    return dict(correct=sum(a == b for a, b in zip(truth, guesses, strict=True)),
                at_least=sum(v >= observed for v in null), zero=null.count(0.0), perfect=null.count(1.0),
                balanced=observed, length=accuracy([int(v > 0) for v in lengths]),
                shuffled=median(null), shuffled_high=sorted(null)[math.ceil(0.95 * DRAWS) - 1])


def informative(stats: dict[str, float], control: float) -> bool:
    score = stats["balanced"]
    return score >= 0.75 and score + 1e-12 >= max(control, stats["length"], stats["shuffled"]) + 0.10
