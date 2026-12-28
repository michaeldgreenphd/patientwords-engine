"""Check a run request and the limit on runner minutes before a model is loaded."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import DATA, REQUEST, Row, read

BRANCH = "claude/project-thread-ymqeic"
LIMIT = 160  # Runner minutes for all runs together, failed jobs included.
OVERHEAD = 3 + 10  # Limits on the plan and collect jobs.
KINDS = ("copies", "written")
LEDGER = DATA / "minutes.csv"


def used() -> int:
    if not LEDGER.exists():
        return 0
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def jobs(config: Row) -> list[Row]:
    """The job matrix. Labels and kinds are restricted because the workflow prints them."""
    if config.get("status") != "exploratory":
        raise ValueError("Every request is exploratory")
    items = config["jobs"]
    if not isinstance(items, list) or len(items) > 4:
        raise ValueError("At most four jobs at once")
    if len({i["label"] for i in items}) != len(items):
        raise ValueError("Repeated label")
    for item in items:
        if set(item) != {"label", "kind", "minutes", "args"} or item["kind"] not in KINDS:
            raise ValueError("Unknown job field or kind")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", item["label"]):
            raise ValueError("Unsafe label")
        if type(item["minutes"]) is not int or not 5 <= item["minutes"] <= 60:
            raise ValueError("Invalid time limit")
    reserved = used() + OVERHEAD + sum(i["minutes"] for i in items)
    if items and reserved > LIMIT:
        raise ValueError(f"The request could use {reserved} of {LIMIT} minutes")
    return items


def main() -> None:
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the exploratory branch")
    items = jobs(read(REQUEST))
    matrix = [{k: i[k] for k in ("label", "kind", "minutes")} for i in items]
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(matrix)}\ncount={len(matrix)}\n")
    print("jobs", len(matrix), "minutes used before", used(), "reserved", sum(i["minutes"] for i in items))


if __name__ == "__main__":
    main()
