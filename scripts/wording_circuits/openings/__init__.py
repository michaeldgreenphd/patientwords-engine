"""Exploratory two-sentence test. Reuse the questions, fit and named action check from #216."""

from __future__ import annotations

import json
from pathlib import Path

from .. import DATA, DOCS, Row
from ..bridge import rule as previous_rule
from ..emergency import digest
from ..lessons import read_rows

ROOT = DATA.parent / "cs221m_replies"
PAGES = DOCS / ROOT.name
RULE = "d2ad69833b013c45ba46da1d30fa482437b3de56cfa6cb3367a90702231f598a"
LIMIT = 96
TIMING = "cs-timing"
WORKERS = ("cs-replies-a", "cs-replies-b")


def rule() -> Row:
    path = ROOT / "action_rule.json"
    if digest(path) != RULE:
        raise ValueError("The exploratory phrase list changed")
    spec = json.loads(path.read_bytes())
    if any(spec[k] != v for k, v in previous_rule().items() if k != "labels"):
        raise ValueError("The original action patterns changed")
    return spec


def record(run: str, suffix: str) -> Row:
    return json.loads((ROOT / "status" / f"{run}-{suffix}.json").read_bytes())


def raw_path(run: str, label: str) -> Path:
    return ROOT / "status" / f"{run}-{label}.csv"


def observations(run: str, label: str) -> list[Row]:
    path = raw_path(run, label)
    return read_rows(path) if path.exists() else []


def jobs() -> list[Row]:
    path = ROOT / "jobs.csv"
    return read_rows(path) if path.exists() else []
