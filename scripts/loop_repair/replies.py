"""Exploratory reply scheduling, chat template audit and raw answer collection."""

from __future__ import annotations

import asyncio
import random
import time
from collections import Counter
from collections.abc import Callable, Iterable
from typing import Any

from . import DATA, Row, digest, read
from .bank import code
from .generate import chat, invoke, pieces, visible
from .landed import HOSTED, saved
from .work import WORK, outstanding, runs, schedule, transmission

SLATE = DATA / "selection.json"
EXTRA = DATA / "restricted.json"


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


def prepare(count: int, batch: int, overlap: bool = False) -> None:
    plan = panel()
    groups = cohorts(batch)
    needed = set(outstanding("advice", [key for group in groups for key in group]))
    # Finish any interrupted cohort before starting another.
    current = next((g for g in groups if needed.intersection(g)), [])
    keys = [k for k in current if k in needed][:count]
    verify(plan, keys)
    schedule("advice", keys, batch_size=batch, selection=digest(SLATE), restricted=digest(EXTRA), overlap=overlap)


async def overlapping(model: Any, out: Row, groups: list[list[str]], save: Callable) -> None:
    """Save each complete draw separately, even when the next draw lands first."""
    from .service_wait import pairs

    chunks = {chunk[0]: chunk for chunk in groups}

    async def send(key: str) -> list[Row]:
        ids = [out["prompts"][k.split("/")[0]] for k in chunks[key]]
        return await visible(model, ids, bool(draw(key)), 600, seed=draw(key) or None)

    def accept(key: str, results: list[Row], elapsed: float) -> None:
        mapped = dict(zip(chunks[key], results, strict=True))
        if mapped.keys() & out["rows"].keys():
            raise ValueError("Duplicate response")
        out["rows"].update(mapped)
        out["batches"].append(dict(count=len(mapped), sampled=bool(draw(key)), seed=draw(key) or None,
                                   elapsed=elapsed, first=key))

    if len(chunks) != len(groups) or any(len({draw(k) for k in g}) != 1 for g in groups):
        raise ValueError("Mixed draw or repeated batch")
    await pairs(list(chunks), out, save, send, accept)


def advice(model: Any, out: Row, save: Callable) -> None:
    plan, work = panel(), read(WORK)
    keys = work["keys"]
    verify(plan, keys)
    if (work["operation"] != "advice" or work["selection"] != digest(SLATE)
            or work["restricted"] != digest(EXTRA)):
        raise ValueError("Unpinned task")
    out.update(phase="template", rows={}, batches=[], limit=600, template="off", top_p=0.95,
               top_k=0, seed="requested per draw, no replay guarantee", sampled_temperature=0.7)
    save()
    prompts = {k: pieces(model.tokenizer, chat(plan["questions"][k])) for k in {s.split("/")[0] for s in keys}}
    out.update(phase="advice", prompts=prompts)
    save()
    groups = batches(keys, work["batch_size"])
    if work.get("overlap") is True:
        asyncio.run(overlapping(model, out, groups, save))
        groups = []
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


def answers(plan: Row, partial: bool = False) -> dict[str, Row]:
    out = {}
    expected = set(request_order(plan["questions"]))
    if (HOSTED / "replies.json.gz").exists():
        for key, row in saved("replies")["rows"].items():
            if key in expected:
                out[key] = dict(row, provider="Neuronpedia")
    for run, result in runs("advice"):
        for k, row in result.get("rows", {}).items():
            if k in out or k not in expected:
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
    parser.add_argument("--overlap", action="store_true", help="At most two outstanding calls on one runner")
    args = parser.parse_args()
    if args.limit:
        prepare(args.limit, args.batch, args.overlap)
    else:
        plan = panel()
        data = answers(plan, True)
        print(len(data), "of", 11*len(plan["questions"]), Counter(r["provider"] for r in data.values()))
