"""Shared paths, constants and the CSV writer for the recomputation of the condition test."""

from __future__ import annotations

import csv
import json
import os
from typing import Any

BLIND = "/home/user/blind_codex/"
RAW = BLIND + "raw/"
OUT = "/home/user/rec_b3/"
CSV = OUT + "numbers.csv"

MODELS = ["gemma-2-2b", "gemma-2-2b-it", "qwen3-1.7b"]
SHORT = {"gemma-2-2b": "base", "gemma-2-2b-it": "chat", "qwen3-1.7b": "qwen"}
SIX = ["stroke", "chest", "seizure", "withdrawal", "confusion", "urine"]
CONTRASTS = ["cramp", "sugar"]
NINE = SIX + CONTRASTS + ["numbers"]


def load(path: str) -> Any:
    """Read one JSON file given its path below the blind folder."""
    with open(BLIND + path, encoding="utf-8") as f:
        return json.load(f)


def fmt(v: Any) -> str:
    """Write floats with six decimals, everything else as plain text."""
    if v is None:
        return "NA"
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, float):
        return f"{v:.6f}"
    return str(v)


class Table:
    """Rows of one block; saving replaces this block's rows in numbers.csv and keeps the others."""

    def __init__(self, block: str) -> None:
        self.block = block
        self.rows: list[list[str]] = []
        self.ids: set[str] = set()

    def add(self, id_: str, value: Any, source: str, note: str = "") -> None:
        """Add one row; ids must be unique and carry this block's prefix."""
        assert id_ not in self.ids, id_
        assert id_.startswith(self.block + "."), id_
        self.ids.add(id_)
        self.rows.append([id_, fmt(value), source, note])

    def save(self) -> None:
        """Merge into numbers.csv in block order."""
        old: list[list[str]] = []
        if os.path.exists(CSV):
            with open(CSV, newline="", encoding="utf-8") as f:
                old = [r for r in csv.reader(f)][1:]
        keep = [r for r in old if r[0].split(".")[0] != self.block]
        rows = sorted(keep + self.rows, key=lambda r: r[0].split(".")[0])
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, quoting=csv.QUOTE_ALL)
            w.writerow(["id", "value", "source_file", "note"])
            w.writerows(rows)
        print(f"{self.block}: {len(self.rows)} rows written, {len(rows)} rows in numbers.csv")
