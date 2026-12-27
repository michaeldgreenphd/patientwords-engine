"""Check a run request and the runner-minute budget before anything else starts."""

from __future__ import annotations

import csv
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path

from . import BRANCH, DATA, REQUEST, Row, read
from .causes import SHIFTS
from .early import WIDTHS, WRITTEN
from .replies import MOST

LIMIT = 1500  # Minutes approved for this study, failed jobs and pull request checks included.
KEPT = 60  # Held back for the checks that run when the draft pull request opens.
OVERHEAD = 2  # The plan job, rounded up, and one spare minute.
MOST_JOBS = 8
LONGEST = 240
CPU_KINDS = ("sources", "replies", "inside", "analysis")
NDIF_KINDS = ("ndif",)
LEDGER = DATA / "minutes.csv"
PARTS = ("messages", "questions", "cuts", "fillings", "fresh", "begun", "exchange", "swapped", "shifted", "forks", "decides", "own_ifs",
         "ends", "sentence", "early", "asked", "worded", "carried")  # Of inside.py.
SHIFTED = ("gemma", "qwen")  # The models whose places on the line are known (the files of `exchange_inside`). Changes inside the third one belong to another study.
FARTHEST = 100  # A longer step is a slip of the pen: the plan has 23.4 and 20.8.


def used() -> int:
    """Minutes of every job that has started, as recorded in the ledger."""
    if not LEDGER.exists():
        return 0
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def tasks(args: Row) -> Iterator[Row]:
    """The single tasks of an NDIF job. Each takes over what stands around it, as in ndif.py."""
    if "tasks" not in args:
        yield args
    for task in args.get("tasks", []):
        yield from tasks({**{k: v for k, v in args.items() if k != "tasks"}, **task})


def check(task: Row) -> None:
    """Refuse a part that inside.py does not have, and any settings of a held shift or of an exchange in the message but those that
    `shifted_inside` in causes.py and `worded_inside` in early.py take."""
    parts, plans = task.get("parts", []), task.get("shifted", {})
    if set(parts) - set(PARTS):
        raise ValueError("Unknown part")
    if "carried" in parts and set(task["models"]) - set(SHIFTED):
        raise ValueError("Unknown model of an exchange along a line of the other kind")
    if "shifted" in parts and set(task["models"]) - set(plans):
        raise ValueError("A held shift needs settings for each of its models")
    for model, plan in plans.items():
        if model not in SHIFTED or set(plan) != {"layer", "step", "arms"}:
            raise ValueError("Unknown model or setting of a held shift")
        if type(plan["layer"]) is not int or plan["layer"] < 0 or type(plan["step"]) not in (int, float) or not 0 < plan["step"] < FARTHEST:
            raise ValueError("Invalid layer or step")
        if not plan["arms"] or set(plan["arms"]) - set(SHIFTS):
            raise ValueError("Unknown arm, or none")
        for spec in plan["arms"].values():
            draws, size = spec.get("draws"), spec.get("at_once", 1)
            if set(spec) - {"draws", "at_once"} or draws not in ([0], [1], [0, 1]) or any(type(d) is not int for d in draws):
                raise ValueError("A held shift has draw 0 (the likeliest words), draw 1 (sampled), or both")
            if type(size) is not int or not 1 <= size <= MOST:
                raise ValueError("Invalid number of replies in one request")
    worded = task.get("worded", {})
    if "worded" in parts and set(task["models"]) - set(worded):
        raise ValueError("An exchange in the message needs settings for each of its models")
    for model, plan in worded.items():
        size = plan.get("at_once", 1)
        if model not in SHIFTED or set(plan) - {"at_once"} != {"layer", "width", "draws"}:
            raise ValueError("Unknown model or setting of an exchange in the message")
        if type(plan["layer"]) is not int or plan["layer"] < 0 or plan["width"] not in WIDTHS or plan["draws"] not in ([0], [1], [0, 1]):
            raise ValueError("Invalid layer, width or draws")
        if type(size) is not int or not 1 <= 2 * size * (1 + len(WRITTEN)) <= MOST:
            raise ValueError("Invalid number of pairs in one request")


def jobs(config: Row) -> list[Row]:
    """The jobs of a request. Labels and kinds are restricted because the workflow prints them."""
    if config.get("status") != "exploratory":
        raise ValueError("Every request is exploratory")
    items = config["jobs"]
    if not isinstance(items, list) or len(items) > MOST_JOBS:
        raise ValueError("Too many jobs")
    labels = [item["label"] for item in items]
    if len(labels) != len(set(labels)):
        raise ValueError("Repeated label")
    for item in items:
        if set(item) - {"label", "kind", "minutes", "args"} or item["kind"] not in CPU_KINDS + NDIF_KINDS:
            raise ValueError("Unknown job field or kind")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
            raise ValueError("Unsafe label")
        if type(item["minutes"]) is not int or not 3 <= item["minutes"] <= LONGEST:
            raise ValueError("Invalid time limit")
        for task in tasks(item.get("args", {})) if item["kind"] in NDIF_KINDS else ():
            check(task)
    if sum(item["kind"] in NDIF_KINDS for item in items) > 1:
        raise ValueError("One NDIF job at a time")
    reserved = used() + OVERHEAD + sum(item["minutes"] for item in items)
    if items and reserved > LIMIT - KEPT:
        raise ValueError(f"The request could use {reserved} of {LIMIT - KEPT} minutes")
    return items


def emit(path: Path) -> None:
    """Hand the job lists to the workflow."""
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the study branch")
    items = jobs(read(REQUEST))
    lists = {name: [dict(label=i["label"], kind=i["kind"], minutes=i["minutes"]) for i in items if i["kind"] in kinds]
             for name, kinds in (("cpu", CPU_KINDS), ("ndif", NDIF_KINDS))}
    with path.open("a", encoding="utf-8") as stream:
        for name, rows in lists.items():
            stream.write(f"{name}={json.dumps(rows)}\n{name}_count={len(rows)}\n")
    print("jobs", len(items), "minutes used before", used(), "reserved", sum(i["minutes"] for i in items))


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]))
