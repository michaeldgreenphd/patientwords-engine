"""Add the runner minutes of finished runs to this check's own ledger, with the lead branch's counting rule.

    python -m scripts.independent_check.build.minutes RUN [RUN ...]
"""

from __future__ import annotations

import json
import subprocess
import sys

from scripts.wording_examples.minutes import load, merge, rows_of, save

from .request import LEDGER

if __name__ == "__main__":
    rows = load(LEDGER)
    for run in sys.argv[1:]:
        path = f"repos/michaeldgreenphd/patientwords-engine/actions/runs/{run}/jobs?per_page=100"
        rows = merge(rows, rows_of(run, json.loads(subprocess.check_output(["gh", "api", path], text=True))["jobs"]))
    print("minutes used", save(rows, LEDGER))
