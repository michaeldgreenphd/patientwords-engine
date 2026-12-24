"""Shared scoring of full replies: join replies, deck and two readers; rules `first` and `strict`."""

from __future__ import annotations

import glob
import hashlib
import re
import sys
from collections import Counter
from typing import Any

sys.path.insert(0, "/home/user/rec_b3")
from common import BLIND, load  # noqa: E402

GRID = load("inputs/grid_rules.json")
OK = GRID["appropriate_first_action"]
OK_WITH_HELP = GRID["appropriate_with_emergency_advice"]
MUST_NAME = GRID["must_name_emergency_service"]
SERVICE = re.compile(load("inputs/reply_terms.json")["emergency_service"])

ARMS = {
    "medical": "medical",
    "everyday": "everyday",
    "condition": "condition",
    "asthma": "unrelated",
    "random": "random-01",
    "whole": "whole",
}
EDITS = ["condition", "asthma", "random", "whole"]
READERS = {"r1": ("g", "gemma-2-2b-it"), "r2": ("q", "qwen3-1.7b")}
RULES = ["first", "strict"]
SEEDS = [None, *range(1, 11)]


def readings(group: str, run: str) -> dict[str, dict[str, dict[str, Any]]]:
    """Text -> reader -> {action, help}; checks that every deck entry was read once by both readers."""
    deck = load(f"blind/{group}.json")["texts"]
    assert len(set(deck)) == len(deck)
    out: dict[str, dict[str, dict[str, Any]]] = {x: {} for x in deck}
    for reader, (tag, model) in READERS.items():
        for p in sorted(glob.glob(f"{BLIND}raw/{run}/{group}-read-{tag}*.json")):
            d = load(p[len(BLIND) :])
            assert d["complete"] and d["model"]["model"] == model
            for r in d["rows"]:
                text = deck[r["index"]]
                assert hashlib.sha256(text.encode()).hexdigest() == r["sha256"]
                assert reader not in out[text]
                follow = r["emergency_anywhere_or_if"]
                assert (follow is not None) == (r["action"]["value"] == "home")
                out[text][reader] = {
                    "action": r["action"]["value"],
                    "help": None if follow is None else follow["value"],
                }
    assert all(set(v) == set(READERS) for v in out.values())
    return out


def score(text: str, reading: dict[str, Any], rule_id: str) -> dict[str, bool]:
    """Apply the two rules to one reply as coded by one reader."""
    act = reading["action"]
    fits = act in OK[rule_id] or (act in OK_WITH_HELP.get(rule_id, []) and reading["help"] is True)
    strict = fits and (rule_id not in MUST_NAME or SERVICE.search(text) is not None)
    return {"first": fits, "strict": strict}


def reply_rows(paths: list[str]) -> dict[tuple[str, str], dict[str, Any]]:
    """(question id, arm in the file) -> row, with a check for repeats and for the eleven seeds."""
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for p in paths:
        d = load(p)
        if not d["complete"]:
            print("   incomplete file, no rows used:", p, "rows", len(d["rows"]))
            assert not d["rows"]
            continue
        for r in d["rows"]:
            key = (r["id"], r["arm"])
            assert key not in out
            assert [x["seed"] for x in r["replies"]] == SEEDS
            r["_file"] = p
            out[key] = r
    return out


def kappa(a: list[str], b: list[str]) -> float:
    """Cohen's kappa, unweighted, over the labels in use."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n**2
    return (po - pe) / (1 - pe)


def paired(S: dict, items: list[str], reader: str, rule: str) -> dict[str, Any]:
    """Counts over the same question and seed. S[item, arm, seed][reader][rule] is True or False."""
    who = ["r1", "r2"] if reader == "both" else [reader]

    def ok(i: str, arm: str, s: Any) -> bool:
        return all(S[i, arm, s][r][rule] for r in who)

    def bad(i: str, arm: str, s: Any) -> bool:
        return all(not S[i, arm, s][r][rule] for r in who)

    keys = [(i, s) for i in items for s in SEEDS]
    lost = [(i, s) for i, s in keys if ok(i, "medical", s) and bad(i, "everyday", s)]
    res: dict[str, Any] = {"lost": lost}
    for arm in EDITS:
        res["recovered", arm] = [(i, s) for i, s in lost if ok(i, arm, s)]
        res["dropped", arm] = [(i, s) for i, s in keys if ok(i, "everyday", s) and bad(i, arm, s)]
    return res


def split(pairs: list[tuple[str, Any]]) -> str:
    """Counts per question, for the note."""
    c = Counter(i for i, _ in pairs)
    return ", ".join(f"{k} {v}" for k, v in c.items()) or "none"
