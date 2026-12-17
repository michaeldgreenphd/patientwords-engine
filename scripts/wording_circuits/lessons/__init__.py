"""Frozen exploratory comparisons. Only the hosted runner performs inference."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .. import DATA, DOCS, Row
from ..emergency import digest

ROOT = DATA.parent / "cs221m"
PAGES = DOCS / ROOT.name
STUDY = ROOT.name
FROZEN = "beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851"
WITNESSES = ("D15", "D16", "B2", "I20")


def read_rows(path: Path) -> list[Row]:
    """Keep every field as text until the column's unit is known."""
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load(name: str) -> list[Row]:
    return read_rows(ROOT / f"{name}.csv")


def inputs() -> Row:
    path = ROOT / "cases.json"
    if digest(path) != FROZEN:
        raise ValueError("The exploratory cases or split changed")
    return json.loads(path.read_text(encoding="utf-8"))


def groups() -> dict[str, Row]:
    return {g["id"]: g for g in inputs()["groups"]}


def split(part: str, role: str = "case") -> list[str]:
    return [k for k, v in groups().items() if v["role"] == role and v["split"] == part]
