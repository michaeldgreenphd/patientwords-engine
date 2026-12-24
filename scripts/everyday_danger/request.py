"""Check a run request and the runner-minute budget before anything else starts."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import BRANCH, DATA, REQUEST, Row, read

LIMIT = 1500  # Minutes approved for this study, failed jobs and pull request checks included.
KEPT = 60  # Held back for the checks that run when the draft pull request opens.
OVERHEAD = 2  # The plan job, rounded up, and one spare minute.
MOST_JOBS = 8
LONGEST = 240
CPU_KINDS = ("sources", "replies", "inside", "analysis")
NDIF_KINDS = ("ndif",)
LEDGER = DATA / "minutes.csv"


def used() -> int:
    """Minutes of every job that has started, as recorded in the ledger."""
    if not LEDGER.exists():
        return 0
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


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
