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
from .work import WORK, outstanding, runs, schedule

SLATE = DATA / "selection.json"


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
    if type(size) is not int or not 1 <= size <= 64:
        raise ValueError("Unexpected batch size")
    out = []
    for sample in (False, True):
        rows = [k for k in keys if bool(draw(k)) == sample]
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


def prepare(count: int, batch: int) -> None:
    plan = read(SLATE)
    keys = outstanding("advice", request_order(plan["new"]))[:count]
    verify(plan, keys)
    schedule("advice", keys, batch_size=batch, selection=digest(SLATE))


def advice(model: Any, out: Row, save: Callable) -> None:
    plan, work = read(SLATE), read(WORK)
    keys = work["keys"]
    verify(plan, keys)
    if work["operation"] != "advice" or work["selection"] != digest(SLATE):
        raise ValueError("Unpinned task")
    out.update(phase="template", rows={}, batches=[], limit=600, template="off", top_p=0.95,
               top_k=0, seed=None, sampled_temperature=0.7)
    save()
    prompts = {k: pieces(model.tokenizer, chat(plan["questions"][k])) for k in {s.split("/")[0] for s in keys}}
    out.update(phase="advice", prompts=prompts)
    save()
    for chunk in batches(keys, work["batch_size"]):
        start = time.monotonic()
        sample = bool(draw(chunk[0]))
        results = invoke(model, [prompts[k.split("/")[0]] for k in chunk], sample, 600, is_chat=True)
        out["rows"].update(zip(chunk, results, strict=True))
        out["batches"].append(dict(count=len(chunk), sampled=sample, elapsed=round(time.monotonic()-start, 2)))
        save()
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
                          top_p=0.95 if draw(k) else None, seed=None)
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
        plan = read(SLATE)
        data = answers(plan, True)
        print(len(data), "of", 11*len(plan["questions"]), Counter(r["provider"] for r in data.values()))
