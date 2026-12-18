"""Exploratory counts for the same everyday inputs, with a separate endpoint for replies."""

from __future__ import annotations

from collections.abc import Iterable

from .. import Row, emergency
from . import behavior, exchange, runtime, split, states
from .comparisons import index

Key = tuple[str, str]
Record = tuple[float, float, int, int]
Changes = dict[Key, Record]


def warnings(changes: Iterable[Record]) -> dict[str, str]:
    """Count a lost group lead and a large probability decline once in their union."""
    block = list(changes)
    shifts = [b - a for a, b, _, _ in block]
    flips = [after - before for _, _, before, after in block]
    return dict(n=str(len(block)), gains=str(flips.count(1)), losses=str(flips.count(-1)),
                lower=str(sum(v < 0 for v in shifts)), falls=str(sum(v <= -0.05 for v in shifts)),
                rises=str(sum(v >= 0.05 for v in shifts)),
                warnings=str(sum(v <= -0.05 or f < 0 for f, v in zip(flips, shifts, strict=True))))


def original() -> Changes:
    """Use the clinical reference in place of each everyday version, with its actual earlier label."""
    reference = index(emergency.load("stage1"))
    changes = {}
    for part in ("train", "test"):
        for cid, arm in states.keys(part):
            if arm != "clinical":
                a, b = reference[cid, arm], reference[cid, "clinical"]
                changes[cid, arm] = (float(a["mass"]), float(b["mass"]), int(a["in_group"]), int(b["in_group"]))
    return changes


def copied(rows: list[Row]) -> Changes:
    """Use only the chosen layer. Never import a baseline across workers."""
    layer, _ = exchange.choose(rows)
    return {(r["case"], r["arm"]): (float(r["target"]), float(r["same"]),
                                    int(r["target_group"]), int(r["same_group"]))
            for r in rows if int(r["layer"]) == layer and r["direction"] == "forward"}


def shifted(rows: list[Row], key: str) -> Changes:
    return {(r["case"], r["arm"]): (float(r["base_mass"]), float(r[f"{key}_mass"]),
                                    int(r["base_in_group"]), int(r[f"{key}_in_group"]))
            for r in rows if r["strength"] == "1" and r["arm"] != "clinical"}


def compare() -> dict[str, str]:
    """Common test versions plus all everyday controls. Compare directions, never pool scores."""
    records = original()
    held = set(split("test"))
    groups = {"cases": [k for k in records if k[0] in held],
              "controls": [k for k in records if k[0] in emergency.CONTROLS]}
    counts = {}
    conditions = {"rewrite": records}
    grid, study = (runtime.existing(k) for k in ("exchange", "steer"))
    if grid and runtime.validate("exchange", grid):
        conditions["copy"] = copied(grid)
    if study and runtime.validate("steer", study):
        conditions["shift"] = shifted(study, "add")
        conditions["random"] = shifted(study, "random")
    pairs = behavior.pair_rows(runtime.existing("restate"))
    for role, keys in groups.items():
        for name, changes in conditions.items():
            stats = warnings(changes[k] for k in keys)
            counts.update({f"{name}_{role}_{field}": v for field, v in stats.items()})
        if all(k in pairs for k in keys):
            reply = behavior.transitions({k: pairs[k] for k in keys})
            counts.update({f"reply_{role}_{field}": str(value) for field, value in reply.items() if field != "matrix"})
    return counts
