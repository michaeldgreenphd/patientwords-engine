"""Register exploratory stages with the existing planner, per-row worker and collector."""

from __future__ import annotations

import importlib.metadata
import os
import platform
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime
from math import ceil
from pathlib import Path
from typing import Any

from scripts.logits_eval import load_pinned, resolve_pinned_model

from .. import MODEL, REQUEST, Row
from ..emergency import COMMON, sync, table
from ..readout import compact
from ..request import OVERHEAD
from ..smoke import load as load_base
from ..smoke import peak_kib
from ..worker import save
from . import ROOT, STUDY, calibration, dialogue, dictionary, exchange, inputs, load, probes, scope, steer

BRANCH = "astra/cs221m-lessons"
BUDGET = 600
CHAT = "gemma-2-2b-it"


@dataclass(frozen=True)
class Stage:
    minutes: int
    fields: list[str]
    keys: tuple[str, ...]
    ordered: Callable[[], list[tuple[str, ...]]]
    check: Callable[[list[Row]], None]
    model: str = MODEL


PAIR = ("case", "arm")
STAGES = {
    "scope_check": Stage(65, scope.CHECK, PAIR, calibration.ordered, scope.check_calibration),
    "scope_fit": Stage(50, scope.FIELDS, PAIR, scope.ordered, scope.validate),
    "steer_check": Stage(40, steer.CHECK, PAIR, steer.check_order, steer.validate_check),
    "steer": Stage(100, steer.FIELDS, steer.KEYS, steer.ordered, steer.validate),
    "exchange": Stage(150, exchange.FIELDS, exchange.KEYS, exchange.planned, exchange.validate),
    "base_check": Stage(55, calibration.FIELDS, PAIR, calibration.ordered, calibration.check),
    "probe_check": Stage(35, probes.FIELDS, probes.KEYS, lambda: probes.ordered(True), probes.validate),
    "probe": Stage(35, probes.FIELDS, probes.KEYS, lambda: probes.ordered(False), probes.validate),
    "it_check": Stage(40, calibration.FIELDS, PAIR, calibration.ordered, calibration.check, CHAT),
    "restate": Stage(110, dialogue.FIELDS, (*PAIR, "instruction"), lambda: list(dialogue.questions()),
                     dialogue.check, CHAT),
}


def existing(name: str) -> list[Row]:
    return load(name) if (ROOT / f"{name}.csv").is_file() else []


def elapsed(start: str, end: str) -> int:
    stamps = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (start, end)]
    return ceil((stamps[1] - stamps[0]).total_seconds() / 60)


def spent() -> int:
    rows = existing("jobs")
    if (len({j["job"] for j in rows}) != len(rows)
            or any(j["status"] != "exploratory" or int(j["used"]) < 0 or
                   elapsed(j["started"], j["finished"]) != int(j["used"]) for j in rows)):
        raise ValueError("Invalid job ledger")
    registered = {j["run"] for j in rows}
    if any(p.name.split("-")[0] not in registered for p in (ROOT / "status").glob("*.json")):
        raise ValueError("Record the previous jobs first")
    return sum(int(j["used"]) for j in rows)


def authorize(config: Row, now: datetime) -> None:
    if os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise ValueError("Only the first attempt on the exploratory lessons branch is allowed")


def validate(stage: str, rows: list[Row]) -> bool:
    spec = STAGES[stage]
    model, revision = resolve_pinned_model(spec.model)
    for row in rows:
        if (set(row) != set(COMMON + spec.fields) or row["model"] != model or row["revision"] != revision
                or row["dtype"] != "bfloat16" or row["status"] != "exploratory"
                or not str(row["run"]).isdigit() or len(row["commit"]) != 40):
            raise ValueError("Measurement provenance or schema mismatch")
    expected = spec.ordered()
    actual = [tuple(str(row[k]) for k in spec.keys) for row in rows]
    if len(expected) != len(set(expected)) or actual != expected[:len(actual)]:
        raise ValueError("Measurements must follow the fixed order without duplicates")
    spec.check(rows)
    if stage == "scope_fit" and rows:
        scope.metadata(existing("scope_check") + rows)
    if stage == "steer" and rows:
        layer, _ = exchange.choose(existing("exchange"))
        if any(int(r["layer"]) != layer for r in rows):
            raise ValueError("Direction at an unplanned layer")
    return len(rows) == len(expected)


def prerequisite(stage: str) -> None:
    if STAGES[stage].model == MODEL and stage != "base_check":
        prior = existing("base_check")
        if not validate("base_check", prior) or not calibration.passes(prior):
            raise ValueError("The base model must recover D15 first")
    if stage == "scope_fit":
        prior = existing("scope_check")
        if not validate("scope_check", prior) or not calibration.passes(prior, dictionary.LAYER):
            raise ValueError("Rebuilt donors must pass on D15")
    if stage in ("steer_check", "steer"):
        grid = existing("exchange")
        validate("exchange", grid)
        exchange.choose(grid)
    if stage == "steer":
        prior = existing("steer_check")
        if not validate("steer_check", prior) or not steer.passes(prior):
            raise ValueError("The fitted direction must recover held-out D15 examples")
    if stage == "probe":
        prior = existing("probe_check")
        if not validate("probe_check", prior) or not probes.passes(prior):
            raise ValueError("The probe must pass on held-out D15 frames")
    if stage == "restate":
        prior = existing("it_check")
        if not validate("it_check", prior) or not calibration.passes(prior):
            raise ValueError("The method must pass on D15 before new replies")
        dialogue.check_rule()


