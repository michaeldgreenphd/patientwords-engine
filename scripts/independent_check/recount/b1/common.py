"""Small helpers shared by the block scripts: paths, loading, and saving rows.

Run each block as:  /home/user/venv/bin/python -I /home/user/rec_b/block_a.py
Python runs with -I, so each block adds this folder to the import path itself.
"""

import csv
import json
import os

BLIND = "/home/user/blind/"
OUT = "/home/user/rec_b/"
ORDER = ["A", "B", "C", "D", "E", "F", "H"]

TEN = ["urine", "confusion", "seizure", "withdrawal", "chest", "stroke", "numbers", "access", "cramp", "sugar"]
# The six wording changes: the examples of kind "flip" without "numbers"
# (the specification names "the six flips and `numbers`").
SIX = ["urine", "confusion", "seizure", "withdrawal", "chest", "stroke"]
SIDES = ["medical", "everyday", "unrelated"]

_cache = {}


def load(rel):
    """Read a JSON file below the blind folder once."""
    if rel not in _cache:
        with open(BLIND + rel, encoding="utf-8") as f:
            _cache[rel] = json.load(f)
    return _cache[rel]


def rows32(rel):
    """The float32 rows of a next-word file."""
    return load(rel)["records"]["float32"]["rows"]


def examples():
    """The ten examples by id."""
    return {e["id"]: e for e in load("inputs/examples.json")}


def strip(word):
    """Write a token without its one leading blank."""
    word = word[1:] if word.startswith(" ") else word
    return word.replace("\n", "\\n")


def blank_note(word):
    """A note for tokens that would look empty or odd in the table."""
    if word == " ":
        return "the token is a single blank, so nothing is left without it"
    if "\n" in word:
        return "the token is a line break"
    return ""


def fmt(value):
    """Numbers with six decimals, whole numbers as they are, text unchanged."""
    if value is None:
        return "NA"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        if value != value:
            return "NA"
        return f"{value:.6f}"
    return str(value)


class Rows:
    """Collect rows for one block and refuse an id that is used twice."""

    def __init__(self, block):
        self.block = block
        self.rows = []
        self.seen = {}

    def add(self, id_, value, source, note=""):
        value = fmt(value)
        if id_ in self.seen:
            raise ValueError(f"id used twice: {id_} ({self.seen[id_]} / {value})")
        self.seen[id_] = value
        self.rows.append((id_, value, source, note))

    def save(self):
        """Write this block and rebuild numbers.csv from all blocks on disk."""
        os.makedirs(OUT + "parts", exist_ok=True)
        path = OUT + f"parts/{self.block}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "value", "source_file", "note"])
            w.writerows(self.rows)
        total = 0
        tmp = OUT + "numbers.csv.tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "value", "source_file", "note"])
            for b in ORDER:
                p = OUT + f"parts/{b}.csv"
                if os.path.exists(p):
                    with open(p, newline="", encoding="utf-8") as g:
                        r = csv.reader(g)
                        next(r)
                        for row in r:
                            w.writerow(row)
                            total += 1
        os.replace(tmp, OUT + "numbers.csv")
        print(f"block {self.block}: {len(self.rows)} rows; numbers.csv: {total} rows")
