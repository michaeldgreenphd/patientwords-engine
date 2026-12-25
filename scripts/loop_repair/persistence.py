"""Separate a measured change to a residual vector from a changed word or action."""

from __future__ import annotations

import math

from . import Row, place
from .transfer import CHECKPOINTS


def point(triple: list[float]) -> Row:
    d, move, remaining = triple
    if not all(math.isfinite(v) and v >= 0 for v in triple):
        raise ValueError("Invalid movement")
    if 2 * max(triple) > sum(triple) + 0.0001 * (1 + max(triple)):
        raise ValueError("Inconsistent distances")
    return dict(separation=d, movement=move, residual=remaining, relative=move/d if d else None,
                closer=1-remaining/d if d else None)


def path(series: list, site: int) -> dict[int, Row]:
    """Use raw Euclidean distances at the matching position on each unmodified row."""
    if len(series) != len(CHECKPOINTS) or site not in (0, 1):
        raise ValueError("Invalid trajectory")
    return {v: point(row[site]) for v, row in zip(CHECKPOINTS, series, strict=True)}


def summary(series: list, site: int) -> Row:
    data = path(series, site)
    moved = [v for v, p in data.items() if p["movement"] > 0]
    nearer = [v for v, p in data.items() if p["closer"] is not None and p["closer"] > 1e-5]
    result = dict(first_change=min(moved) if moved else None, last_change=max(moved) if moved else None,
                  first_closer=min(nearer) if nearer else None, last_closer=max(nearer) if nearer else None,
                  returned_exact=bool(moved and 47 not in moved), lost_proximity=bool(nearer and 47 not in nearer))
    for v in CHECKPOINTS:
        result[f"closer_{v}"] = data[v]["closer"]
        result[f"movement_{v}"] = data[v]["relative"]
    return result


def visits(setting: str) -> list[int]:
    """A bank replacement is dated at the start of the receiving pass."""
    _, layer, passes, _, _ = setting.split(".")
    physical = int(layer)
    phases = [f"pass{turn}" for turn in passes] if passes != "0" else ["before", "after"]
    seen = [v for v in range(48) if place(v)[0] in phases and place(v)[1] == physical]
    if len(seen) != len(passes):
        raise ValueError("Invalid pass or physical layer")
    return seen


def check(setting: str, arm: str, series: list) -> Row:
    """No pre-edit change. No self drift. A phrase change may affect the last position later."""
    site = setting.split(".")[3]
    start = visits(setting)[0]
    result = {}
    for index, label in enumerate(("phrase", "last")):
        before = path(series, index)
        zero = [v for v in CHECKPOINTS if v < start or arm == "self" or (site == "last" and label == "phrase")]
        valid = all(before[v]["movement"] == 0 for v in zero)
        result.update({f"{label}_{k}": x for k, x in summary(series, index).items()})
        result[f"{label}_unchanged_check"] = valid
    return result
