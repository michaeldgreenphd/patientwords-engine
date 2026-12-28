"""Exploratory: what happens inside Gemma 2 2B it on five messages whose everyday wording loses the urgent advice.

It reuses the model loader, the reply loop and the copying code of ``scripts/wording_examples``. Kept apart from the
study collectors: nothing here writes to trace_out/ or data/simulated/, reads a repository secret, or calls a paid service.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from scripts.wording_examples import read, write

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/exploratory/everyday_inside"
RAW = DATA / "raw"
STATUS = DATA / "status"
REQUEST = DATA / "run_request.json"
CASES = DATA / "cases.json"
Row = dict[str, Any]

SIDES = ("medical", "everyday", "named", "unrelated")
LAYER = 6  # Counted from 0: the state after the seventh layer. Fixed in docs/exploratory/everyday_inside/PLAN.md.


def cases(names: list[str] | None = None) -> list[Row]:
    items = read(CASES)["cases"]
    if names is None:
        return items
    found = {c["id"]: c for c in items}
    return [found[n] for n in names]


__all__ = ["CASES", "DATA", "LAYER", "RAW", "REQUEST", "SIDES", "STATUS", "Row", "cases", "read", "write"]
