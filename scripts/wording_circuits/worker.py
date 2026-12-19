"""One exploratory CPU worker. Only the measurement step sees the model download credential."""

from __future__ import annotations

import importlib.metadata
import json
import os
import platform
import re
import sys
import time
from collections.abc import Iterator
from pathlib import Path

from scripts.activation_patch import resolve_model

from . import CONTROL, DATA, MODEL, Case, Row, cases
from .continuation import Remaining
from .heads import localize, routes, test_sets
from .measure import layer_case, screen_case
from .readout import compact
from .records import read_csv
from .replay import benchmark
from .request import layer_choices, request, smoke_record, work_items
from .rerun import rerun_case
from .rules import draws
from .smoke import load, peak_kib, verify
from .transfer import RERUN


def save(path: Path, record: Row) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def followup(model: object, case: Case, stage: str, names: dict[str, list[str]], width: int) -> Iterator[Row]:
    """A follow-up can only reuse a frozen set from the earlier committed search."""
    cid = case["id"]
    row = next(r for r in read_csv("stage3") if r["case"] == cid and r["exploratory_test"] == "knockout" and r["draw"] == "0")
    chosen = [(layer, head) for layer, head in json.loads(row["heads"])]
    if stage == "paths":
        yield from routes(model, case, names, chosen)
        return
    fresh = json.loads((DATA / "fresh.json").read_text(encoding="utf-8"))["cases"][cid]
    if len(fresh) != 6 or {r["carrier"] for r in fresh} & {r["carrier"] for r in case["rewordings"]}:
        raise ValueError("Expected six new frames")
    for result in test_sets(model, dict(case, rewordings=fresh), cid, names["head"], [chosen, *draws(chosen, width)]):
        yield dict(result, exploratory_test="fresh")


def execute(item: Row, path: Path, stats: Row) -> None:
    import torch

    config = request()
    if "study" in config:
        if config["study"] == "cs221m_weekend":
            from .weekend.runtime import execute as measure_study
        elif config["study"] == "cs221m_replies":
            from .openings.runtime import execute as measure_study
        elif config["study"] == "cs221m_bridge":
            from .bridge.runtime import execute as measure_study
        elif config["study"] == "cs221m_followups":
            from .followups.runtime import execute as measure_study
        elif config["study"] == "cs221m":
            from .lessons.runtime import execute as measure_study
        else:
            from .emergency.runtime import execute as measure_study

        measure_study(config["stage"], path, stats)
        return
    bank = cases()
    stage, dtype = config["stage"], item["dtype"]
    hf_id, pinned = resolve_model(MODEL)
    stats.update(model=hf_id, pinned=pinned, dtype=dtype, python=platform.python_version(),
                 versions={p: importlib.metadata.version(p) for p in
                           ("torch", "transformers", "transformer-lens", "accelerate")})
    print("Loading", hf_id, pinned, dtype, flush=True)
    start = time.perf_counter()
    model = load(dtype)
    stats.update(load_seconds=time.perf_counter() - start, peak_kib=peak_kib(),
                 revision=model.resolved_revision, layers=model.cfg.n_layers, heads=model.cfg.n_heads)
    save(path, stats)
    print("Loaded in seconds", stats["load_seconds"], "peak KiB", stats["peak_kib"], flush=True)
    if (model.resolved_revision != pinned or model.cfg.n_layers != 26
            or next(model.parameters()).dtype != getattr(torch, dtype)):
        raise ValueError("Unexpected revision, layer count or parameter precision")
    with torch.inference_mode():
        if stage == "smoke":
            verify(model, bank, stats)
            save(path, stats)
            if dtype == "bfloat16":
                stats["replay"] = benchmark(model, bank[CONTROL])
            return
        if dtype != "bfloat16":
            raise ValueError("Only bfloat16 measurements may be committed")
        smoke = smoke_record()
        names = smoke["hooks"]
        replay = smoke.get("replay", {})
        model.wording_resume = len(replay) == 3 and all(r["resume_error"] <= 1e-4 for r in replay.values())
        model.wording_last_only = model.wording_resume and all(r["last_error"] <= 1e-4 for r in replay.values())
        stats.update(resume=model.wording_resume, last_only=model.wording_last_only)
        if (smoke["revision"] != pinned or smoke["versions"] != stats["versions"]
                or any(key not in model.hook_dict for keys in names.values() for key in keys)):
            raise ValueError("The model and smoke inventory disagree")
        common = {k: stats[k] for k in ("status", "run", "commit", "model", "revision", "dtype")}
        # One complete line per observation lets a failed worker report partial progress.
        with path.with_suffix(".jsonl").open("x", encoding="utf-8") as stream:
            for cid in item["ids"]:
                case = bank[cid]
                if stage == "stage1":
                    measurements = screen_case(model, case)
                elif stage == "stage2":
                    measurements = layer_case(model, case, bank, names, windows=config.get("windows", True))
                elif stage == "rerun":
                    rest = (Remaining.from_rows(read_csv(RERUN), item["finish_from"])
                            if "finish_from" in item else None)
                    measurements = rerun_case(model, case, names, stats, set(item["skip"]), torch.cat, rest,
                                              short_comparison=cid == CONTROL and config["timeout"] <= 8)
                elif stage == "stage3":
                    measurements = localize(model, case, bank[CONTROL], names, layer_choices()[cid])
                else:
                    measurements = followup(model, case, stage, names, model.cfg.n_heads)
                for row in measurements:
                    stream.write(compact(dict(**common, **row)) + "\n")
                    stream.flush()
                    stats["rows"] += 1
                    if stage == "rerun":
                        # Do not rely on a finally block when a timeout interrupts native code.
                        save(path, stats)
                        if ("STOP_INFERENCE_AT" in os.environ and
                                time.time() + 6 >= int(os.environ["STOP_INFERENCE_AT"])):
                            stats["stopped_for_upload"] = True
                            return


def clean_log(text: str, credential: str = "") -> list[str]:
    """Exclude credentials, signed links and escape sequences from the diagnostic tail."""
    if credential:
        text = text.replace(credential, "[redacted]")
    text = re.sub(r"https?://\S+|hf_[A-Za-z0-9]{10,}|(?i:bearer)\s+\S+", "[redacted]", text)
    text = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)
    return [line[:600] for line in text.splitlines()[-50:]]


def main() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    config = request()
    item = json.loads(os.environ["WORK_ITEM"])
    if item not in work_items(config):
        raise ValueError("Job was not in this request")
    path = root / (item["label"] + ".json")
    stats: Row = dict(status="exploratory", run=os.environ["GITHUB_RUN_ID"], stage=config["stage"],
                      commit=os.environ["GITHUB_SHA"], item=item, rows=0)
    if path.exists():
        stats = json.loads(path.read_text(encoding="utf-8"))
    if sys.argv[1] == "status":
        stats["outcome"] = os.environ["OUTCOME"]
        if stats["outcome"] != "success":
            log = Path(os.environ["JOB_LOG"])
            stats["last_lines"] = clean_log(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else []
        save(path, stats)
        return
    try:
        if item["dtype"] != "none":
            execute(item, path, stats)
    finally:
        stats.update(peak_kib=peak_kib())
        save(path, stats)


if __name__ == "__main__":
    main()
