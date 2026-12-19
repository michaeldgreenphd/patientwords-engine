"""Admit the frozen exploratory request and archive each worker separately before any scoring."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from .. import REQUEST, Row
from ..emergency import sync, table
from ..followups.runtime import check_inputs
from ..rules import groups
from ..worker import save
from . import BRANCH, ROOT, STAGES, STATUS, audit, design, generate, record, validate


def authorize(config: Row, now: datetime) -> None:
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Only the first attempt on the weekend branch is authorized")


def work(config: Row) -> list[Row]:
    check_inputs()
    stage = config["stage"]
    h = audit.history()
    expected = h.request(stage)
    if (config != expected or any(type(config[k]) is not type(v) for k, v in expected.items())
            or (ROOT / f"result_{stage}.json").exists()
            or any(not (ROOT / f"result_{s}.json").is_file() for s in STAGES[:STAGES.index(stage)])):
        raise ValueError("Wrong stage order, plan, manifest, timeout, balance or prior result")
    return design.items(expected)


def execute(stage: str, path: Path, stats: Row) -> None:
    generate.execute(stage, path, stats)


def finish(stats: Row, rows: list[Row]) -> None:
    run = stats["run"]
    by_worker = groups(rows, "worker")
    if not set(by_worker) <= set(stats["workers"]) - set(stats["missing"]):
        raise ValueError("Unexpected reply worker")
    counts = {}
    for label in stats["workers"]:
        part = by_worker.get(label, [])
        counts[label] = len(part)
        if label in stats["missing"]:
            continue
        worker = record(run, label)
        if (worker.get("stopped_for_upload") or worker.get("invalid_check") or worker.get("method_passed") is False):
            if label not in stats["failed"]:
                stats["failed"].append(label)
        if label not in stats["failed"]:
            saved = [{k: "" if v is None else str(v) for k, v in r.items()} for r in part]
            validate.check(stats, worker, saved)
        path = STATUS / f"{run}-{label}.csv"
        if path.exists():
            raise ValueError("Cannot overwrite a worker")
        if part:
            sync(path, table(generate.FIELDS, part), False)
    stats.update(rows=len(rows), counts=counts, partial=bool(stats["missing"] or stats["failed"]))
    save(STATUS / f"{run}-request.json", stats)
    save(REQUEST, dict(status="exploratory", stage="park", case_ids=[], timeout=5,
                       minutes_before=stats["minutes_before"],
                       note=f"Offline after exploratory run {run}. See {ROOT.name}/jobs.csv for total usage."))
    print("Saved exploratory workers", counts, flush=True)
