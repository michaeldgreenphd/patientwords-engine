"""Verify completed comparison jobs and recompute the fixed full-design forecast, offline."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from statistics import mean

from . import DATA, RAW, STATUS, Row, hosted, parts, read, request, write
from .room import ROOM_JOBS

OUT = DATA / "forecasts"


def project(spent: int, completed: int, seconds: float, stage_zero: list[float],
            overhead: float, jobs_left: int, questions_left: int, pr_minutes: float = 0) -> Row:
    """Generation pools room and later draws. A rating batch uses a first-stage time allowance."""
    generation_left = 4480 - completed
    if generation_left < 0 or questions_left < 0 or jobs_left < 0 or not stage_zero:
        raise ValueError("Invalid completion counts")
    per_reply = seconds / completed
    future = generation_left * per_reply / 60
    rating = math.ceil(questions_left / 64) * mean(stage_zero) / 60
    extra = jobs_left * overhead
    total = math.ceil(spent + future + rating + extra + pr_minutes)
    limit = request.LIMIT - request.KEPT
    return dict(used=spent, limit=limit, available=limit-spent, generation_seconds=seconds,
                generation_replies=completed, elapsed_seconds_per_reply=per_reply,
                remaining_replies=generation_left, remaining_questions=questions_left, jobs_left=jobs_left,
                future_generation_minutes=future, future_rating_minutes=rating, future_overhead_minutes=extra,
                future_pr_minutes=pr_minutes, forecast_minutes=total, stop_for_time=total > limit)


def split_checks(ledger: list[Row], through: str) -> tuple[list[Row], dict[str, int]]:
    """Count the PR checks launched alongside each run, even when they finish later."""
    end = max(r["ended"] for r in ledger if r["run"] == through)
    study = [r for r in ledger if r["label"] in ("plan", "hosted")]
    next_start = min((r["started"] for r in study if r["started"] > end), default="9999")
    checks: dict[str, int] = {}
    for row in ledger:
        if row["label"] in ("plan", "hosted"):
            continue
        if not row["label"].startswith(("Paired checks", "Standalone engine checks")):
            raise ValueError("Unrecognized ledger job")
        if row["started"] < next_start:
            checks[row["run"]] = checks.get(row["run"], 0) + int(row["minutes"])
    return [r for r in study if r["ended"] <= end], checks


def check_status(status: Row, raw: Row, *, inspected: bool = False) -> None:
    """Do not assume a green workflow means that the service completed the requests."""
    meta = raw["meta"]
    if (meta.get("stopped") == "refused" or "sandbox_refusal" in json.dumps(status).lower()
            or any(hosted.refused(error["error"]) for error in raw.get("errors", []))):
        raise ValueError("NDIF refusal. Stop all NDIF work.")
    if (status["outcome"] != "success" or meta.get("stopped", "") not in ("", "time")
            or raw.get("unfinished") and not inspected):
        raise ValueError("Incomplete job or unfinished replies. Inspect before proceeding.")
    if any(meta[k] != status[k] for k in ("label", "run", "commit")) or meta["model"] != hosted.ASKED:
        raise ValueError("Job provenance differs")


def check_generation(raw: Row) -> None:
    """Validate sampling, cutoff accounting and continuation totals."""
    m = raw["meta"]
    if (m["settings_from"], m["layout_date"], m["temperature"], m["top_p"], tuple(m["stages"])) != (
            hosted.COPY, hosted.DATE, 0.7, 0.95, hosted.STAGES):
        raise ValueError("Sampling differs")
    if m["finished"] != len(raw["rows"]) or m["finished"] > m["wanted"]:
        raise ValueError("Invalid finished count")
    if any(not isinstance(r["text"], str) or not 1 <= r["tokens"] <= 700
           or (not r["ended"] and r["tokens"] != 700) for r in raw["rows"]):
        raise ValueError("Invalid reply length or text")
    pending = raw.get("unfinished", [])
    if any(r["tokens"] not in {160, 320, 480} for r in pending):
        raise ValueError("Unexpected incomplete length")
    for stage, size in enumerate(hosted.SIZES):
        n = sum(r["tokens"] > sum(hosted.STAGES[:stage]) for r in raw["rows"] + pending)
        batches = [r["rows"] for r in raw["requests"] if r["stage"] == stage]
        if sum(batches) != n or any(x < 1 or x > size for x in batches):
            raise ValueError("Invalid stage counts")


def report(through: str) -> Row:
    """Use only ledger rows up to and including this run. Fail closed on unaccounted jobs."""
    with request.LEDGER.open(encoding="utf-8", newline="") as f:
        ledger = list(csv.DictReader(f))
    ledger, checks = split_checks(ledger, through)
    spent = sum(int(r["minutes"]) for r in ledger) + sum(checks.values())
    plans = {a: parts.plan({"part": a})["rows"] for a in ("room", "main", "harmless", "rating")}
    expected = {arm: {(r["key"], r.get("draw")) for r in plan} for arm, plan in plans.items()}
    todo = {arm: targets.copy() for arm, targets in expected.items()}
    blocks = read(DATA / "chosen.json")["blocks"]
    initial: list[float] = []
    jobs = []
    seconds = tokens = elapsed = charged = 0
    previous = {"51961040377", "51961285496"}
    for run in dict.fromkeys(r["run"] for r in ledger if r["run"] not in previous):
        entries = [r for r in ledger if r["run"] == run]
        files = list(STATUS.glob(f"{run}-*.status.json"))
        if len(files) != 1:
            raise ValueError(f"Missing or ambiguous status for {run}")
        status = read(files[0])
        label = status["label"]
        failure = RAW / f"{label}.failed.json"
        if failure.exists():
            if hosted.refused(read(failure)["error"]):
                raise ValueError("NDIF refusal. Stop all NDIF work.")
            raise ValueError(f"Inspect saved failure for {label}")
        record = read(RAW / f"{label}.json")
        if (run != status["run"] or len(record["parts"]) != 1
                or any(record["meta"][k] != status[k] for k in ("run", "label", "commit"))):
            raise ValueError("Inconsistent job records")
        data = record["parts"][0]
        arm, duration = data["arm"], data["seconds"]
        suffix = "odds" if arm == "rating" else "replies"
        raw = read(RAW / f"{label}.{arm}.{suffix}.json.gz")
        # The time guard in this job left only IDs and lengths for seven draws.
        # Count their time and stage requests. They do not count as saved draws.
        inspected = run == "52036755259"
        check_status(status, raw, inspected=inspected)
        if (sorted(e["label"] for e in entries) != ["hosted", "plan"] or any(e["conclusion"] != "success" for e in entries)
                or raw["meta"]["arm"] != arm or data["stopped"] != raw["meta"].get("stopped", "")):
            raise ValueError(f"Check the job ledger and records for {label}")
        if (arm == "room") != (run in ROOM_JOBS.values()):
            raise ValueError("Unexpected room job")
        keys = {(r["key"], r.get("draw")) for r in raw["rows"]}
        if len(keys) != len(raw["rows"]) or not keys <= todo[arm]:
            raise ValueError(f"Duplicate or unexpected draws in {label}")
        todo[arm] -= keys
        if inspected:
            pending = raw["unfinished"]
            if (arm != "harmless" or data["stopped"] != "time" or len(pending) != 7 or len(keys) != 473
                    or any(r["tokens"] != 480 for r in pending)
                    or {(r["key"], r["draw"]) for r in pending} != todo[arm]):
                raise ValueError("Unexpected outstanding draws")
        if arm == "rating":
            if raw["meta"]["words"] != list("ABCD") or any(
                    len(r["odds"]) != 4 or not all(math.isfinite(x) and x <= 0 for x in r["odds"]) for r in raw["rows"]):
                raise ValueError("Missing or invalid letter log probabilities")
        else:
            check_generation(raw)
            seconds += duration
            tokens += sum(r["tokens"] for r in raw["rows"])
            initial.extend(r["seconds"] for r in raw["requests"] if r["stage"] == 0)
        elapsed += duration
        cost = sum(int(e["minutes"]) for e in entries)
        charged += cost
        jobs.append(dict(run=run, label=label, arm=arm, seconds=duration, minutes=cost,
                         wanted=raw["meta"]["wanted"], saved=len(keys), stopped=data["stopped"],
                         errors=len(raw.get("errors", [])), cut_off=sum(not r.get("ended", True) for r in raw["rows"])))
        if inspected:
            jobs[-1]["unfinished"] = len(raw["unfinished"])
    remaining = Counter(k.split("|")[0] for k, _ in todo["main"])
    if todo["room"] or len(expected["main"]) != 3300 or len(expected["harmless"]) != 480 or len(expected["rating"]) != 2000:
        raise ValueError("Unexpected design")
    blocks_left = [i for i, block in enumerate(blocks, 1) if any(remaining[k] for k in block)]
    jobs_left = len(blocks_left) + int(bool(todo["harmless"])) + int(bool(todo["rating"]))
    completed = 4480 - len(todo["main"]) - len(todo["harmless"])
    overhead = (charged - elapsed / 60) / len(jobs)
    pr_minutes = jobs_left * mean(checks.values()) if checks else 0
    result = project(spent, completed, seconds, initial, overhead, jobs_left, len(todo["rating"]), pr_minutes)
    return dict(through=through, **result, pr_checks=checks, tokens=tokens, mean_tokens=tokens/completed,
                remaining_by_part={k: len(v) for k, v in todo.items()},
                remaining_main_blocks=blocks_left, partial_emergencies=sorted(k for k, n in remaining.items() if n < 66),
                complete_emergencies=50-len(remaining), jobs=jobs)


def main() -> None:
    """Write one reproducible checkpoint per run."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    args = parser.parse_args()
    outcome = report(args.run)
    write(OUT / f"{args.run}.json", outcome)
    print(json.dumps({k: v for k, v in outcome.items() if k != "jobs"}, indent=2))
    print(outcome["jobs"][-1])


if __name__ == "__main__":
    main()
