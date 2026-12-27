"""Exploratory study: everyday wordings of urgent problems, what the model knew, and what repairs the advice.

Writes only under data/, docs/ and scripts/ in the folders named everyday_danger.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

Row = dict[str, Any]
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "exploratory" / "everyday_danger"
RAW = DATA / "raw"
STATUS = DATA / "status"
REQUEST = DATA / "run_request.json"
BRANCH = "claude/everyday-danger-repair"
SEED = 20261224


def read(path: Path) -> Any:
    """Read a JSON file, compressed or not."""
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any, indent: int | None = 1) -> None:
    """Write JSON through a temporary file, so that a stopped job leaves a whole file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=indent) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    if path.suffix == ".gz":
        with temporary.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as stream:
            stream.write(text.encode("utf-8"))
    else:
        temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)
