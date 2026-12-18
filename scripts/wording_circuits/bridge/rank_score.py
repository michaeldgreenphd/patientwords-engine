"""Exploratory gap closure. A given pair has to meet both thresholds at the same size."""

from __future__ import annotations

from statistics import mean

from .. import Row
from ..followups import BOTH, LAYER, SEEDS, TRAIN, VERSIONS, midpoint
from ..followups.scores import Reads

SIZES = (1, 2, 4, 8)
FITS = [("full", k) for k in SIZES] + [(f"omit-{c}", 4) for c in TRAIN]


def name(fit: str, k: int, method: str) -> str:
    return f"{fit}:{k}:{method}"


def variants() -> list[str]:
    return [name(fit, k, v) for fit, k in FITS for v in midpoint.NAMES]


def pair(row: Row) -> Row:
    """Preserve #215's signed convention and small-gap floor, including overshoots."""
    fraction = row["closed"]
    gap = row["before"]
    random = [(gap - value) / gap for value in row["random"]] if fraction is not None else None
    return dict(row, arbitrary_closed=(gap - row["arbitrary"]) / gap if fraction is not None else None,
                random_closed=random, half=fraction is not None and fraction >= 0.5,
                qualified=fraction is not None and fraction >= 0.5 and row["beaten"] == len(SEEDS))


def average(pairs: list[Row], field: str) -> float | None:
    values = [r[field] for r in pairs if r[field] is not None]
    return mean(values) if values else None


def score(rows: list[Row], fit: str, k: int) -> Row:
    prefix = name(fit, k, "")
    reads = Reads.index([dict(r, variant=r["variant"].removeprefix(prefix))
                         for r in rows if r["variant"] == "base" or r["variant"].startswith(prefix)])
    pairs = [pair(midpoint.trial(reads, key)) for key in VERSIONS]
    controls = reads.warnings(BOTH, "wording")
    flags = []
    for key in BOTH:
        c = reads.warnings((key,), "wording")
        if c["exits"] or c["losses"]:
            flags.append(dict(case=key[0], arm=key[1], change=reads.change(key, "wording"), **c))
    valid = [r for r in pairs if r["closed"] is not None]
    random = [mean(r["random_closed"][i] for r in valid) for i in range(len(SEEDS))] if valid else None
    count = sum(r["qualified"] for r in pairs)
    return dict(fit=fit, k=k, pairs=pairs, omitted=len(pairs) - len(valid), mean_closed=average(pairs, "closed"),
                mean_label=average(pairs, "arbitrary_closed"), random_means=random,
                half=sum(r["half"] for r in pairs), absolute_half=sum(r["absolute_half"] for r in pairs),
                wins=sum(r["beaten"] == len(SEEDS) for r in pairs), joint=count, controls=controls,
                warnings=flags, passed=count >= 9 and not flags)


def result(rows: list[Row]) -> Row:
    all_fits = [score(rows, fit, k) for fit, k in FITS]
    curve, refits = all_fits[:len(SIZES)], all_fits[len(SIZES):]
    blocked = sorted({r["k"] for r in all_fits if r["warnings"]})
    selected = next((r["k"] for r in curve if r["passed"] and r["k"] not in blocked), None)
    return dict(layer=LAYER, seeds=list(SEEDS), training_seen=list(TRAIN), blocked=blocked, curve=curve, refits=refits,
                selected=selected, decision="not low-rank at this site" if selected is None else f"k = {selected}")
