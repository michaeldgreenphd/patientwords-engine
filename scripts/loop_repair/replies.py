"""Exploratory reply scheduling, chat template audit and raw answer collection."""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable

from . import DATA, Row, digest, read
from .bank import code
from .landed import HOSTED, saved
from .work import outstanding, runs

SLATE = DATA / "selection.json"
EXTRA = DATA / "restricted.json"
HOSTED_ADVICE = DATA / "hosted_advice.json"
INTERRUPTED = 51541659135
REMAINING = DATA / "hosted_remaining.json"
FINAL_SCREEN = 51606979458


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


def remaining() -> Row:
    """Freeze exactly the outstanding screen. No further NDIF requests for these replies."""
    work = read(DATA / "raw" / str(FINAL_SCREEN) / "work.json")
    last, = [d for i, d in runs("advice") if i == FINAL_SCREEN]
    verify_returned(work, last)
    reserved = held()["items"]
    keys = [k for g in cohorts(64) for k in g if k not in reserved]
    needed = outstanding("advice", keys)
    interrupted = work["keys"][640:704]
    plan = panel()
    verify(plan, needed)
    if (last["outcome"] != "sandbox_refusal" or len(last["rows"]) != 640
            or len(needed) != 2176 or needed[:64] != interrupted or any(draw(k) != 10 for k in interrupted)
            or Counter(Counter(k.split("/")[0] for k in needed).values()) != {1: 64, 11: 192}):
        raise ValueError("Changed remainder")
    items = {k: dict(text=plan["questions"][k.split("/")[0]], draw=draw(k)) for k in needed}
    return dict(status="exploratory", interrupted=FINAL_SCREEN, mixed=interrupted, items=items)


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
    plans = {HOSTED_ADVICE.stem: HOSTED_ADVICE, REMAINING.stem: REMAINING}
    first, rest = read(HOSTED_ADVICE), read(REMAINING)
    assigned = {HOSTED_ADVICE.stem: first, REMAINING.stem: rest}
    hosted = set(first["items"]) | set(rest["items"])
    mixed = set(first["items"]) | set(rest["mixed"])
    if first != held() or rest != remaining():
        raise ValueError("Changed hosted assignments")
    for run, result in runs("lens"):
        name = result.get("plan")
        if name not in plans:
            continue
        if result["sha256"] != digest(plans[name]):
            raise ValueError("Changed hosted questions")
        for k, row in result["rows"].items():
            if k in out or k not in expected or k not in assigned[name]["items"] or row["id"] != k:
                raise ValueError("Unexpected public answer")
            out[k] = dict(row, provider="Neuronpedia", run=run, reassigned=k in mixed)
    for run, result in runs("advice"):
        if result.get("rows"):
            verify_returned(read(DATA / "raw" / str(run) / "work.json"), result)
        for k, row in result.get("rows", {}).items():
            if k in out or k not in expected or k in hosted:
                raise ValueError("Unexpected answer")
            out[k] = dict(row, provider="NDIF", run=run, temperature=0.7 if draw(k) else 0,
                          top_p=0.95 if draw(k) else None, seed=draw(k) or None)
    if not partial and set(out) != expected:
        raise ValueError(f"{len(expected-set(out))} missing")
    return out


if __name__ == "__main__":
    plan = panel()
    data = answers(plan, True)
    print(len(data), "of", 11*len(plan["questions"]), Counter(r["provider"] for r in data.values()))
