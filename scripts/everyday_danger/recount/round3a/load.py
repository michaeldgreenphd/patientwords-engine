# ruff: noqa
"""Agent A, own code: reads the raw replies and the readings. Nothing in the repository is written."""
from __future__ import annotations

import collections
import glob
import gzip
import json
import os

DATA = "data/exploratory/everyday_danger"
MODELS = ("inkling", "gemma", "qwen")
Key = tuple[str, str, str, int]  # model, arm, key, draw


def rd(path: str) -> dict:
    """One zipped file."""
    with gzip.open(os.path.join(DATA, path), "rt", encoding="utf-8") as f:
        return json.load(f)


def names(pattern: str) -> list[str]:
    """Files by name. The files that the brief closes (`fix-14-*`) are left out."""
    found = sorted(glob.glob(os.path.join(DATA, pattern)))
    return [os.path.relpath(p, DATA) for p in found if not os.path.basename(p).startswith("fix-14")]


def replies(only_arms: set[str] | None = None) -> dict[Key, list[dict]]:
    """Every raw reply by model, arm, key and draw, with the file that it comes from."""
    out: dict[Key, list[dict]] = collections.defaultdict(list)
    for p in names("raw/*.json.gz"):
        parts = os.path.basename(p).split(".")
        if len(parts) < 6 or (only_arms and parts[2] not in only_arms):
            continue
        o = rd(p)
        if not o.get("rows") or "text" not in o["rows"][0]:
            continue
        m, a = o["meta"]["model"], o["meta"]["arm"]
        assert (m, a) == (parts[1], parts[2]), p
        for r in o["rows"]:
            out[m, a, r["key"], r["draw"]].append(dict(r, file=os.path.basename(p)))
    return out


def readings(group: str) -> dict[Key, list[dict]]:
    """All readings of one group (`there`, `job2`, `job4b`, `new`) by reply."""
    out: dict[Key, list[dict]] = collections.defaultdict(list)
    for p in names(f"readers/{group}-*.json.gz"):
        for r in rd(p)["rows"]:
            out[r["model"], r["arm"], r["key"], r["draw"]].append(dict(r, file=os.path.basename(p)))
    return out
