"""An exploratory next-token experiment, isolated from the study collectors."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[2] / "data/exploratory/wording_circuits"
DOCS = DATA.parents[2] / "docs/exploratory"
REQUEST = DATA / "run_request.json"
MODEL = "gemma-2-2b"
CONTROL = "I20"
COUNT = 12
STAGES = ("stage1", "stage2", "stage3")
Case = dict[str, Any]
Row = dict[str, Any]


def cases() -> dict[str, Case]:
    """Return the fixed case set by identifier, rejecting ambiguous keys."""
    rows = json.loads((DATA / "cases.json").read_text(encoding="utf-8"))["cases"]
    result = {case["id"]: case for case in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate case identifiers")
    return result


def prompts(case: Case, index: int) -> tuple[str, str, str]:
    """Return reference, changed and neutral prompts for a one-based frame."""
    if not 1 <= index <= len(case["rewordings"]):
        raise IndexError(index)
    row = case["rewordings"][index - 1]
    return (row["carrier"].format(term=case["clinical"]),
            row["carrier"].format(term=case["patient"]), row["neutral"])


def report_path(stage: str) -> Path:
    if stage not in STAGES:
        raise ValueError(stage)
    return DOCS / f"wording_circuits_{stage}_20261214.md"
