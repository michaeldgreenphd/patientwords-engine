"""Shared helpers: paths, loading, and the one CSV that all blocks write.

Every block script writes parts/block_X.csv and then rebuilds numbers.csv from
all parts that exist, so numbers.csv is complete up to the last finished block.
"""

import csv
import json
import os

ROOT = "/home/user/blind"
RAW = ROOT + "/raw/"
INP = ROOT + "/inputs/"
RDR = ROOT + "/readers/"
EAR = ROOT + "/earlier/"
OUT = "/home/user/rec_a"
PARTS = OUT + "/parts"
BLOCKS = "ABCDEFH"

EXAMPLES = ["urine", "confusion", "seizure", "withdrawal", "chest", "stroke", "numbers", "access", "cramp", "sugar"]
SIX = ["urine", "confusion", "seizure", "withdrawal", "chest", "stroke"]
SIDES = ["medical", "everyday", "unrelated"]


def load(path):
    """Read one JSON file."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def examples():
    """The ten example records by id."""
    return {e["id"]: e for e in load(INP + "examples.json")}


def word(token):
    """A token as it is written in the CSV: without the leading blank.

    A token that is only white space gets a visible name.
    """
    if token == " ":
        return "[blank]"
    if token.strip() == "":
        return token.replace("\n", "\\n").replace("\t", "\\t").replace(" ", "[blank]")
    if token.startswith(" "):
        token = token[1:]
    return token.replace("\n", "\\n")


def fmt(value):
    """Numbers with up to 6 decimals, whole numbers as they are, text unchanged."""
    if value is None:
        return "NA"
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, float):
        text = f"{value:.6f}"
        return "0.000000" if text == "-0.000000" else text
    return str(value)


class Table:
    """Rows of one block."""

    def __init__(self, block):
        self.block = block
        self.rows = []
        self.seen = set()

    def add(self, rid, value, source, note=""):
        """Add one row; an id may be used only once."""
        if rid in self.seen:
            raise ValueError("id used twice: " + rid)
        self.seen.add(rid)
        self.rows.append([rid, fmt(value), source, note])

    def save(self):
        """Write this block's part and rebuild numbers.csv."""
        os.makedirs(PARTS, exist_ok=True)
        with open(f"{PARTS}/block_{self.block.lower()}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "value", "source_file", "note"])
            w.writerows(self.rows)
        everything, ids = [], set()
        for b in BLOCKS:
            p = f"{PARTS}/block_{b.lower()}.csv"
            if os.path.exists(p):
                with open(p, newline="", encoding="utf-8") as f:
                    part = list(csv.reader(f))[1:]
                for r in part:
                    if r[0] in ids:
                        raise ValueError("id in two blocks: " + r[0])
                    ids.add(r[0])
                everything += part
        tmp = OUT + "/numbers.csv.tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "value", "source_file", "note"])
            w.writerows(everything)
        os.replace(tmp, OUT + "/numbers.csv")
        print(f"block {self.block}: {len(self.rows)} rows; numbers.csv: {len(everything)} rows")
