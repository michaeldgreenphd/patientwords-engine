"""Validate the exploratory matrix locally and again before starting the hosted jobs."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from scripts.wording_examples.minutes import load

from . import BRANCH, CHAT, DATA, LEDGER, LOCK, MODELS, REQUEST, Row, check_pins, read, write

BUDGET, PLAN_MINUTES, PR_RESERVE = 3000, 4, 220
KINDS = ("calibrate", "edits", "replies", "read", "local-write", "verbalize")


def used() -> int:
    rows = load(LEDGER)
    if not LEDGER.is_file() or len({(r["run"], r["job"]) for r in rows}) != len(rows):
        raise ValueError("Ledger missing or duplicated")
    if any(int(r["minutes"]) < 1 for r in rows):
        raise ValueError("Invalid minutes")
    return sum(int(r["minutes"]) for r in rows)


def matrix(config: Row, spent: int) -> list[Row]:
    if set(config) != {"status", "request", "jobs"} or config["status"] != "exploratory":
        raise ValueError("Expected an exploratory request")
    if not re.fullmatch(r"[a-z0-9-]{1,40}", config["request"]):
        raise ValueError("Invalid request ID")
    jobs = config["jobs"]
    if not isinstance(jobs, list) or len(jobs) > 8:
        raise ValueError("At most eight jobs per request")
    result: list[Row] = []
    for job in jobs:
        if set(job) != {"label", "kind", "model", "minutes", "group", "items"}:
            raise ValueError("Unexpected job schema")
        label, kind, model, minutes = (job[k] for k in ("label", "kind", "model", "minutes"))
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,39}", label) or any(r["label"] == label for r in result):
            raise ValueError("Unsafe or repeated label")
        if type(minutes) is not int or not 5 <= minutes <= 290:
            raise ValueError("Invalid job minutes")
        if kind not in KINDS or model not in MODELS:
            raise ValueError("Unapproved job or model")
        if (kind == "replies" and model != CHAT) or (kind == "read" and model == MODELS[0]):
            raise ValueError("Wrong model for task")
        items = job["items"]
        if not isinstance(items, list) or any(not isinstance(s, str) or not re.fullmatch(
                r"[A-Za-z0-9_-]{1,60}", s) for s in items) or len(items) != len(set(items)):
            raise ValueError("Bad task IDs")
        if kind == "calibrate":
            if items or job["group"] != "calibration":
                raise ValueError("Calibration takes only the 12 fixed prompts")
        elif kind == "local-write":
            n = len(read(DATA / "calibration.json")["prompts"])
            if job["group"] != "calibration" or not items or set(items) - {f"{i+1:02d}" for i in range(n)}:
                raise ValueError("Expected known calibration prompt IDs")
        elif kind == "verbalize":
            from .verbalize import protocol

            spec = protocol()
            if (model != spec["base"] or job["group"] != "examples" or not items
                    or set(items) - set(spec["tasks"])):
                raise ValueError("Expected one of the four original Qwen states")
        elif job["group"] not in ("examples", "wordings") or not items:
            raise ValueError("Missing group or task list")
        result.append(dict(label=label, minutes=minutes))
    if any(j["kind"] == "calibrate" for j in jobs) and any(j["kind"] != "calibrate" for j in jobs):
        raise ValueError("Calibration must finish and be frozen first")
    # Even the final empty request runs the plan job, with the same PR checks still to come.
    if spent < 0 or spent + PLAN_MINUTES + sum(j["minutes"] for j in jobs) + PR_RESERVE > BUDGET:
        raise ValueError("Runner budget including PR reserve exceeded")
    return result


def check_tasks(jobs: list[Row]) -> None:
    """Reject invalid or duplicated work before installing or loading any model."""
    from .inputs import items
    from .readers import blind, indices
    from .replies import cells

    seen = set()
    for job in jobs:
        group, kind = job["group"], job["kind"]
        keys = job["items"]
        if kind == "read":
            data = read(blind(group))
            keys = indices(keys, len(data["texts"]))
        elif kind == "calibrate":
            keys = [group]
        elif kind in ("edits", "replies"):
            cases = items(group)
            available = set(cases if kind == "edits" else cells(cases).values())
            if set(keys) - available:
                raise ValueError("Unexpected task ID")
        for key in keys:
            task = job["model"], group, kind, key
            if task in seen:
                raise ValueError("Repeated task across jobs")
            seen.add(task)


def validate(config: Row) -> list[Row]:
    check_pins()
    jobs = matrix(config, used())
    if any(job["kind"] == "verbalize" for job in config["jobs"]):
        if any(not (DATA / f"stage{i}.csv").is_file() for i in range(4)):
            raise ValueError("The exploratory supplement requires all four stages")
    if jobs and config["jobs"][0]["kind"] != "calibrate":
        from .calibration import checked_lock

        checked_lock()
    elif jobs and LOCK.exists():
        raise ValueError("Calibration is already frozen")
    check_tasks(config["jobs"])
    return jobs


def main() -> None:
    if len(sys.argv) > 1:
        if len(sys.argv) != 3 or sys.argv[1] != "prepare":
            raise SystemExit("Usage: python -m scripts.concept_test.request prepare JOBS.json")
        config = read(Path(sys.argv[2]))
        jobs = validate(config)
        write(REQUEST, config, indent=2)
    else:
        if os.environ["GITHUB_REF_NAME"] != BRANCH or os.environ["GITHUB_RUN_ATTEMPT"] != "1":
            raise ValueError("Expected a first attempt on the exploratory branch")
        jobs = validate(read(REQUEST))
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as f:
            f.write(f"count={len(jobs)}\nmatrix={json.dumps(jobs)}\n")
    print("Prior minutes", used(), "requested", PLAN_MINUTES + sum(r["minutes"] for r in jobs),
          "PR reserve", PR_RESERVE)


if __name__ == "__main__":
    main()