def work(config: Row) -> list[Row]:
    stage, used, minutes = (config[k] for k in ("stage", "minutes_before", "timeout"))
    if config.get("study") != STUDY or config.get("status") != "exploratory" or stage not in STAGES:
        raise ValueError("Unknown exploratory stage")
    spec = STAGES[stage]
    if type(minutes) is not int or not 1 <= minutes <= spec.minutes:
        raise ValueError("Invalid timeout")
    if type(used) is not int or used < 0 or used + minutes + OVERHEAD > BUDGET or used != spent():
        raise ValueError("Invalid or exceeded runner budget")
    if len({j["run"] for j in existing("jobs") if j["stage"] == stage}) >= 3:
        raise ValueError("Stage has used all attempts")
    inputs()
    required = list(dict.fromkeys(t[0] for t in spec.ordered()))
    if not required or config["case_ids"] != required:
        raise ValueError("Every planned case and control is required")
    prerequisite(stage)
    if validate(stage, existing(stage)):
        raise ValueError("This measurement is complete")
    return [dict(label=f"cs-{stage}", ids=required, dtype="bfloat16")]


def measurements(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    remaining = STAGES[stage].ordered()[len(existing(stage)):]
    if stage in ("it_check", "base_check"):
        yield from calibration.measure(model, tokenizer, remaining, stage == "it_check")
    elif stage in ("probe_check", "probe"):
        yield from probes.measure(model, tokenizer, remaining, existing(stage), stage == "probe_check")
    elif stage in ("scope_check", "scope_fit"):
        book = dictionary.fetch(existing("scope_check"), stats)
        if stage == "scope_check":
            yield from scope.calibrate(model, tokenizer, remaining, book)
        else:
            yield from scope.measure(model, tokenizer, remaining, existing(stage), book)
    elif stage == "steer_check":
        yield from steer.check_method(model, tokenizer, remaining, existing(stage))
    elif stage == "steer":
        yield from steer.measure(model, tokenizer, remaining, existing(stage), existing("exchange"))
    elif stage == "exchange":
        yield from exchange.measure(model, tokenizer, remaining, existing(stage), stats)
    elif stage == "restate":
        yield from dialogue.measure(model, tokenizer, remaining)
    else:
        raise ValueError("Stage is not registered")


def execute(stage: str, path: Path, stats: Row) -> None:
    run_hosted(stage, path, stats, STAGES[stage].model, measurements)


def run_hosted(stage: str, path: Path, stats: Row, model_name: str,
               measure: Callable[[str, Any, Any, Row], Iterator[Row]], *, native_base: bool = False,
               checkpoint: Callable[[Row], bool] | None = None, expected_rows: int | None = None) -> None:
    """Use the original loaders and incremental status writer only in the hosted CPU scope."""
    import torch

    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("EW_MEMORY_SCOPE") != "limited":
        raise ValueError("Expected a hosted worker with the memory group enabled")
    hf_id, pin = resolve_pinned_model(model_name)
    packages = ["torch", "transformers", "accelerate"]
    if not native_base:
        packages.append("transformer-lens")
    else:
        stats.update(architecture=platform.machine(), threads=torch.get_num_threads())
    stats.update(model=hf_id, pinned=pin, dtype="bfloat16", python=platform.python_version(),
                 memory_scope=os.environ["EW_MEMORY_SCOPE"],
                 versions={p: importlib.metadata.version(p) for p in packages})
    start = time.perf_counter()
    save(path, stats)
    print("Loading", hf_id, pin, flush=True)
    if model_name == MODEL and not native_base:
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
    common = {k: stats[k] for k in COMMON[:6]}
    stop = int(os.environ["STOP_INFERENCE_AT"])
    start = time.perf_counter()
    with path.with_suffix(".jsonl").open("x", encoding="utf-8") as stream, torch.inference_mode():
        for row in measure(stage, model, tokenizer, stats):
            stream.write(compact(dict(**common, **row)) + "\n")
            stream.flush()
            stats["rows"] += 1
            stats["measurement_seconds"] = time.perf_counter() - start
            # A checked group of replacements is already in memory. Flush every row above,
            # then save its large metadata record and check the clock once per group.
            if checkpoint is not None and not checkpoint(row):
                continue
            save(path, stats)
            print(row["case"], row["arm"], "saved", stats["rows"], flush=True)
            if stats["rows"] == expected_rows:
                continue
            if stage == "restate" and stats["rows"] % dialogue.BATCH:
                continue
            mean = stats["measurement_seconds"] / stats["rows"]
            margin = max(120, mean * dialogue.BATCH * 1.15) if stage == "restate" else max(12, mean * 1.2)
            if time.time() + margin >= stop:
                stats["stopped_for_upload"] = True
                break


def finish(stats: Row, rows: list[Row]) -> None:
    stage, run = stats["stage"], stats["run"]
    combined = existing(stage) + rows
    complete = validate(stage, combined)
    if rows:
        sync(ROOT / f"{stage}.csv", table(COMMON + STAGES[stage].fields, combined), False)
    stats.update(rows=len(rows), cumulative=len(combined), partial=not complete)
    save(ROOT / "status" / f"{run}-request.json", stats)
    save(REQUEST, dict(status="exploratory", stage="park", case_ids=[], timeout=5,
                       minutes_before=stats["minutes_before"],
                       note=f"Offline after exploratory lesson request {run}. See cs221m/jobs.csv for costs."))
    print("Saved", len(rows), "observations. Complete:", complete)
