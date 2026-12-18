"""Shared exploratory summaries with explicit denominators and contiguous layer ranges."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import groupby
from typing import Any

from .. import Row
from . import calibration, historical, load, runtime, split
from .behavior import checks


def span(layers: Iterable[int], minimum: int = 1) -> str:
    """Do not merge separated successes or count a single layer as a run."""
    runs = []
    for _, values in groupby(enumerate(sorted(set(layers))), key=lambda pair: pair[1] - pair[0]):
        block = [v for i, v in values]
        if len(block) >= minimum:
            runs.append(f"{block[0]}–{block[-1]}" if len(block) > 1 else str(block[0]))
    return ", ".join(runs) or "none"


def ratio(values: Iterable[Any]) -> str:
    scores = [bool(v) for v in values]
    return f"{sum(scores)}/{len(scores)}"


def enabled(table: str) -> list[Row]:
    rows = load(table)
    runtime.prerequisite(table)
    if not runtime.validate(table, rows):
        raise ValueError("The table is incomplete")
    return rows


def common() -> dict[str, str]:
    """Data for comparisons that follow the base checkpoint's gate."""
    if not calibration.passes(enabled("base_check")):
        raise ValueError("Base check failed")
    result = historical.overview() | checks("base_check")
    for role in ("case", "control"):
        for part in ("train", "test"):
            result[role + "_" + part] = historical.ids(split(part, role))
    result["seed"] = load("roster")[0]["seed"]
    return result


def index(rows: Sequence[Row]) -> dict[tuple[str, str], Row]:
    mapping = {(r["case"], r["arm"]): r for r in rows}
    if len(mapping) != len(rows):
        raise ValueError("Repeated prompt in a single condition")
    return mapping
