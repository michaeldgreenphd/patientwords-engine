"""Admit, run and collect one exploratory worker at a time against the remaining minutes."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.logits_eval import resolve_pinned_model

from .. import MODEL, Row
from ..emergency import COMMON
from ..emergency.screen import token_ids
from ..followups import CASES, SEEDS, TARGETS
from ..followups import runtime as prior
from ..lessons import FROZEN, inputs, read_rows, steer
from ..lessons.runtime import CHAT, run_hosted
from ..request import OVERHEAD, request
from . import ROOT, existing, generate, native, rank_score, record, replies, rule, subspace

BRANCH = "astra/cs221m-bridge"
TIMED = "50316352451"  # Unscored timing only. All four replies preceded the throughput timeout.
BUDGET = 151
LIMITS = {"timing": 20, "replies": 100, "rank": 45}
FIELDS = prior.FIELDS + replies.FIELDS


def fields(stage: str) -> list[str]:
    return prior.FIELDS if stage == "rank" else FIELDS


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
    if stage == "rank":
        if not existing("replies") and failed < 2:
            raise ValueError("Finish the reply test before the base model")
    elif failed >= 2:
        raise ValueError("Two unsuccessful reply workers")
    prior.check_inputs()
    rule()
    replies.questions()
    if stage == "rank":
        expected = list(SEEDS)
    else:
        expected = list(SEEDS[:1]) if stage == "timing" else replies.seeds(timing(), minutes)
    if config.get("seeds") != expected:
        raise ValueError("Wrong direction count for the measured speed")
    return [dict(label=f"cs-{stage}", ids=list(CASES), dtype="bfloat16")]


def measurements(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    stats["inputs_sha256"] = FROZEN
    chat = stage != "rank"
    if not chat:
        model.set_attn_implementation("eager")
        if (model.config._attn_implementation != "eager" or len(model.model.layers) != 26
                or model.config.num_attention_heads != 8):
            raise ValueError("Unexpected native configuration")
        stats["backend"] = "transformers-eager"
    terms = []
    term_model = model if chat else native.LastOnly(model)
    for row in steer.check_method(term_model, tokenizer, steer.check_order(), [], native=True):
        terms.append(row)
        yield {**prior.check_row(row), **dict.fromkeys(replies.FIELDS if chat else [], "")}
    steer.validate_check(terms)
    stats["method_passed"] = steer.passes(terms)
    if not stats["method_passed"]:
        return
    if not chat:
        ids = token_ids(tokenizer, inputs()["readout"]["tokens"])
        stats.update(token_ids=ids, seeds=list(SEEDS))
        yield from subspace.measure(model, tokenizer, ids, stats)
        return
    for reading in generate.measure(model, tokenizer, stats, request()["seeds"]):
        yield {**reading, **dict.fromkeys(prior.LABELS, "")}


def execute(stage: str, path: Path, stats: Row) -> None:
    stats["timeout"] = request()["timeout"]
    if stage == "rank":
        names = rank_score.variants()
        count = len(steer.check_order()) + len(TARGETS) * (len(names) + 1)
        run_hosted(stage, path, stats, MODEL, measurements, native_base=True, expected_rows=count,
                   checkpoint=lambda row: row["variant"] in ("check", names[-1]))
    else:
        run_hosted(stage, path, stats, CHAT, measurements)


def validate(stage: str, rows: list[Row], worker: Row, *, partial: bool = False) -> None:
    model, pin = resolve_pinned_model(MODEL if stage == "rank" else CHAT)
    if partial and (stage != "replies" or not record(worker["run"], "request")["partial"]):
        raise ValueError("Unrecognized partial worker")
    timing_only = stage == "timing" and worker["run"] == TIMED and len(rows) == 16
    if (stage not in LIMITS or not rows or worker["status"] != "exploratory" or worker["stage"] != stage
            or worker["rows"] != len(rows) or worker["revision"] != pin or worker["pinned"] != pin
            or worker["model"] != model or worker["dtype"] != "bfloat16" or worker["inputs_sha256"] != FROZEN
            or worker["outcome"] != ("failure" if timing_only or partial else "success")
            or worker.get("stopped_for_upload")
            or not str(worker["run"]).isdigit() or not re.fullmatch("[0-9a-f]{40}", worker["commit"])
            or any(set(r) != set(fields(stage)) or any(r[k] != worker[k] for k in COMMON[:6]) for r in rows)):
        raise ValueError("Unmatched observations or worker")
    term = prior.checks(rows)
    body = rows[len(term):]
    allowed = steer.passes(term)
    if allowed != worker["method_passed"] or allowed != bool(body):
        raise ValueError("Term check did not authorize these measurements")
    if allowed and stage == "rank":
        if worker["backend"] != "transformers-eager":
            raise ValueError("Wrong base model backend")
        subspace.check(worker)
        variants = ["base", *rank_score.variants()]
        order = [(c, a, v) for c, a in TARGETS for v in variants]
        prior.validate_predictions(body, worker, order)
    elif allowed:
        if stage == "replies" and worker["seeds"] != replies.seeds(timing(), worker["timeout"]):
            raise ValueError("Unplanned random directions")
        replies.check_rows(stage, body, worker, partial=partial)


def finish(stats: Row, rows: list[Row]) -> None:
    prior.collect_worker(stats, rows, ROOT, fields(stats["stage"]), validate)
