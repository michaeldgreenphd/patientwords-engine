"""Exploratory test 3. Decide each step before allowing the next measurement."""

from __future__ import annotations

import json
import math
from collections.abc import Iterable

from .. import Row
from ..emergency import CASES, CONTROLS
from ..lessons import exchange, scope
from ..transfer import effects
from . import VERSIONS
from .scores import Reads

PAIRS = VERSIONS + tuple((cid, "O1") for cid in CONTROLS)
COPIES = ("same", "clean", "corrupt")


def step_a(rows: list[Row]) -> Row:
    reads = Reads.index(rows)
    details = []
    for key in VERSIONS:
        values = [reads.mass(key, v) for v in COPIES]
        gap = reads.gap(key)
        details.append(dict(case=key[0], arm=key[1], donor=exchange.donors()[key[0]], gap=gap,
                            **effects("mass", gap, reads.mass(key), *values)))
    recovered = sum(r["recovery"] is not None and r["recovery"] >= 0.50 for r in details)
    specific = sum(r["specific"] is not None and r["specific"] >= 0.25 for r in details)
    return dict(details=details, recovered=recovered, specific=specific,
                omitted=sum(r["recovery"] is None for r in details), passed=recovered >= 9 and specific >= 9)


def retained(length2: float, error2: float) -> float | None:
    if not all(0 <= v < math.inf for v in (length2, error2)):
        raise ValueError("Invalid squared distance")
    return 1 - error2 / length2 if length2 else None


def step_b(rows: list[Row]) -> Row:
    reads = Reads.index(rows)
    details = []
    for key in VERSIONS:
        detail = json.loads(reads.rows[key, "rebuilt"]["detail"])
        share = retained(detail["length2"], detail["error2"])
        before, after = reads.gap(key), reads.gap(key, "rebuilt")
        details.append(dict(case=key[0], arm=key[1], retained=share, before=before, after=after,
                            close=abs(after - before) <= 0.25 * abs(before)))
    kept = sum(r["retained"] is not None and r["retained"] >= 0.50 for r in details)
    close = sum(r["close"] for r in details)
    return dict(details=details, kept=kept, close=close, undefined=sum(r["retained"] is None for r in details),
                passed=kept >= 9 and close >= 9)


def sign(x: float) -> int:
    if not math.isfinite(x):
        raise ValueError("Invalid activation difference")
    return int(x > 0) - int(x < 0)


def select(deltas: Iterable[float]) -> list[int]:
    """Rank signed training differences. Break ties at the lower zero-based index."""
    values = list(deltas)
    if not all(map(math.isfinite, values)):
        raise ValueError("Non-finite training differences")
    return sorted(range(len(values)), key=lambda i: (-values[i], i))[:5]


def step_c(entries: list[Row]) -> list[Row]:
    if len({r["index"] for r in entries}) != 5 or len(entries) != 5:
        raise ValueError("Expected five different indices")
    scored = []
    for entry in entries:
        direction = entry["train"]
        tests, controls = entry["test"], entry["controls"]
        if (len(tests) != 12 or len(controls) != 8 or not 0 <= entry["index"] < 16384
                or any(s not in (-1, 0, 1) for s in (direction, *tests, *controls))):
            raise ValueError("Invalid sign record")
        a, b = tests.count(direction), controls.count(direction)
        scored.append(dict(entry, test_matches=a, control_matches=b, consistent=direction != 0 and a >= 9 and b <= 2))
    return scored


def result(rows: list[Row], worker: Row) -> Row:
    fit = [dict(case=r["case"], **json.loads(r["detail"])) for r in rows if r["variant"] == "base"]
    fractions = {label: scope.fraction_explained(fit, pool) for label, pool in
                 (("all", CASES + CONTROLS), ("cases", CASES), ("controls", CONTROLS))}
    a = step_a(rows)
    b = step_b(rows) if a["passed"] else None
    passed = bool(b and b["passed"])
    if ("entries" in worker) != passed:
        raise ValueError("Unexpected or missing conditional sign comparison")
    c = step_c(worker["entries"]) if passed else None
    return dict(step_a=a, step_b=b, step_c=c, fraction_explained=fractions, passed=passed)
