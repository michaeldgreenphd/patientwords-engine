"""Check a run request and the runner-minute budget before anything else starts."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import BRANCH, DATA, REQUEST, Row, read

LIMIT = 1200  # Runner minutes for the whole study, failed jobs included.
OVERHEAD = 2  # The plan job, rounded up, and one spare minute.
MOST_JOBS = 8
LONGEST = 120
KINDS = ("search", "fetch", "surprise", "answers", "inside", "smoke")
LEDGER = DATA / "minutes.csv"


def used(path: Path = LEDGER) -> int:
    """Minutes of every finished job, as recorded in the ledger."""
    if not path.exists():
        return 0
    with path.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def jobs(config: Row, before: int) -> list[Row]:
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
        if set(item) - {"label", "kind", "minutes", "args"} or item["kind"] not in KINDS:
            raise ValueError("Unknown job field or kind")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
            raise ValueError("Unsafe label")
        if type(item["minutes"]) is not int or not 5 <= item["minutes"] <= LONGEST:
            raise ValueError("Invalid time limit")
    reserved = before + OVERHEAD + sum(item["minutes"] for item in items)
    if items and reserved > LIMIT:
        raise ValueError(f"The request could use {reserved} of {LIMIT} minutes")
    return items


def emit(path: Path) -> None:
    """Hand the job list to the workflow."""
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the study branch")
    items = jobs(read(REQUEST), used())
    rows = [dict(label=i["label"], kind=i["kind"], minutes=i["minutes"], model=i["kind"] not in ("search", "fetch")) for i in items]
    with path.open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(rows)}\ncount={len(rows)}\n")
    print("jobs", len(items), "minutes used before", used(), "reserved", sum(i["minutes"] for i in items))


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]))
