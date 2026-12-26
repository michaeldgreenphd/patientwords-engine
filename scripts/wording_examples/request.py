"""Check a run request and the runner-minute budget before any model is loaded."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import DATA, REQUEST, Row, read

BRANCH = "claude/project-thread-yipj9h"
LIMIT = 2765  # The 2,165 minutes of the first round and the 600 approved for the second, failed jobs and pull request checks included.
MOST_JOBS = 8
LONGEST = 290
OVERHEAD = 3 + 10  # Limits on the plan and collect jobs.
KINDS = ("probe", "nextword", "replies", "inside", "graphs", "repairs", "features", "scan")
LEDGER = DATA / "minutes.csv"


def used() -> int:
    if not LEDGER.exists():
        return 0
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def jobs(config: Row) -> list[Row]:
    """Return the job matrix. Labels and kinds are restricted because the workflow prints them."""
    if config.get("status") != "exploratory":
        raise ValueError("Every request is exploratory")
    items = config["jobs"]
    if not isinstance(items, list) or len(items) > MOST_JOBS:
        raise ValueError("At most eight jobs at once")
    labels = [item["label"] for item in items]
    if len(labels) != len(set(labels)):
        raise ValueError("Repeated label")
    for item in items:
        if set(item) - {"label", "kind", "minutes", "args"} or item["kind"] not in KINDS:
            raise ValueError("Unknown job field or kind")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
            raise ValueError("Unsafe label")
        if type(item["minutes"]) is not int or not 3 <= item["minutes"] <= LONGEST:
            raise ValueError("Invalid time limit")
    reserved = used() + OVERHEAD + sum(item["minutes"] for item in items)
    if items and reserved > LIMIT:
        raise ValueError(f"The request could use {reserved} of {LIMIT} minutes")
    return items


def earlier(config: Row) -> list[str]:
    """Runs whose finished jobs are to be saved now, before the whole run has ended."""
    runs = [str(r) for r in config.get("collect_from", [])]
    if not all(re.fullmatch(r"[0-9]{5,20}", r) for r in runs):
        raise ValueError("A run is named by its number")
    return runs


def emit(path: Path) -> None:
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the exploratory branch")
    config = read(REQUEST)
    items, runs = jobs(config), earlier(config)
    matrix = [dict(label=i["label"], kind=i["kind"], minutes=i["minutes"]) for i in items]
    with path.open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(matrix)}\ncount={len(matrix)}\nearlier={' '.join(runs)}\n")
    print("jobs", len(matrix), "minutes used before", used(), "reserved", sum(i["minutes"] for i in items))


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]))
