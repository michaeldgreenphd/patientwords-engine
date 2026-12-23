"""Exploratory worked examples: the same sentence in medical and everyday words.

Kept apart from the study collectors. Nothing here writes to trace_out/ or
data/simulated/, reads a repository secret, or calls a paid service.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/exploratory/wording_examples"
RAW = DATA / "raw"
STATUS = DATA / "status"
DOCS = ROOT / "docs/exploratory/wording_examples"
REQUEST = DATA / "run_request.json"
Row = dict[str, Any]


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any, *, indent: int | None = 1) -> None:
    """Write through a temporary name, so that a stopped worker leaves whole files only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=indent, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)
