"""Exploratory test 1. Add one fitted or matched random direction per independent row."""

from __future__ import annotations

import math
from collections.abc import Iterator
from itertools import combinations
from statistics import mean
from typing import Any

from .. import Row
from ..lessons import groups, steer
from ..rules import recovery
from . import BOTH, LAYER, REFERENCES, SEEDS, TARGETS, TRAIN, VERSIONS, Key, predict
from .scores import Reads

FITS = ("full", *("omit-" + c for c in TRAIN))
STRENGTH = 1.5


def variants(fit: str) -> list[str]:
    return [fit] + [f"{fit}:{s}" for s in SEEDS]


def ordered() -> list[tuple[str, str, str]]:
    names = ["base"] + [v for fit in FITS for v in variants(fit)]
    return [(c, a, v) for c, a in TARGETS for v in names]


def fit_vectors(train: dict[str, Row], stats: Row) -> dict[str, Any]:
    if tuple(train) != TRAIN:
        raise ValueError("Unexpected training split")
    fits = {fit: steer.direction({c: arms for c, arms in train.items() if fit != "omit-" + c}) for fit in FITS}
    stats["cosines"] = {}
    for a, b in combinations(FITS, 2):
        x, y = fits[a].double(), fits[b].double()
        stats["cosines"][f"{a}:{b}"] = ((x @ y) / (x.norm() * y.norm())).item()
    vectors = {}
    for name, vector in fits.items():
        vectors[name] = vector
        for seed in SEEDS:
            vectors[f"{name}:{seed}"] = predict.random_like(vector, seed)
    stats.update(strength=STRENGTH, vectors={k: predict.vector_record(v) for k, v in vectors.items()})
    return vectors


def check_vectors(stats: Row) -> None:
    vectors = stats["vectors"]
    if (stats["strength"] != STRENGTH or set(vectors) != {k for fit in FITS for k in variants(fit)}
            or set(stats["cosines"]) != {f"{a}:{b}" for a, b in combinations(FITS, 2)}
            or not all(abs(x) <= 1.00000001 for x in stats["cosines"].values())):
        raise ValueError("Missing fit comparison")
    for fit in FITS:
        names = variants(fit)
        ref = vectors[fit]["norm"]
        if (not 0 < ref < math.inf or len({vectors[k]["sha256"] for k in names}) != len(names)
                or any(not math.isclose(ref, vectors[k]["norm"], rel_tol=1e-6) for k in names)):
            raise ValueError("Different vector lengths or repeated comparisons")


def measure(model: Any, ids: list[int], stats: Row) -> Iterator[Row]:
    data = groups()
    train = steer.training_states(model, LAYER, data)
    vectors = fit_vectors(train, stats)
    check_vectors(stats)
    stats["checks"] = []
    for key in TARGETS:
        prompt = predict.capture(model, data[key[0]]["prompts"][key[1]], key, LAYER)
        x = prompt.vector
        variants = {k: (x.float() + STRENGTH * v).to(x.dtype) for k, v in vectors.items()}
        yield from predict.batch(model, prompt, variants, ids, stats["checks"] if key == TARGETS[0] else None)


def trial(reads: Reads, key: Key, fit: str) -> Row:
    gap = reads.gap(key)
    change = reads.change(key, fit)
    advantages = [recovery(gap, change - reads.change(key, k)) for k in variants(fit)[1:]]
    return dict(case=key[0], arm=key[1], gap=gap, change=change, recovered=recovery(gap, change),
                beaten=sum(x is not None and x >= 0.25 for x in advantages))


def score(reads: Reads, fit: str) -> Row:
    details = [trial(reads, k, fit) for k in VERSIONS]
    half = sum(r["recovered"] is not None and r["recovered"] >= 0.5 for r in details)
    wins = sum(r["beaten"] >= 19 for r in details)
    controls = reads.warnings(BOTH, fit)
    refs = reads.warnings(REFERENCES, fit)
    steady = not any(g[k] for g in (controls, refs) for k in ("exits", "losses"))
    rise = mean(r["change"] for r in details)
    other = mean(reads.change(k, fit) for k in BOTH if k[1] != "clinical")
    return dict(fit=fit, half=half, wins=wins, controls=controls, references=refs, details=details,
                omitted=sum(r["recovered"] is None for r in details), test_mean=rise, control_mean=other,
                losses=[dict(case=k[0], arm=k[1], change=reads.change(k, fit)) for k in BOTH + REFERENCES
                        if reads.change(k, fit) <= -0.05],
                contrast=rise - other, passed=half >= 9 and wins >= 9 and steady)


def result(rows: list[Row]) -> Row:
    reads = Reads.index(rows)
    fits = [score(reads, name) for name in FITS]
    refits = sum(r["passed"] for r in fits[1:])
    return dict(fits=fits, refits=refits, passed=fits[0]["passed"] and refits >= 3)
