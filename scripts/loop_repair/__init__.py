"""Exploratory Inkling study. Pure offline tools unless the request workflow runs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/exploratory/loop_repair"
BANK = ROOT / "data/exploratory/wording_examples"
DOCS = ROOT / "docs/exploratory/loop_repair"
REPO = "michaeldgreenphd/patientwords-engine"
BRANCH = "astra/inkling-loop-repair"
REF = "refs/heads/" + BRANCH
REQUEST = DATA / "run_request.json"
WORKFLOW = ROOT / ".github/workflows/loop_repair.yml"
Row = dict[str, Any]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path) -> Any:
    return json.loads(path.read_bytes())


def encode(row: Any) -> bytes:
    return (json.dumps(row, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()


def place(visit: int) -> tuple[str, int]:
    """Return phase and physical layer, both referenced to zero-based visits."""
    if type(visit) is not int or not 0 <= visit < 48:
        raise ValueError("Expected a visit from 0 to 47")
    if visit < 6:
        return "before", visit
    if visit >= 42:
        return "after", visit - 24
    return f"pass{(visit - 6) // 12 + 1}", 6 + (visit - 6) % 12
