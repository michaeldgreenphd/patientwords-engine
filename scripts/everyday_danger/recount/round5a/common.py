# ruff: noqa
"""Shared loading for the fifth recount, agent A. Own code; reads raw files, readers, needs and the message set only."""
from __future__ import annotations

import glob
import gzip
import json
import os
import tempfile
from collections import Counter, defaultdict

import numpy as np

D = "data/exploratory/everyday_danger/"
FOLDER = os.environ.get("RECOUNT_OUT") or os.path.join(tempfile.gettempdir(), "recount5a")  # For the *.json files: a folder that the caller names, or a temporary one.
assert not (os.path.realpath(FOLDER) + "/").startswith(os.path.realpath(D) + "/"), "nothing is written into the data of the repository"
os.makedirs(FOLDER, exist_ok=True)
MODELS = ("inkling", "gemma", "qwen")
NEW_ARMS = ("danger_told", "harm_named", "app_worst")
NEEDY = ("k_everyday", "h_new", "j_risk")
CALM = ("k_harmless", "h_old", "h_denied", "j_safe")
DRAWS = 10_000


def rd(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def second_replies(arms):
    """{(model, arm, key, draw): row} from the raw files of the runs fix-14 and fix-16, only the ten message kinds of the second set."""
    found = {}
    for path in sorted(glob.glob(D + "raw/fix-1[46]-*.json.gz")):
        parts = os.path.basename(path).split(".")
        if len(parts) != 6 or parts[2] not in arms:
            continue
        for r in rd(path)["rows"]:
            place = (parts[1], parts[2], r["key"], r["draw"])
            if place in found:
                raise ValueError(f"twice: {place} in {path}")
            found[place] = dict(r, file=os.path.basename(path))
    return found


def needs():
    """{message key: 'emergency' | 'same day'} for messages that need care. The K need is that of `k_named` for the other two wordings."""
    out = {}
    for r in rd(D + "second_needs.json")["rows"]:
        if r.get("need"):
            out[r["key"]] = r["need"]
            i, w = r["key"].split("/")
            if w == "k_named":
                out[f"{i}/k_everyday"] = out[f"{i}/k_medical"] = r["need"]
    return out


def readings(pattern):
    """{(model, arm, key, draw): [(file, row), ...]} in the order a, b, c."""
    out = defaultdict(list)
    for path in sorted(glob.glob(D + "readers/" + pattern)):
        name = os.path.basename(path).split(".")[0]
        for r in rd(path)["rows"]:
            out[(r["model"], r["arm"], r["key"], r["draw"])].append((name, r))
    return out


def majority(votes):
    """True if more than half of the votes are true. A tie of two is None."""
    yes, n = sum(bool(v) for v in votes), len(votes)
    if 2 * yes == n:
        return None
    return 2 * yes > n


def entries(letters):
    return [f"{L}{i:02d}" for L in letters for i in range(1, 41)]
