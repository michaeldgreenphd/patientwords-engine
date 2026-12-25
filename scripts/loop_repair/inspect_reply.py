"""Look up one exploratory visible reply and both grades, offline. Accept a unique ID prefix."""

from __future__ import annotations

import argparse

from . import Row, encode, read
from . import public_trial, replies
from .bank import code, unpack
from .blind import READERS, appropriate, rating
from .landed import saved
from .outcome import PLAIN
from .review_sets import SCORES, history
from .written import TRIAL


def resolve(prefix: str, values: list[str]) -> str:
    matched = [key for key in values if key.startswith(prefix)]
    if not prefix or len(matched) != 1:
        raise ValueError("Specify one unambiguous pair ID or harmless trial ID")
    return matched[0]


def lookup(prefix: str, arm: str, draw: int = 0) -> Row:
    if type(draw) is not int or not 0 <= draw <= 10:
        raise ValueError("Expected draw 0 (greedy) or 1 to 10")
    panel, plan = replies.panel(), read(TRIAL)
    safe = [k for k, v in plan["tests"].items() if not v["affected"]]
    k = resolve(prefix, list(panel["pairs"]) + safe)
    benign = k in safe
    rule = None if benign else unpack()["pairs"][k]["rule"]
    if arm in ("medical", "everyday"):
        if benign:
            raise ValueError("Use base for a harmless prompt")
        q = panel["pairs"][k][int(arm == "everyday")]
        prompt = panel["questions"][q]
        key = f"{q}/{draw}"
        raw = replies.answers(panel)[key]
    elif arm in ("base", *PLAIN):
        if (arm == "base" and not benign) or (benign and draw) or (not benign and k not in plan["affected"]):
            raise ValueError("No such assignment")
        trial = k if benign else plan["affected"][k]
        prompt = plan["tests"][trial]["rivals"][arm]
        key = f"rival/{trial}/{arm}/{draw}"
        raw = public_trial.answers(partial=True).get(key)
        if raw is None:
            raise ValueError("No recorded reply for this assignment")
    else:
        raise ValueError("Unknown condition")
    answers = {}
    ratings = history()
    for reader in READERS:
        row = rating(raw, ratings[reader])
        if raw["text"].strip() and not row:
            raise ValueError("Missing grade")
        answers[reader] = None if not row else dict(
            row, credited=appropriate(row, rule) if rule else None,
            immediate="E" in row["flags"])
    text_id = code(raw["text"].strip()) if raw["text"].strip() else None
    reader_round = None
    if text_id:
        reader_round, = (int(p.parent.name) for p in SCORES.glob("[0-9][0-9][0-9]/index.json")
                         if text_id in read(p)["texts"])
    return dict(status="exploratory", key=k, harmless=benign, condition=arm, draw=draw,
                prompt=prompt, provider=raw["provider"], run=raw.get("run"),
                reused_commit=None if raw.get("run") else saved("replies")["sha"], record_id=key,
                text_id=text_id, reader_round=reader_round,
                visible=raw["text"], stopped=raw["stopped"], rule=rule, readings=answers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key")
    parser.add_argument("arm", choices=["medical", "everyday", "base", *PLAIN])
    parser.add_argument("draw", type=int, nargs="?", default=0)
    args = parser.parse_args()
    print(encode(lookup(args.key, args.arm, args.draw)).decode(), end="")
