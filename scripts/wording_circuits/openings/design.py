"""Exploratory worker allocation, time limits and agreement between independent fits."""

from __future__ import annotations

import hashlib
import math
import struct
from collections.abc import Sequence

from .. import Row
from ..bridge import replies
from ..emergency import CONTROLS
from ..followups import CASES, SEEDS, TEST, TRAIN
from ..request import OVERHEAD
from . import LIMIT, ROOT, RULE, TIMING, WORKERS
from .rescore import PLAN

BUDGET = 400
TIMING_LIMIT = 60
MIN_COSINE = 0.999


def order(label: str, seeds: list[int]) -> list[replies.Key3]:
    if label == TIMING:
        return replies.order("timing", seeds)
    index = WORKERS.index(label)
    cases = (*TRAIN[index::2], *TEST[index::2], *CONTROLS[index::2])
    keys = [k for k in replies.questions() if k[0] in cases]
    if len(keys) != replies.WIDTH:
        raise ValueError("The two workers must each have 24 questions")
    return [(c, a, v) for v in replies.variants(seeds) for c, a in keys]


def estimate(timing: Row, batches: int) -> int:
    if timing["width"] != replies.WIDTH or batches not in (3, 5):
        raise ValueError("Unexpected width or number of batches")
    setup, prefill, step, four = [timing[k] for k in ("setup", "prefill", "step", "four")]
    if not all(0 < value < math.inf for value in (setup, prefill, step, four)):
        raise ValueError("Need the actual width-24 timings")
    work = (3 * batches + 3) * prefill + LIMIT * batches * step
    return math.ceil((setup + 1.2 * work + 90) / 60)


def choose(used: int, timing: Row) -> tuple[list[int], int, int]:
    share = (BUDGET - used - OVERHEAD) // len(WORKERS)
    for n in (3, 1):
        minutes = estimate(timing, n + 2)
        if 2 * minutes < share:
            return list(SEEDS[:n]), minutes, min(share, max(60, 2 * minutes + 10))
    raise ValueError("No fixed design fits the balance with two workers and the required margin")


def config(used: int, timing_worker: Row | None = None, retry: Row | None = None,
           completed: Sequence[str] = ()) -> Row:
    if timing_worker is None:
        stage, seeds, minutes, limit, workers = "timing", [SEEDS[0]], None, TIMING_LIMIT, [TIMING]
        reference = None
    else:
        reference = timing_worker["run"]
        stage = "replies"
        workers = [w for w in WORKERS if w not in completed]
        if retry is None:
            seeds, minutes, limit = choose(used, timing_worker["timing"])
        else:
            seeds, minutes, limit = (retry[k] for k in ("seeds", "estimate_minutes", "timeout"))
            if minutes != estimate(timing_worker["timing"], len(seeds) + 2) or 2 * minutes >= limit:
                raise ValueError("Unexpected retry estimate")
    if not workers or used < 0 or used + OVERHEAD + len(workers) * limit > BUDGET:
        raise ValueError("No unfinished worker or insufficient runner minutes")
    return dict(status="exploratory", study=ROOT.name, stage=stage, case_ids=list(CASES), minutes_before=used,
                seeds=seeds, workers=workers, timeout=limit, estimate_minutes=minutes, reference=reference,
                action_sha256=RULE, plan_sha256=PLAN)


def items(config: Row) -> list[Row]:
    return [dict(label=label, ids=list(CASES), dtype="bfloat16") for label in config["workers"]]


def norm(vector: list[float]) -> float:
    return math.sqrt(math.fsum(x * x for x in vector))


def vector(stats: Row) -> list[float]:
    values = stats["fitted"]
    stamp = stats["vectors"]["steer"]
    if (len(values) != 2304 or not all(math.isfinite(x) for x in values)
            or hashlib.sha256(struct.pack("<2304f", *values)).hexdigest() != stamp["sha256"]
            or not math.isclose(norm(values), stamp["norm"], rel_tol=1e-6) or not norm(values)):
        raise ValueError("Invalid saved direction")
    return values


def agreement(first: list[float], current: list[float]) -> Row:
    if len(first) != len(current) or not norm(first) or not norm(current):
        raise ValueError("Incompatible or empty directions")
    dot = math.fsum(a * b for a, b in zip(first, current))
    cosine = 1.0 if first == current else dot / (norm(first) * norm(current))
    if not MIN_COSINE <= cosine <= 1 + 1e-12:
        raise ValueError("Direction cosine below 0.999 or invalid")
    return dict(cosine=min(1.0, cosine), identical=first == current,
                max_abs=max(abs(a - b) for a, b in zip(first, current)))
