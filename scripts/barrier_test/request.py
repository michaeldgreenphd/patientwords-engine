"""Check a run request and the runner-minute budget before anything else starts."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import BRANCH, DATA, REQUEST, Row, read

LIMIT = 1500  # Owner amendment 2026-12-26, including prior work, failed jobs and PR checks.
KEPT = 60  # Held back for the checks that run when the draft pull request opens.
OVERHEAD = 2  # The plan job, rounded up, and one spare minute.
LONGEST = 240
PARTS = ("timing", "room", "main", "harmless", "rating")
LEDGER = DATA / "minutes.csv"


def used() -> int:
    """Minutes of every job that has started, as recorded in the ledger."""
    if not LEDGER.exists():
        return 0
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def job(config: Row) -> Row:
    """The one job of a request. Its label is restricted because the workflow prints it."""
    if config.get("status") != "exploratory" or len(config["jobs"]) != 1:
        raise ValueError("A request is exploratory and holds one job")
    item = config["jobs"][0]
    if set(item) != {"label", "kind", "minutes", "args"} or item["kind"] != "hosted":
        raise ValueError("Unknown job field or kind")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
        raise ValueError("Unsafe label")
    if type(item["minutes"]) is not int or not 5 <= item["minutes"] <= LONGEST:
        raise ValueError("Invalid time limit")
    args = item["args"]
    if set(args) - {"parts", "look"} or not (args.get("look") or args.get("parts")):
        raise ValueError("Unknown or missing arguments")
    for part in args.get("parts", []):
        if set(part) - {"part", "replies", "at_once", "block"} or part["part"] not in PARTS or not 1 <= part.get("at_once", 64) <= 160:
            raise ValueError("Unknown part or size")
        if part["part"] == "main":
            if type(part.get("block")) is not int or not 1 <= part["block"] <= len(read(DATA / "chosen.json")["blocks"]):
                raise ValueError("Choose a committed block")
        elif "block" in part:
            raise ValueError("Only main has blocks")
        if type(part.get("replies", 3)) is not int or part.get("replies", 3) != 3:
            raise ValueError("The full design requires three replies per sentence")
    reserved = used() + OVERHEAD + item["minutes"]
    if reserved > LIMIT - KEPT:
        raise ValueError(f"The request could use {reserved} of {LIMIT - KEPT} minutes")
    return item


def emit(path: Path) -> None:
    """Hand the label and the time limit to the workflow."""
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the study branch")
    item = job(read(REQUEST))
    with path.open("a", encoding="utf-8") as stream:
        stream.write(f"label={item['label']}\nminutes={json.dumps(item['minutes'])}\n")
    print("minutes used before", used(), "reserved", item["minutes"])


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]))
