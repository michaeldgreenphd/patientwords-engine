"""Add the runner minutes of finished runs to the ledger. Every job counts, also a failed one, rounded up to a full minute.

    python -m scripts.barrier_next_step.minutes RUN [RUN ...]
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from datetime import datetime

from . import Row
from .request import LEDGER

FIELDS = ["run", "job", "conclusion", "started", "minutes"]


def rows_of(run: str, jobs: list[Row]) -> list[Row]:
    out = []
    for job in jobs:
        if job["status"] != "completed":
            raise SystemExit(f"Run {run} still has unfinished jobs")
        if job["conclusion"] == "skipped":
            continue
        begin, end = (datetime.fromisoformat(job[k].replace("Z", "+00:00")) for k in ("started_at", "completed_at"))
        out.append(dict(run=run, job=job["name"], conclusion=job["conclusion"], started=job["started_at"],
                        minutes=max(1, math.ceil((end - begin).total_seconds() / 60))))
    return out


def main(runs: list[str]) -> int:
    rows: list[Row] = []
    if LEDGER.exists():
        with LEDGER.open(encoding="utf-8", newline="") as stream:
            rows = [dict(r) for r in csv.DictReader(stream)]
    for run in runs:
        path = f"repos/michaeldgreenphd/patientwords-engine/actions/runs/{run}/jobs?per_page=100"
        fresh = rows_of(run, json.loads(subprocess.check_output(["gh", "api", path], text=True))["jobs"])
        rows = [r for r in rows if r["run"] != run] + fresh
    with LEDGER.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return sum(int(r["minutes"]) for r in rows)


if __name__ == "__main__":
    print("minutes used", main(sys.argv[1:]))
