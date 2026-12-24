"""Exploratory reply scheduling, chat template audit and raw answer collection."""

from __future__ import annotations

import random
import time
from collections import Counter
from collections.abc import Callable, Iterable
from typing import Any

from . import DATA, Row, digest, read
from .bank import code
from .generate import chat, invoke, pieces
from .landed import HOSTED, saved
from .work import WORK, outstanding, runs, schedule, transmission

SLATE = DATA / "selection.json"
EXTRA = DATA / "restricted.json"
HOSTED_ADVICE = DATA / "hosted_advice.json"
INTERRUPTED = 51541659135


def panel() -> Row:
    """Original sample plus any new controls needed for the restricted analysis."""
    original, extra = read(SLATE), read(EXTRA)
    for section in ("pairs", "questions"):
        for key, value in extra[section].items():
            if original[section].setdefault(key, value) != value:
                raise ValueError("Conflicting merge")
    for section in ("new", "reuse"):
        original[section] = sorted(set(original[section]) | set(extra[section]))
    return original


def draw(key: str) -> int:
    return int(key.rsplit("/", 1)[1])


def request_order(questions: Iterable[str], seed: int = 20261224) -> list[str]:
    """Draw numbers identify repetitions, never pretend they seed a hosted RNG."""
    ids = sorted(questions)
    rng = random.Random(seed)
    rng.shuffle(ids)
    out = [f"{k}/0" for k in ids]
    for i in range(1, 11):
        rng.shuffle(ids)
        out.extend(f"{k}/{i}" for k in ids)
    return out


def batches(keys: list[str], size: int) -> list[list[str]]:
    if type(size) is not int or not 1 <= size <= 86:
        raise ValueError("Unexpected batch size")
    out = []
    for seed in range(11):
        rows = [k for k in keys if draw(k) == seed]
        for i in range(0, len(rows), size):
            out.append(rows[i:i+size])
    return out


def verify(plan: Row, keys: list[str]) -> None:
    booked = set(read(DATA / "reserve.json")["planned"]["replies"].values())
    if (not set(plan["new"]).isdisjoint(booked) or not keys
            or any(code(t) != k or "<|" in t for k, t in plan["questions"].items())
            or set(keys) & set(read(HOSTED_ADVICE)["items"])
            or not set(keys) <= set(request_order(plan["new"])) or len(keys) != len(set(keys))
            or not set(plan["new"]) <= set(plan["questions"])):
        raise ValueError("Invalid or already reserved request")


def cohorts(batch: int) -> list[list[str]]:
    """Keep the initial block and the old shuffle fixed. Put additional controls at the end."""
    if type(batch) is not int or not 1 <= batch <= 86:
        raise ValueError("Unexpected cohort size")
    plan = panel()
    ids = sorted(read(SLATE)["new"])
    random.Random(20261224).shuffle(ids)
    ids.extend(sorted(set(plan["new"])-set(ids)))
    return [request_order(ids[:64]), *[request_order(ids[i:i+batch]) for i in range(64, len(ids), batch)]]


def held() -> Row:
    """Reserve the two entire unanswered requests. Never present them to NDIF again."""
    saved, = [d for i, d in runs("advice") if i == INTERRUPTED]
    work = read(DATA / "raw" / str(INTERRUPTED) / "work.json")
    if (not work["overlap"] or saved.get("rows") or saved.get("maximum_in_flight") != 2
            or saved["outcome"] != "sandbox_refusal"):
        raise ValueError("Unexpected historical job")
    groups = batches(work["keys"], work["batch_size"])
    if {g[0] for g in groups[:2]} != set(saved["unsuccessful"]):
        raise ValueError("Unexpected interrupted draws")
    questions = panel()
    items = {}
    for group in groups[:2]:
        for k in group:
            q = k.split("/")[0]
            if q not in questions["new"] or not 0 <= draw(k) <= 1 or k in items:
                raise ValueError("Unplanned handover")
            items[k] = dict(text=questions["questions"][q], draw=draw(k))
    return dict(status="exploratory", interrupted=INTERRUPTED, items=items)


def serial(keys: list[str], batch: int) -> list[list[str]]:
    """Keep the original order and seeds when two consecutive cohorts share a runner."""
    if not 1 <= batch <= 64:
        raise ValueError("Expected a serial batch size")
    wanted = set(keys)
    active = [[k for k in g if k in wanted] for g in cohorts(batch)]
    active = [g for g in active if g]
    if len(active) not in (1, 2) or [k for g in active for k in g] != keys:
        raise ValueError("Changed serial reply order")
    return [chunk for g in active for chunk in batches(g, batch)]


