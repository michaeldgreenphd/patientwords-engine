"""Verify the room replies and apply the time rule before anyone reads them."""

from __future__ import annotations

import csv
import json
import math
from statistics import mean

from . import DATA, RAW, STATUS, Row, read, write
from . import decks, hosted, parts, request

ROOM_JOBS = {"room-02": "51964896162", "room-02b": "51967686259"}


def verify(raw: Row, record: Row, status: Row, label: str, remaining: list[Row]) -> None:
    """Check a complete prefix of the outstanding draws, never just the short replies."""
    meta = raw["meta"]
    if (meta["stopped"] == "refused" or any(hosted.refused(e["error"]) for e in raw["errors"])
            or "sandbox_refusal" in json.dumps(status).lower()):
        raise ValueError("NDIF refusal. Stop all NDIF work.")
    if status["outcome"] != "success" or meta["stopped"] not in ("", "time") or raw["unfinished"]:
        raise ValueError("Incomplete room run")
    for item in (meta, record["meta"], status):
        if (item["label"], item["run"], item["commit"]) != (label, ROOM_JOBS[label], meta["commit"]):
            raise ValueError("Run identifiers differ")
    if (meta["model"], meta["settings_from"], meta["layout_date"], meta["temperature"], meta["top_p"],
            tuple(meta["stages"])) != (hosted.ASKED, hosted.COPY, hosted.DATE, 0.7, 0.95, hosted.STAGES):
        raise ValueError("Room settings differ")
    if (len(record["parts"]) != 1 or record["parts"][0]["arm"] != "room" or
            record["parts"][0]["stopped"] != meta["stopped"]):
        raise ValueError("Expected one complete room part")
    expected = {(r["key"], r["draw"]) for r in remaining[:meta["finished"]]}
    observed = {(r["key"], r["draw"]) for r in raw["rows"]}
    if not (expected == observed and len(raw["rows"]) == meta["finished"] == len(expected) > 0
            and meta["wanted"] == len(remaining) and bool(meta["stopped"]) == (len(expected) < len(remaining))):
        raise ValueError("Missing, duplicate or unexpected room draws")
    for row in raw["rows"]:
        if not isinstance(row["text"], str) or not 1 <= row["tokens"] <= 700 or not row["ended"] and row["tokens"] != 700:
            raise ValueError("Unaccounted truncation or missing text")
    for s, size in enumerate(hosted.SIZES):
        batches = [r["rows"] for r in raw["requests"] if r["stage"] == s]
        sent = sum(r["tokens"] > sum(hosted.STAGES[:s]) for r in raw["rows"])
        if sum(batches) != sent or any(n < 1 or n > size for n in batches):
            raise ValueError(f"Unexpected stage {s + 1} request counts")


def through_room() -> tuple[int, int]:
    """Freeze the ledger at the decision, even if subsequent jobs have been added."""
    with request.LEDGER.open(encoding="utf-8", newline="") as f:
        entries = list(csv.DictReader(f))
    room = [r for r in entries if r["run"] in ROOM_JOBS.values()]
    for run in ROOM_JOBS.values():
        jobs = [r for r in room if r["run"] == run]
        if sorted(r["label"] for r in jobs) != ["hosted", "plan"] or any(r["conclusion"] != "success" for r in jobs):
            raise ValueError(f"Record both jobs of run {run} in minutes.csv first")
    end = max(r["ended"] for r in room)
    return (sum(int(r["minutes"]) for r in entries if r["ended"] <= end), sum(int(r["minutes"]) for r in room))


def forecast(raw: Row, seconds: int, spent: int, room_minutes: int) -> Row:
    """Extrapolate measured token throughput at the observed reply length, including continuation costs."""
    tokens = sum(r["tokens"] for r in raw["rows"])
    average = tokens / len(raw["rows"])
    throughput = tokens / seconds
    stages = []
    for s in range(len(hosted.STAGES)):
        calls = [r for r in raw["requests"] if r["stage"] == s]
        stages.append(dict(stage=s + 1, requests=len(calls), replies=sum(r["rows"] for r in calls),
                           seconds=round(sum(r["seconds"] for r in calls), 1)))
    # One forward pass for 64 letter questions. Budget a full initial 160-token generation batch
    # per pass, as rating speed is unknown. Count observed setup and rounding costs per future run.
    batch_seconds = mean(r["seconds"] for r in raw["requests"] if r["stage"] == 0)
    rating = math.ceil(2000 / 64) * batch_seconds / 60
    overhead = (room_minutes - seconds / 60) / len(ROOM_JOBS)
    options = {}
    for reps in (3, 2):
        main, none, harmless = 50 * 16 * reps, 50 * 18, 20 * 8 * reps
        remaining = main + none + harmless
        generation = remaining * average / throughput / 60
        # Allow four generation jobs (including a split of the main set) and one rating job.
        total = math.ceil(spent + generation + rating + 5 * overhead)
        options[str(reps)] = dict(main=main, no_barrier=none, harmless=harmless, total_replies=remaining + len(raw["rows"]),
                                  future_generation_minutes=generation, total_runner_minutes=total)
    limit = request.LIMIT - request.KEPT
    # Keep the two-reply estimate for the historical decision only. No fallback is authorized.
    decision = 3 if options["3"]["total_runner_minutes"] <= limit else None
    return dict(runs=ROOM_JOBS, replies=len(raw["rows"]), tokens=tokens, mean_tokens=average, tokens_per_second=throughput,
                seconds=seconds, replies_per_minute=60 * len(raw["rows"]) / seconds, stages=stages,
                errors=len(raw["errors"]), unfinished=len(raw["unfinished"]), cut_off=sum(not r["ended"] for r in raw["rows"]),
                at_700=sum(r["tokens"] == 700 for r in raw["rows"]), amounts_removed=sum(r["amounts_cut"] for r in raw["rows"]),
                spent_through_room=spent, rating_minutes=rating, overhead_per_run=overhead, future_jobs_allowed_for=5,
                options=options, runner_limit_before_pr=limit, replies_per_sentence=decision, stop_for_time=decision is None)


def main() -> None:
    """Print and preserve the pre-selection estimate."""
    combined: Row = dict(rows=[], requests=[], errors=[], unfinished=[])
    remaining = parts.plan({"part": "room"})["rows"]
    seconds = 0
    for label, run in ROOM_JOBS.items():
        if (RAW / f"{label}.failed.json").exists():
            raise ValueError("Inspect the saved failure for refusal before proceeding")
        raw = read(RAW / f"{label}.room.replies.json.gz")
        record = read(RAW / f"{label}.json")
        verify(raw, record, read(STATUS / f"{run}-{label}.status.json"), label, remaining)
        remaining = remaining[len(raw["rows"]):]
        for field in combined:
            combined[field].extend(raw[field])
        seconds += record["parts"][0]["seconds"]
    if remaining or len(decks.replies("room")) != 700:
        raise ValueError("Incomplete or unexpected room data in the active folder")
    outcome = forecast(combined, seconds, *through_room())
    write(DATA / "forecast.json", outcome)
    print(json.dumps(outcome, indent=2))


if __name__ == "__main__":
    main()
