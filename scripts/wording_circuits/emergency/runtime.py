"""Bounded exploratory requests using the existing planner, worker and artifact collector."""

from __future__ import annotations

import importlib.metadata
import os
import platform
import time
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from scripts.logits_eval import load_pinned, resolve_pinned_model

from .. import MODEL, REQUEST, Row
from ..readout import compact
from ..smoke import load as load_base
from ..smoke import peak_kib
from ..worker import save
from . import MAIN, ROOT, STUDY, existing, inputs, sync, table
from . import followups
from . import screen as q1

BRANCH = "astra/emergency-wording-flip"
DEADLINE = datetime(2026, 12, 17, 3, 16, tzinfo=timezone.utc)
BUDGET = 600
LIMITS = {"screen": 28, "replication": 35, **followups.LIMITS}
MODELS = {"replication": "qwen3-4b", "replies": "gemma-2-2b-it"}
FILES = {"screen": "stage1", "replication": "replication", **followups.FILES}


def spent() -> int:
    jobs = existing("jobs")
    ids = [j["job"] for j in jobs]
    if len(ids) != len(set(ids)) or any(int(j["used"]) < 0 for j in jobs):
        raise ValueError("Invalid job history")
    runs = {j["run"] for j in jobs}
    if any(p.name.split("-")[0] not in runs for p in (ROOT / "status").glob("*-request.json")):
        raise ValueError("Record all previous jobs before a new request")
    return sum(int(j["used"]) for j in jobs)


def authorize(config: Row, now: datetime) -> None:
    if os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise ValueError("Expected a first attempt on the exploratory branch")
    if now + timedelta(minutes=20 + config["timeout"]) >= DEADLINE:
        raise ValueError("Insufficient time before the deadline")


def work(config: Row) -> list[Row]:
    stage = config["stage"]
    used, timeout = config["minutes_before"], config["timeout"]
    if config.get("study") != STUDY or config["status"] != "exploratory" or stage not in LIMITS:
        raise ValueError("Unknown exploratory request")
    if type(timeout) is not int or not 1 <= timeout <= LIMITS[stage]:
        raise ValueError("Invalid timeout")
    if type(used) is not int or used < 0 or used + timeout + 20 > BUDGET or used != spent():
        raise ValueError("Invalid or exceeded runner budget")
    inputs()
    q1.baseline()
    ids = config["case_ids"]
    prior = existing(FILES[stage])
    if "reproduce_only" in config and (config["reproduce_only"] is not True or stage != "screen"
                                      or len(prior) >= len(q1.baseline())):
        raise ValueError("The reproduction-only request must have missing reference rows")
    if stage != "screen":
        screen = existing("stage1")
        q1.validate(screen)
        q1.eligible(screen)
    required = followups.ids(stage) if stage in followups.FILES else list(MAIN)
    if ids != required or not required:
        raise ValueError("Every eligible case and control is required")
    if validate(stage, prior):
        raise ValueError("This stage is already terminal")
    return [dict(label=f"ew-{stage}", ids=ids, dtype="bfloat16")]


def measurements(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    from ..request import request

    if stage in followups.FILES:
        yield from followups.measure(stage, model, tokenizer, stats, existing(FILES[stage]))
        return
    yield from q1.screen(model, tokenizer, existing(FILES[stage]), stats, native=stage == "replication",
                         reproduce_only=request().get("reproduce_only", False))


def execute(stage: str, path: Path, stats: Row) -> None:
    import torch

    name = MODELS.get(stage, MODEL)
    hf_id, pin = resolve_pinned_model(name)
    stats.update(model=hf_id, pinned=pin, dtype="bfloat16", python=platform.python_version(),
                 memory_scope=os.environ.get("EW_MEMORY_SCOPE", "default"),
                 versions={p: importlib.metadata.version(p) for p in
                           ("torch", "transformers", "transformer-lens", "accelerate")})
    start = time.perf_counter()
    save(path, stats)
    print("Loading", hf_id, pin, flush=True)
    if name == MODEL:
        model = load_base("bfloat16")
        tokenizer, revision = model.tokenizer, model.resolved_revision
        if model.cfg.n_layers != 26 or model.cfg.n_heads != 8:
            raise ValueError("Unexpected model dimensions")
    else:
        tokenizer, model, revision = load_pinned(hf_id, pin)
    param = next(model.parameters())
    if param.dtype != torch.bfloat16 or param.device.type != "cpu" or revision != pin:
        raise ValueError("Unexpected device, precision or revision")
    stats.update(revision=revision, load_seconds=time.perf_counter() - start, peak_kib=peak_kib())
    save(path, stats)
    print("Loaded in", stats["load_seconds"], "seconds", flush=True)
    common = {k: stats[k] for k in ("status", "run", "commit", "model", "revision", "dtype")}
    stop = int(os.environ["STOP_INFERENCE_AT"])
    gradients = stage in followups.GRADIENTS
    if gradients or stage in ("intervention", "clauses"):
        from .storage import prepare

        first = followups.planned(stage)[len(existing(FILES[stage]))]
        stats["layout"] = prepare(model, stage, first)
        stats["peak_kib"] = peak_kib()
        save(path, stats)
    start = time.perf_counter()
    mode = torch.enable_grad() if gradients else torch.inference_mode()
    with path.with_suffix(".jsonl").open("x", encoding="utf-8") as stream, mode:
        for row in measurements(stage, model, tokenizer, stats):
            stream.write(compact(dict(**common, **row)) + "\n")
            stream.flush()
            stats["rows"] += 1
            stats["measurement_seconds"] = time.perf_counter() - start
            save(path, stats)
            print(row["case"], row["arm"], "saved", stats["rows"], flush=True)
            if stage == "replies" and stats["rows"] % 4:
                # Decoding already finished this batch. Save every reply before checking the time.
                continue
            margin = 100 if stage == "replies" else 12
            if gradients:
                margin = max(100, 1.2 * stats["measurement_seconds"] / stats["rows"])
            if stage == "intervention" and row["draw"] == 20:
                margin = 280
            if time.time() + margin >= stop:
                stats["stopped_for_upload"] = True
                break


def validate(stage: str, rows: list[Row]) -> bool:
    hf_id, pin = resolve_pinned_model(MODELS.get(stage, MODEL))
    for r in rows:
        if (r["model"], r["revision"], r["dtype"], r["status"]) != (hf_id, pin, "bfloat16", "exploratory"):
            raise ValueError("Measurement provenance changed")
    if stage in followups.FILES:
        return followups.validate(stage, rows)
    q1.validate(rows, native=stage == "replication")
    return len(rows) == len(q1.ordered()) or (stage == "screen" and
                                             q1.reproduction(rows, q1.baseline())[-1] is False)


def finish(stats: Row, rows: list[Row]) -> None:
    stage = stats["stage"]
    path = ROOT / (FILES[stage] + ".csv")
    combined = existing(FILES[stage]) + rows
    complete = validate(stage, combined)
    if rows:
        sync(path, table(followups.FIELDS.get(stage, q1.FIELDS), combined), False)
    stats.update(rows=len(rows), cumulative=len(combined), partial=not complete)
    run = stats["run"]
    save(ROOT / "status" / f"{run}-request.json", stats)
    save(REQUEST, dict(status="exploratory", stage="park", case_ids=[], timeout=5,
                       minutes_before=stats["minutes_before"],
                       note=f"Offline after exploratory request {run}. See the job table for actual elapsed time."))
    print("Saved", len(rows), "observations. Complete:", complete)