def prepare(count: int, batch: int) -> None:
    if not 1 <= batch <= 64:
        raise ValueError("Use only the original serial batch size or smaller")
    plan = panel()
    groups = cohorts(batch)
    if read(HOSTED_ADVICE) != held():
        raise ValueError("Changed draw assignments")
    needed = set(outstanding("advice", [key for group in groups for key in group])) - read(HOSTED_ADVICE)["items"].keys()
    # Finish any interrupted cohort before starting another. At most one more
    # cohort can follow, using its original batches and serial client.
    current = [g for g in groups if needed.intersection(g)][:2]
    keys = [k for g in current for k in g if k in needed][:count]
    verify(plan, keys)
    serial(keys, batch)
    schedule("advice", keys, batch_size=batch, selection=digest(SLATE), restricted=digest(EXTRA))


def advice(model: Any, out: Row, save: Callable) -> None:
    plan, work = panel(), read(WORK)
    keys = work["keys"]
    verify(plan, keys)
    if (work.get("overlap") or not 1 <= work["batch_size"] <= 64
            or work["operation"] != "advice" or work["selection"] != digest(SLATE)
            or work["restricted"] != digest(EXTRA)):
        raise ValueError("Unpinned task")
    out.update(phase="template", rows={}, batches=[], limit=600, template="off", top_p=0.95,
               top_k=0, seed="requested per draw, no replay guarantee", sampled_temperature=0.7)
    save()
    prompts = {k: pieces(model.tokenizer, chat(plan["questions"][k])) for k in {s.split("/")[0] for s in keys}}
    out.update(phase="advice", prompts=prompts)
    save()
    groups = serial(keys, work["batch_size"])
    for chunk in groups:
        start = time.monotonic()
        sample = bool(draw(chunk[0]))
        seed = draw(chunk[0]) if sample else None
        ids = [prompts[k.split("/")[0]] for k in chunk]
        results = transmission(out, save, chunk[0], invoke, model, ids, sample, 600, is_chat=True, seed=seed)
        out["rows"].update(zip(chunk, results, strict=True))
        out["batches"].append(dict(count=len(chunk), sampled=sample, seed=seed, elapsed=round(time.monotonic()-start, 2)))
        save()
    if set(out["rows"]) != set(keys):
        raise ValueError("Missing responses")
    out.update(phase="complete", outcome="complete")
    save()


def verify_returned(work: Row, result: Row) -> None:
    """Require complete batches in the assigned order, even for a partial return."""
    if (result["template"] != "off" or result["top_p"] != 0.95 or result["top_k"] != 0
            or result["sampled_temperature"] != 0.7 or result["limit"] != 600 or work.get("overlap")):
        raise ValueError("Unexpected reply settings")
    groups = serial(work["keys"], work["batch_size"])
    done = result["batches"]
    if (not 0 < len(done) <= len(groups) or (result["outcome"] == "complete" and len(done) != len(groups))
            or set(result["prompts"]) != {k.split("/")[0] for k in work["keys"]}
            or list(result["rows"]) != [k for g in groups[:len(done)] for k in g]):
        raise ValueError("Unexpected batch prefix")
    for group, entry in zip(groups[:len(done)], done, strict=True):
        seed = draw(group[0]) or None
        if entry["count"] != len(group) or entry["seed"] != seed or entry["sampled"] is not bool(seed):
            raise ValueError("Assigned and returned draw numbers disagree")
    for row in result["rows"].values():
        if not 0 <= row["tokens"] <= 600 or row["stopped"] is not (row["tokens"] < 600):
            raise ValueError("Unexpected reply length")


def answers(plan: Row, partial: bool = False) -> dict[str, Row]:
    out = {}
    expected = set(request_order(plan["questions"]))
    if (HOSTED / "replies.json.gz").exists():
        for key, row in saved("replies")["rows"].items():
            if key in expected:
                out[key] = dict(row, provider="Neuronpedia")
    assigned = read(HOSTED_ADVICE)
    if assigned != held():
        raise ValueError("Changed hosted assignments")
    for run, result in runs("lens"):
        if result.get("plan") != HOSTED_ADVICE.stem:
            continue
        if result["sha256"] != digest(HOSTED_ADVICE):
            raise ValueError("Changed hosted questions")
        for k, row in result["rows"].items():
            if k in out or k not in expected or k not in assigned["items"] or row["id"] != k:
                raise ValueError("Unexpected public answer")
            out[k] = dict(row, provider="Neuronpedia", run=run, reassigned=True)
    for run, result in runs("advice"):
        if result.get("rows"):
            verify_returned(read(DATA / "raw" / str(run) / "work.json"), result)
        for k, row in result.get("rows", {}).items():
            if k in out or k not in expected or k in assigned["items"]:
                raise ValueError("Unexpected answer")
            out[k] = dict(row, provider="NDIF", run=run, temperature=0.7 if draw(k) else 0,
                          top_p=0.95 if draw(k) else None, seed=draw(k) or None)
    if not partial and set(out) != expected:
        raise ValueError(f"{len(expected-set(out))} missing")
    return out


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--batch", type=int, default=32)
    args = parser.parse_args()
    if args.limit:
        prepare(args.limit, args.batch)
    else:
        plan = panel()
        data = answers(plan, True)
        print(len(data), "of", 11*len(plan["questions"]), Counter(r["provider"] for r in data.values()))
