"""Check a run request and the runner-minute budget before any model is loaded."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import BRANCH, DATA, MESSAGES, REQUEST, Row, read

LIMIT = 900  # Approved by the owner on 2026-12-23 for new experiments, failed jobs included.
MOST_JOBS = 8
LONGEST = 120
OVERHEAD = 3 + 10  # Limits on the plan and collect jobs.
KINDS = ("passes", "replies", "smoke", "directions", "steered")
LEDGER = DATA.parent / "minutes.csv"


def used() -> int:
    if not LEDGER.exists():
        return 0
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def runs(item: Row) -> list[str]:
    """Earlier runs whose saved states a job reads."""
    return [str(r) for r in item.get("args", {}).get("runs", [])]


def jobs(config: Row) -> list[Row]:
    """Return the job matrix. Labels and kinds are restricted because the workflow prints them."""
    if config.get("status") != "exploratory":
        raise ValueError("Every request is exploratory")
    items = config["jobs"]
    if not isinstance(items, list) or not 1 <= len(items) <= MOST_JOBS:
        raise ValueError("One to eight jobs at once")
    labels = [item["label"] for item in items]
    if len(labels) != len(set(labels)):
        raise ValueError("Repeated label")
    for item in items:
        if set(item) - {"label", "kind", "minutes", "args"} or item["kind"] not in KINDS:
            raise ValueError("Unknown job field or kind")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
            raise ValueError("Unsafe label")
        if type(item["minutes"]) is not int or not 5 <= item["minutes"] <= LONGEST:
            raise ValueError("Invalid time limit")
        if item["kind"] == "directions" and not (runs(item) and all(re.fullmatch(r"[0-9]{6,20}", r) for r in runs(item))):
            raise ValueError("Directions need the numbers of earlier runs")
    reserved = used() + OVERHEAD + sum(item["minutes"] for item in items)
    if reserved > LIMIT:
        raise ValueError(f"The request could use {reserved} of {LIMIT} minutes")
    return items


def lists(items: list[Row]) -> None:
    """Fail here, before any model is loaded, if a list of messages is missing or badly formed."""
    for item in items:
        args = item.get("args", {})
        for key in ("messages", "replies"):
            if key not in args:
                continue
            asked = read(MESSAGES / args[key])
            rows = asked["messages"] if "messages" in asked else asked["items"]
            if len({r["id"] for r in rows}) != len(rows):
                raise ValueError(f"Repeated id in {args[key]}")
            for r in rows:
                if not r["text"].strip() or (r.get("mark") and r["text"].count(r["mark"]) != 1):
                    raise ValueError(f"Bad message {r['id']} in {args[key]}")
                push, block = r.get("push"), r.get("block")
                if block and (push or not r["text"].startswith(block["cue"] + " ") or not set(block["readers"]) <= {"message", "answer"}):
                    raise ValueError(f"Bad block {r['id']} in {args[key]}")
                if push and not ({"vector", "layer"} <= set(push) or {"to", "part", "along", "layer"} <= set(push) or {"mean", "layer"} <= set(push)):
                    raise ValueError(f"Bad push {r['id']} in {args[key]}")
                if push and "mean" in push and len(asked["sets"][push["mean"]]["plus"]) != len(asked["sets"][push["mean"]]["minus"]):
                    raise ValueError(f"Uneven set {push['mean']} in {args[key]}")
                if push and push.get("part", "along") not in ("whole", "along", "rest", "random"):
                    raise ValueError(f"Unknown part {r['id']} in {args[key]}")
                if push and push.get("part") == "random" and type(push.get("random")) is not int:
                    raise ValueError(f"A random push needs a seed: {r['id']}")
        if args.get("vectors") and not (DATA / args["vectors"]).is_file():
            raise ValueError(f"Missing {args['vectors']}")


def emit(path: Path) -> None:
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the exploratory branch")
    items = jobs(read(REQUEST))
    lists(items)
    matrix = [dict(label=i["label"], kind=i["kind"], minutes=i["minutes"], runs=" ".join(runs(i))) for i in items]
    with path.open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(matrix)}\ncount={len(matrix)}\n")
    print("jobs", len(matrix), "minutes used before", used(), "reserved", sum(i["minutes"] for i in items))


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]))
