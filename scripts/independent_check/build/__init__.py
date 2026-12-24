"""New exploratory experiments of the independent check, on free CPU runners.

Kept apart from the study collectors and from the lead branch's worked examples, whose
loader and sampling loop are reused. Nothing here reads a repository secret, calls a paid
service, or writes outside data/exploratory/independent_check/.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data/exploratory/independent_check/build"
RAW = DATA / "raw"
STATUS = DATA / "status"
MESSAGES = DATA / "messages"
REQUEST = DATA / "run_request.json"
BRANCH = "claude/chil-independent-check"
Row = dict[str, Any]


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any, *, indent: int | None = 1) -> None:
    """Write through a temporary name, so that a stopped worker leaves whole files only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=indent, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)
