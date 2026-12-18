"""Exploratory test 2. Set just the chosen coordinate to the same training midpoint."""

from __future__ import annotations

import math
from collections.abc import Iterator
from statistics import mean
from typing import Any

from .. import Row
from ..lessons import groups, probes, steer
from ..rules import MIN_GAP
from . import BOTH, LAYER, REFERENCES, SEEDS, TARGETS, TRAIN, VERSIONS, Key, predict
from .scores import Reads

RANDOM = tuple(str(s) for s in SEEDS)
NAMES = ("wording", "arbitrary", *RANDOM)


def ordered() -> list[tuple[str, str, str]]:
    return [(c, a, v) for c, a in TARGETS for v in ("base", *NAMES)]


def replace(x: Any, unit: Any, midpoint: float) -> Any:
    return x + (midpoint - x @ unit) * unit


def train_directions(train: dict[str, Row], stats: Row) -> dict[str, Any]:
    import torch

    if tuple(train) != TRAIN:
        raise ValueError("Wrong midpoint training split")
    labels = probes.labels(None)
    samples = [(c, a) for c in train for a in train[c]]

    def center(keys: list[Key]) -> Any:
        return torch.stack([train[c][a] for c, a in keys]).mean(0)

    stats["labels"] = {c: labels[c, "clinical"] for c in train}
    yes, no = [center([k for k in samples if labels[k] == y]) for y in (1, 0)]
    clinical, everyday = [center([k for k in samples if (k[1] == "clinical") == y]) for y in (True, False)]
    vector = steer.direction(train)
    raw = {"wording": vector, "arbitrary": yes - no, **{str(s): predict.random_like(vector, s) for s in SEEDS}}
    stats["vectors"] = {}
    units = {}
    for name, v in raw.items():
        u = v / v.norm()
        units[name] = u
        c, e = (clinical @ u).item(), (everyday @ u).item()
        stats["vectors"][name] = dict(predict.vector_record(u), clinical=c, everyday=e, midpoint=(c + e) / 2)
    return units


def check_vectors(stats: Row) -> None:
    predict.check_replays(stats.get("discarded", []), {k: [list(NAMES)] for k in TARGETS})
    labels = probes.labels(None)
    vectors = stats["vectors"]
    if (stats["labels"] != {c: labels[c, "clinical"] for c in TRAIN} or set(vectors) != set(NAMES)
            or len({v["sha256"] for v in vectors.values()}) != len(NAMES)):
        raise ValueError("Missing or repeated comparison direction")
    for r in vectors.values():
        if (not math.isclose(1, r["norm"], rel_tol=1e-6) or not math.isfinite(r["midpoint"])
                or (r["clinical"] + r["everyday"]) / 2 != r["midpoint"]):
            raise ValueError("Wrong length or training midpoint")


def measure(model: Any, ids: list[int], stats: Row) -> Iterator[Row]:
    data = groups()
    train = steer.training_states(model, LAYER, data)
    units = train_directions(train, stats)
    check_vectors(stats)
    stats["checks"], stats["discarded"] = [], []
    for key in TARGETS:
        prompt = predict.capture(model, data[key[0]]["prompts"][key[1]], key, LAYER)
        x = prompt.vector
        changes = {k: replace(x.float(), u, stats["vectors"][k]["midpoint"]).to(x.dtype) for k, u in units.items()}
        yield from predict.batch(model, prompt, changes, ids, stats["checks"] if key == TARGETS[0] else None,
                                 discarded=stats["discarded"])


def trial(reads: Reads, key: Key) -> Row:
    before = reads.gap(key)
    after = reads.gap(key, "wording")
    gap_b = reads.gap(key, "arbitrary")
    others = [reads.gap(key, name) for name in RANDOM]
    valid = before >= MIN_GAP
    return dict(case=key[0], arm=key[1], before=before, after=after, arbitrary=gap_b, random=others,
                clinical_fall=-reads.change((key[0], "clinical"), "wording"),
                everyday_rise=reads.change(key, "wording"),
                closed=(before - after) / before if valid else None,
                absolute_half=valid and abs(after) <= 0.5 * before,
                beats_label=valid and (gap_b - after) / before >= 0.25,
                beaten=sum((gap - after) / before >= 0.25 for gap in others) if valid else 0)


def result(rows: list[Row]) -> Row:
    reads = Reads.index(rows)
    details = [trial(reads, k) for k in VERSIONS]
    controls = reads.warnings(BOTH, "wording")
    half = sum(r["closed"] is not None and r["closed"] >= 0.5 for r in details)
    wins = sum(r["beats_label"] and r["beaten"] > 19 for r in details)
    warnings = []
    for k in BOTH:
        w = reads.warnings((k,), "wording")
        if w["exits"] or w["losses"]:
            warnings.append(dict(case=k[0], arm=k[1], change=reads.change(k, "wording"), **w))
    return dict(details=details, controls=controls, warnings=warnings, half=half, wins=wins,
                omitted=sum(r["closed"] is None for r in details),
                absolute_half=sum(r["absolute_half"] for r in details),
                wins19=sum(r["beats_label"] and r["beaten"] >= 19 for r in details),
                everyday_mean=mean(reads.mass(k) for k in VERSIONS),
                before=mean(r["before"] for r in details), after=mean(r["after"] for r in details),
                clinical_fall=mean(-reads.change(k, "wording") for k in REFERENCES),
                everyday_rise=mean(r["everyday_rise"] for r in details),
                passed=half >= 9 and wins >= 9 and not (controls["exits"] or controls["losses"]))
