"""Add the runner minutes of finished runs to the ledger. Every job counts, also a failed one.

GitHub bills a job by its length rounded up to a full minute; standard runners are
free for this public repository, and the project owner set a ceiling on the total.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
from datetime import datetime
from pathlib import Path

from . import DATA, Row

LEDGER = DATA / "minutes.csv"
FIELDS = ["run", "job", "conclusion", "started", "minutes"]


def rows_of(run: str, jobs: list[Row]) -> list[Row]:
    out = []
    for job in jobs:
        if job["status"] != "completed":
            raise SystemExit(f"Run {run} still has unfinished jobs")
        if job["conclusion"] == "skipped":
            continue
        begin, end = (datetime.fromisoformat(job[k].replace("Z", "+00:00")) for k in ("started_at", "completed_at"))
        minutes = max(1, math.ceil((end - begin).total_seconds() / 60))
        out.append(dict(run=run, job=job["name"], conclusion=job["conclusion"], started=job["started_at"], minutes=minutes))
    return out


def merge(old: list[Row], new: list[Row]) -> list[Row]:
    fresh = {r["run"] for r in new}
    return [r for r in old if r["run"] not in fresh] + new


def load(path: Path = LEDGER) -> list[Row]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return [dict(r) for r in csv.DictReader(stream)]


def save(rows: list[Row], path: Path = LEDGER) -> int:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return sum(int(r["minutes"]) for r in rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*")
    rows = load()
    for run in parser.parse_args().runs:
        path = f"repos/michaeldgreenphd/patientwords-engine/actions/runs/{run}/jobs?per_page=100"
        rows = merge(rows, rows_of(run, json.loads(subprocess.check_output(["gh", "api", path], text=True))["jobs"]))
    print("minutes used", save(rows))
