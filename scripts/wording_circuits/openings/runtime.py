"""Admit a single exploratory request at a time and preserve all workers independently."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from .. import REQUEST, Row
from ..emergency import sync, table
from ..followups.runtime import check_inputs
from ..rules import groups
from ..worker import save
from . import ROOT, audit, design, generate, raw_path, record, validate

BRANCH = "astra/cs221m-replies"


def authorize(config: Row, now: datetime) -> None:
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Only the first attempt on the exploratory reply branch is authorized")


def work(config: Row) -> list[Row]:
    check_inputs()
    history = audit.check_index()
    expected = history.next_request()
    if config != expected or any(type(config[k]) is not type(v) for k, v in expected.items()):
        raise ValueError("Different split, budget, timing choice or worker request")
    for label in expected["workers"]:
        design.order(label, config["seeds"])
    return design.items(expected)


def execute(stage: str, path: Path, stats: Row) -> None:
    try:
        generate.execute(stage, path, stats)
    except ValueError:
        stats["invalid_check"] = True
        raise


def finish(stats: Row, rows: list[Row]) -> None:
    """Keep completed and incomplete workers distinct. Do not score them in the collector."""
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
        if worker.get("stopped_for_upload") and label not in stats["failed"]:
            stats["failed"].append(label)
        if label not in stats["failed"] and worker.get("method_passed"):
            validate.check(stats, worker, part)
        path = raw_path(run, label)
        if path.exists():
            raise ValueError("Cannot overwrite an archived worker")
        if part:
            sync(path, table(generate.FIELDS, part), False)
    stats.update(rows=len(rows), counts=counts, partial=bool(stats["missing"] or stats["failed"]))
    save(ROOT / "status" / f"{run}-request.json", stats)
    save(REQUEST, dict(status="exploratory", stage="park", case_ids=[], timeout=5,
                       minutes_before=stats["minutes_before"],
                       note=f"Offline after exploratory run {run}. See {ROOT.name}/jobs.csv for total usage."))
    print("Saved exploratory rows by worker", counts, flush=True)
