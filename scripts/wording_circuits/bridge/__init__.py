"""Exploratory reply steering and removal of several wording directions."""

from __future__ import annotations

import json

from .. import DATA, DOCS, Row
from ..emergency import digest
from ..lessons import read_rows

ROOT = DATA.parent / "cs221m_bridge"
PAGES = DOCS / ROOT.name
RULE = "e6672c9cacf32cdb5418b9e9b6036dfd39951be6419dd89422af86c708d22968"


def rule() -> Row:
    path = ROOT / "action_rule.json"
    if digest(path) != RULE:
        raise ValueError("The exploratory action list changed")
    return json.loads(path.read_bytes())


def existing(name: str) -> list[Row]:
    path = ROOT / f"{name}.csv"
    return read_rows(path) if path.is_file() else []


def record(run: str, suffix: str) -> Row:
    return json.loads((ROOT / "status" / f"{run}-{suffix}.json").read_bytes())
