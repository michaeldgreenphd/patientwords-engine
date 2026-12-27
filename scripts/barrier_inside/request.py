"""Validate a barrier-inside run request and enforce the 1,140-minute usable budget."""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from . import BRANCH, BUDGET_USABLE, MINUTES, MODELS, REQUEST, Row, read

OVERHEAD = 2  # Plan job rounded up plus safety minute.
MOST_JOBS = 8
LONGEST = 240
KINDS = ("wave1", "split", "replies", "step3", "step35")


def used_minutes(ledger: Path = MINUTES) -> int:
    """Total minutes logged across all started study jobs."""
    if not ledger.exists():
        return 0
    with ledger.open(encoding="utf-8", newline="") as stream:
        return sum(int(row["minutes"]) for row in csv.DictReader(stream))


def validate_request(config: Row, ledger: Path = MINUTES) -> list[Row]:
    """Validate jobs in ``run_request.json`` and refuse anything over the usable budget."""
    if config.get("status") != "exploratory":
        raise ValueError("Every request must have status='exploratory'")
    items = config.get("jobs")
    if not isinstance(items, list) or len(items) > MOST_JOBS:
        raise ValueError("Expected a list of at most 8 jobs")
    labels = [j["label"] for j in items]
    if len(labels) != len(set(labels)):
        raise ValueError("Duplicate job label")
    for item in items:
        if set(item) - {"label", "kind", "model", "minutes", "args"}:
            raise ValueError(f"Unknown job field in {item}")
        if item["kind"] not in KINDS:
            raise ValueError(f"Unknown job kind {item['kind']!r}")
        if item["model"] not in MODELS:
            raise ValueError(f"Unknown model {item['model']!r}")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
            raise ValueError(f"Unsafe label {item['label']!r}")
        if type(item["minutes"]) is not int or not 3 <= item["minutes"] <= LONGEST:
            raise ValueError(f"Invalid minutes limit {item['minutes']!r}")
    reserved = used_minutes(ledger) + OVERHEAD + sum(j["minutes"] for j in items)
    if items and reserved > BUDGET_USABLE:
        raise ValueError(f"Request could use {reserved} > {BUDGET_USABLE} usable minutes")
    return items


def emit(output_path: Path) -> None:
    """Emit matrix JSON for GitHub Actions."""
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on branch gemini/barrier-inside")
    items = validate_request(read(REQUEST))
    matrix = [
        {"label": j["label"], "kind": j["kind"], "model": j["model"], "minutes": j["minutes"]}
        for j in items
    ]
    with output_path.open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(matrix)}\n")
        stream.write(f"count={len(matrix)}\n")
    print(f"jobs={len(matrix)} used_before={used_minutes()} reserved={sum(j['minutes'] for j in items)}")


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]))
