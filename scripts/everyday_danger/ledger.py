"""Add the minutes of finished runs to the ledger. Every job that got a runner counts, rounded up, failures included."""

from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from datetime import datetime
from typing import Any

from .request import LEDGER, LIMIT, used

REPOSITORY = "repos/michaeldgreenphd/patientwords-engine"
FIELDS = ["run", "job", "label", "conclusion", "started", "ended", "minutes"]


def ask(path: str) -> Any:
    """One read of the GitHub interface."""
    return json.loads(subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout)


def moment(text: str) -> datetime:
    """A time as GitHub writes it."""
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def main(runs: list[str]) -> None:
    """Replace the rows of the given runs and print the total."""
    rows = []
    if LEDGER.exists():
        with LEDGER.open(encoding="utf-8", newline="") as stream:
            rows = [row for row in csv.DictReader(stream) if row["run"] not in runs]
    for run in runs:
        for job in ask(f"{REPOSITORY}/actions/runs/{run}/jobs?per_page=100")["jobs"]:
            if job["conclusion"] in (None, "skipped") or not job["started_at"]:
                continue
            spent = (moment(job["completed_at"]) - moment(job["started_at"])).total_seconds()
            waited = not job.get("runner_id") and not job["steps"]  # Cancelled while it stood in the queue: no runner, no minutes.
            rows.append(dict(run=run, job=job["id"], label=job["name"], conclusion=job["conclusion"],
                             started=job["started_at"], ended=job["completed_at"],
                             minutes=0 if waited else max(1, math.ceil(spent / 60))))
    with LEDGER.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("minutes used", used(), "of", LIMIT)


if __name__ == "__main__":
    main(sys.argv[1:])
