"""Exploratory weekend tests on the frozen questions. No model import for offline work."""

from __future__ import annotations

import json
from pathlib import Path

from .. import DATA, DOCS, Row
from ..emergency import digest
from ..lessons import read_rows

ROOT = DATA.parent / "cs221m_weekend"
PAGES = DOCS / ROOT.name
STATUS = ROOT / "status"
RULE = "c6919d6e5b40950c92207898bf9adc02d30164d0879b7bea695df961ea7d03a1"
BRANCH = "astra/cs221m-weekend"
BUDGET = 1200
LIMIT = 200
WIDTH = 24
STAGES = "abcde"


def checked(path: Path, expected: str) -> Row:
    if digest(path) != expected:
        raise ValueError(f"Exploratory file changed: {path.name}")
    return json.loads(path.read_bytes())


def record(run: str, label: str) -> Row:
    return json.loads((STATUS / f"{run}-{label}.json").read_bytes())


def raw(run: str, label: str) -> list[Row]:
    path = STATUS / f"{run}-{label}.csv"
    return read_rows(path) if path.exists() else []


def jobs() -> list[Row]:
    path = ROOT / "jobs.csv"
    return read_rows(path) if path.exists() else []
