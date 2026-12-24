"""Check a run request before any model is loaded, and print the job matrix."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from . import BRANCH, ENVIRONMENTS, REQUEST

SUITES = ("paper", "concept", "patch")
MOST_JOBS = 40
LONGEST = 330


def matrix(config: dict[str, Any]) -> list[dict[str, Any]]:
    if config.get("status") != "exploratory":
        raise ValueError("Every request is exploratory")
    jobs = config["jobs"]
    if len(jobs) > MOST_JOBS:
        raise ValueError(f"At most {MOST_JOBS} jobs")
    names = [(j["env"], j["label"]) for j in jobs]
    if len(names) != len(set(names)):
        raise ValueError("Repeated job")
    out = []
    for job in jobs:
        if set(job) != {"suite", "env", "label", "kind", "minutes", "args"}:
            raise ValueError(f"Unknown or missing field in {job}")
        if job["suite"] not in SUITES or job["env"] not in ENVIRONMENTS:
            raise ValueError(f"Unknown suite or environment in {job}")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", job["label"]) or not re.fullmatch(r"[a-z-]{4,20}", job["kind"]):
            raise ValueError("Unsafe label or kind")
        if type(job["minutes"]) is not int or not 5 <= job["minutes"] <= LONGEST:
            raise ValueError("Invalid time limit")
        python, pins = ENVIRONMENTS[job["env"]]
        out.append(dict({k: job[k] for k in ("suite", "env", "label", "kind", "minutes")}, python=python, pins=pins))
    return out


if __name__ == "__main__":
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise SystemExit("Expected a first attempt on the exploratory branch")
    rows = matrix(json.loads(REQUEST.read_text(encoding="utf-8")))
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(rows)}\ncount={len(rows)}\n")
    print(len(rows), "jobs,", sum(r["minutes"] for r in rows), "minutes reserved")
