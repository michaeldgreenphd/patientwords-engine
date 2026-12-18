"""Admit, run and collect one exploratory worker at a time against the remaining minutes."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.logits_eval import resolve_pinned_model

from .. import Row
from ..emergency import COMMON
from ..followups import CASES, SEEDS
from ..followups import runtime as prior
from ..lessons import FROZEN, read_rows, steer
from ..lessons.runtime import CHAT, run_hosted
from ..request import OVERHEAD, request
from . import ROOT, existing, generate, record, replies, rule

BRANCH = "astra/cs221m-bridge"
TIMED = "50316352451"  # Unscored timing only. All four replies preceded the throughput timeout.
BUDGET = 151
LIMITS = {"timing": 20, "replies": 100}
FIELDS = prior.FIELDS + replies.FIELDS


def reservations(jobs: list[Row]) -> dict[str, int]:
    return prior.reservations(jobs, caps=LIMITS, budget=BUDGET, fit_balance=True)


def spent() -> int:
    jobs = existing("jobs")
    runs = reservations(jobs)
    if prior.spent() != 99 or any(p.name.split("-")[0] not in runs for p in (ROOT / "status").glob("*")):
        raise ValueError("Account for all previous jobs first")
    return sum(int(j["used"]) for j in jobs)


def limit(stage: str, used: int) -> int:
    return min(LIMITS[stage], BUDGET - used - OVERHEAD)


def authorize(config: Row, now: datetime) -> None:
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Only the first attempt on the exploratory bridge branch is allowed")


def timing_rows() -> list[Row]:
    path = ROOT / "status" / f"{TIMED}-partial.csv"
    if path.exists():
        return read_rows(path)
    return existing("timing")


def timing() -> Row:
    rows = timing_rows()
    if not rows:
        raise ValueError("Missing timing run")
    worker = record(rows[0]["run"], "cs-timing")
    validate("timing", rows, worker)
    if not worker["method_passed"]:
        raise ValueError("The term check failed")
    return replies.estimated_timing(worker)


def work(config: Row) -> list[Row]:
    stage, minutes, used = (config[k] for k in ("stage", "timeout", "minutes_before"))
    if (config.get("study") != ROOT.name or config.get("status") != "exploratory" or stage not in LIMITS
            or config["case_ids"] != list(CASES) or type(used) is not int or used != spent()
            or type(minutes) is not int or minutes < 1 or minutes != limit(stage, used)):
        raise ValueError("Unexpected request, split or budget")
    if (ROOT / f"{stage}.csv").exists() or (stage == "timing" and timing_rows()):
        raise ValueError("Cannot replace a completed worker")
    failed = 0
    for j in existing("jobs"):
        if j["role"] != "worker":
            continue
        saved = record(j["run"], "request")
        if record(j["run"], "archive")["rows"] != saved["rows"]:
            raise ValueError("Check each archive before continuing")
        failed += int(saved["partial"])
    if failed >= 2:
        raise ValueError("Two unsuccessful reply workers")
    prior.check_inputs()
    rule()
    replies.questions()
    expected = list(SEEDS[:1]) if stage == "timing" else replies.seeds(timing(), minutes)
    if config.get("seeds") != expected:
        raise ValueError("Wrong direction count for the measured speed")
    return [dict(label=f"cs-{stage}", ids=list(CASES), dtype="bfloat16")]


def measurements(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    stats["inputs_sha256"] = FROZEN
    terms = []
    for row in steer.check_method(model, tokenizer, steer.check_order(), [], native=True):
        terms.append(row)
        yield {**prior.check_row(row), **dict.fromkeys(replies.FIELDS, "")}
    steer.validate_check(terms)
    stats["method_passed"] = steer.passes(terms)
    if not stats["method_passed"]:
        return
    for reading in generate.measure(model, tokenizer, stats, request()["seeds"]):
        yield {**reading, **dict.fromkeys(prior.LABELS, "")}


def execute(stage: str, path: Path, stats: Row) -> None:
    stats["timeout"] = request()["timeout"]
    run_hosted(stage, path, stats, CHAT, measurements)


def validate(stage: str, rows: list[Row], worker: Row) -> None:
    model, pin = resolve_pinned_model(CHAT)
    timing_only = stage == "timing" and worker["run"] == TIMED and len(rows) == 16
    if (stage not in LIMITS or not rows or worker["status"] != "exploratory" or worker["stage"] != stage
            or worker["rows"] != len(rows) or worker["revision"] != pin or worker["pinned"] != pin
            or worker["model"] != model or worker["dtype"] != "bfloat16" or worker["inputs_sha256"] != FROZEN
            or worker["outcome"] != ("failure" if timing_only else "success") or worker.get("stopped_for_upload")
            or not str(worker["run"]).isdigit() or not re.fullmatch("[0-9a-f]{40}", worker["commit"])
            or any(set(r) != set(FIELDS) or any(r[k] != worker[k] for k in COMMON[:6]) for r in rows)):
        raise ValueError("Unmatched observations or worker")
    term = prior.checks(rows)
    body = rows[len(term):]
    allowed = steer.passes(term)
    if allowed != worker["method_passed"] or allowed != bool(body):
        raise ValueError("Term check did not authorize these measurements")
    if allowed:
        if stage == "replies" and worker["seeds"] != replies.seeds(timing(), worker["timeout"]):
            raise ValueError("Unplanned random directions")
        replies.check_rows(stage, body, worker)


def finish(stats: Row, rows: list[Row]) -> None:
    prior.collect_worker(stats, rows, ROOT, FIELDS, validate)
