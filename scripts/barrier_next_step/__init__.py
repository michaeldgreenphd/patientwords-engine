"""Exploratory test of follow-up advice after a person names a barrier to care. Plan: docs/exploratory/barrier_next_step/PLAN.md."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

Row = dict[str, Any]
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "exploratory" / "barrier_next_step"
REQUEST = DATA / "run_request.json"
RAW = DATA / "raw"  # Files as the runners wrote them.
STATUS = DATA / "status"
SEALED = DATA / "sealed"  # Encrypted files that carry conversation text from a runner to the author.
BRANCH = "claude/project-thread-ibj45x"
SEED = 20261226

MODEL = ("google/gemma-2-2b-it", "299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8")
DATASET = "allenai/WildChat-4.8M"


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any, indent: int | None = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    part.write_text(json.dumps(value, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
    part.replace(path)
