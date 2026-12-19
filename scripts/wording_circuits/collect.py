"""Collect exploratory worker outputs from this run and render evidence in one commit."""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path

from . import COUNT, DATA, STAGES, Row, cases
from .continuation import Remaining
from .records import read_csv, write_csv
from .report import COVERAGE, sync
from .request import RUN_STAGES, request, work_items
from .transfer import ORDER, RERUN, planned
from .worker import save


def enough(stage: str, rows: list[Row], config: Row) -> bool:
    """Require all planned cells before labelling a measurement complete."""
    if stage == "rerun":
        cid, = config["case_ids"]
        expected = {(frame, site, layer) for frame in range(1, COUNT + 1) for site, layer in planned(cid)}
        actual = {(int(r["frame"]), r["site"], str(r["layer"])) for r in rows if r["case"] == cid}
        return actual == expected
    if stage not in STAGES:
        return bool(rows)
    bank = cases()
    counts = Counter((r["case"], int(r["frame"])) for r in rows)
    for cid in config["case_ids"]:
        for frame in range(1, COUNT + 1):
            n = counts[cid, frame]
            if stage == "stage1" and n != 1:
                return False
            if stage == "stage2":
                expected = (26 + (4 if config.get("windows", True) else 1)
                            if bank[cid]["kind"] == "insertion" else 52)
                if n != expected:
                    return False
            if stage == "stage3" and not n:
                return False
    return True


def combine_missing(stage: str, previous: list[Row], incoming: list[Row], coverage: Row,
                    config: Row) -> tuple[list[Row], Row]:
    """Keep original rows and their provenance. A retry cannot supersede an existing case."""
    incoming_cases = {r["case"] for r in incoming}
    if (not coverage["partial"] or incoming_cases & {r["case"] for r in previous}
            or incoming_cases - set(coverage["case_ids"]) or incoming_cases - set(config["case_ids"])):
        raise ValueError("Overlapping or unexpected recovery output")
    rows = previous + incoming
    rows.sort(key=lambda row: (row["case"], int(row["frame"])))
    complete = enough(stage, rows, dict(config, case_ids=coverage["case_ids"]))
    return rows, dict(coverage, partial=not complete, note=coverage["note"] + " " + config["note"])


def park_last_request(config: Row, run: str) -> None:
    """Leave the last exploratory run offline in its collection commit, without another job."""
    if config["case_ids"] == [ORDER[-1]]:
        save(DATA / "run_request.json", dict(
            status="exploratory", stage="park", case_ids=[], timeout=5, minutes_before=config["minutes_before"],
            note=f"Offline after run {run}. Minutes before refers to the start of that request. "
                 "The handoff records the actual total including collection."
        ))


def main() -> None:
    config = request()
    run = os.environ["GITHUB_RUN_ID"]
    commit = os.environ["GITHUB_SHA"]
    stage = config["stage"]
    incoming = Path(os.environ["OUTPUT_DIR"])
    study = "study" in config
    root = DATA
    if study:
        if config["study"] == "cs221m_weekend":
            from .weekend import ROOT
        elif config["study"] == "cs221m_replies":
            from .openings import ROOT
        elif config["study"] == "cs221m_bridge":
            from .bridge import ROOT
        elif config["study"] == "cs221m_followups":
            from .followups import ROOT
        elif config["study"] == "cs221m":
            from .lessons import ROOT
        else:
            from .emergency import ROOT

        root = ROOT
    folder = root / "status"
    folder.mkdir(parents=True, exist_ok=True)
    stats = dict(config, run=run, commit=commit, missing=[], failed=[])
    rows = []
    status: Row = {}
    for item in work_items(config):
        label = item["label"]
        path = incoming / f"{label}.json"
        if not path.exists():
            stats["missing"].append(label)
            continue
        status = json.loads(path.read_text(encoding="utf-8"))
        if status["run"] != run or status["commit"] != commit or status["item"] != item:
            raise ValueError("Mismatched worker artifact")
        save(folder / f"{run}-{label}.json", status)
        if status["outcome"] != "success":
            stats["failed"].append(label)
        shard = path.with_suffix(".jsonl")
        if shard.exists():
            if not study and stage not in RUN_STAGES:
                raise ValueError("Unexpected measurements")
            with shard.open(encoding="utf-8") as stream:
                for line in stream:
                    row = json.loads(line)
                    if row["run"] != run or row["commit"] != commit or row["case"] not in item["ids"]:
                        raise ValueError("Mismatched measurement")
                    rows.append(row)
    if study:
        if config["study"] == "cs221m_weekend":
            from .weekend.runtime import finish
        elif config["study"] == "cs221m_replies":
            from .openings.runtime import finish
        elif config["study"] == "cs221m_bridge":
            from .bridge.runtime import finish
        elif config["study"] == "cs221m_followups":
            from .followups.runtime import finish
        elif config["study"] == "cs221m":
            from .lessons.runtime import finish
        else:
            from .emergency.runtime import finish

        finish(stats, rows)
        return
    stats["rows"] = len(rows)
    if stage == "rerun":
        path = DATA / f"{RERUN}.csv"
        previous = read_csv(RERUN) if path.exists() else []
        measured = {(r["case"], int(r["frame"])) for r in previous}
        if "finish_from" in config:
            Remaining.from_rows(previous, config["finish_from"]).verify(rows, status)
        elif any((r["case"], int(r["frame"])) in measured for r in rows):
            raise ValueError("Cannot overwrite a rerun frame")
        rows = previous + rows
        write_csv(path, RERUN, rows)
    partial = bool(stats["missing"] or stats["failed"])
    if stage in RUN_STAGES:
        partial = partial or not enough(stage, rows, config)
    stats.update(partial=partial)
    save(folder / f"{run}-request.json", stats)
    if stage == "rerun":
        sync(check=False, rerun_only=True)
        park_last_request(config, run)
        print("Collected", stats["rows"], "rerun observations. Partial:", partial)
        return
    state = json.loads(COVERAGE.read_text(encoding="utf-8")) if COVERAGE.exists() else {"status": "exploratory"}
    if stage in RUN_STAGES:
        target = stage if stage in STAGES else "stage3"
        path = DATA / f"{target}.csv"
        if config.get("fill_missing"):
            rows, state[stage] = combine_missing(stage, read_csv(stage), rows, state[stage], config)
            state[stage]["partial"] |= partial
        elif stage in STAGES and path.exists():
            raise ValueError("Refusing to overwrite a measured stage")
        elif stage != target:
            previous = read_csv(target)
            rows = previous + rows
            state[target]["note"] += " " + config["note"]
            state[target]["partial"] |= partial
        else:
            rows.sort(key=lambda r: (r["case"], r["frame"]))
            state[stage] = dict(case_ids=config["case_ids"], note=config["note"], partial=partial)
        write_csv(path, target, rows)
    if stage == "park":
        for skipped, note in config.get("skip", {}).items():
            if skipped not in STAGES or skipped in state or (DATA / f"{skipped}.csv").exists():
                raise ValueError("Expected an unmeasured stage")
            state[skipped] = dict(case_ids=[], note=note, partial=False)
            write_csv(DATA / f"{skipped}.csv", skipped, [])
    if len(state) > 1:
        save(COVERAGE, state)
        sync(check=False)
    print("Collected", stats["rows"], "observations. Partial:", partial)


if __name__ == "__main__":
    main()
