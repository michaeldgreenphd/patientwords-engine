"""Frozen exploratory manifests. One entry per question and one random stream per sampled batch."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from .. import Row
from ..bridge import replies
from ..emergency import digest
from ..followups import CASES, LAYER, SEEDS
from ..lessons.runtime import CHAT
from ..openings import WORKERS
from ..openings import design as prior
from ..request import OVERHEAD
from . import BUDGET, LIMIT, PAGES, ROOT, RULE, WIDTH, checked, windows

DRAWS = list(SEEDS[:3])
PLANS = {"a": "c47442f67aaca60c334058e68300af07a62f708456e1fd21d7e614c954f0a530",
         "b": "b662ae00f98c8162455c9db472654879c685a9bed3eab67a9c1ed6d88153ba63"}
TIMEOUT = {"a": 30, "b": 120}
SELECTION = "7ce9932cf053f3491e1c930f86d42e473ac2ef5df9d33a59dd8e95559ed189e0"
SAMPLES = 10
WINDOW_CODE = "ccbf0ba8eed285cd83b1bb21d441c7ad12a4c08e202f71ce3fc643eaba43a6ce"


@dataclass(frozen=True)
class Item:
    case: str
    arm: str
    question: str
    clause: str = "none"
    anchor: str = ""


@dataclass(frozen=True)
class Batch:
    items: tuple[Item, ...]
    variant: str = "base"
    strength: float = 0.0
    layer: int = LAYER
    sample: int = 0
    seed: int | None = None

    def __post_init__(self) -> None:
        if (not 1 <= len(self.items) <= WIDTH or len(set(self.items)) != len(self.items)
                or self.variant not in replies.variants(DRAWS)
                or (self.strength == 0) != (self.variant == "base")
                or (self.sample == 0) != (self.seed is None)):
            raise ValueError("Invalid batch")


Manifest = dict[str, list[Batch]]


def ordered(side: int) -> tuple[Item, ...]:
    """Reproduce the exact two unchanged batches of #217, including row order and padding."""
    questions = replies.questions()
    return tuple(Item(c, a, questions[c, a]) for c, a, v in prior.order(WORKERS[side], DRAWS) if v == "base")


def fixed() -> Row:
    """Only the choice recorded after A is available to later jobs."""
    selected = checked(ROOT / "window.json", SELECTION)
    if selected["rule_sha256"] != RULE:
        raise ValueError("Different rule")
    return selected


def push_batches() -> Manifest:
    result = {}
    for side in range(2):
        items = ordered(side)
        narrow = tuple(v for v in items if replies.split(v.case) != "seen")
        variants = replies.variants(DRAWS)
        for half in range(2):
            batch = [] if half else [Batch(items, v, 0.0 if v == "base" else 1.5) for v in variants]
            for draw in range(5 * half + 1, 5 * half + 6):
                seed = 2026121900 + 100 * side + draw
                batch.extend(Batch(narrow, v, 0.0 if v == "base" else 1.5, sample=draw, seed=seed)
                             for v in variants[:3])
            result[f"cs-replies-b{1 + side + 2 * half}"] = batch
    return dict(sorted(result.items()))


def manifest(stage: str) -> Manifest:
    if stage == "a":
        return {"cs-replies-a1": [Batch(ordered(side)) for side in range(2)]}
    if stage == "b":
        return push_batches()
    raise ValueError("No frozen manifest for this stage")


def model_name(stage: str) -> str:
    return CHAT


def estimate(batches: int) -> int:
    """Round #217 times up to the recorded values and allow for every token at width 24."""
    if batches < 1:
        raise ValueError("Expected a non-empty worker")
    return math.ceil((104 + 90 + 1.2 * ((3 * batches + 3) * 6.69 + LIMIT * batches * 0.51)) / 60)


def fingerprint(plan: Manifest) -> str:
    values = {k: [asdict(b) for b in v] for k, v in plan.items()}
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def configuration(stage: str, used: int, done: set[str], reference: Row | None) -> Row:
    windows.frozen()
    if (stage not in PLANS or digest(PAGES / f"plan_{stage}.md") != PLANS[stage]
            or digest(Path(windows.__file__)) != WINDOW_CODE):
        raise ValueError("Missing or changed plan or window implementation")
    if stage != "a":
        choice = fixed()
        if stage in ("b", "c") and not choice["accepted"]:
            raise ValueError("The positive control blocks the push tests")
    plan = manifest(stage)
    runs = {label: estimate(len(parts)) for label, parts in plan.items() if label not in done}
    limit = TIMEOUT[stage]
    if (type(used) is not int or used < 0 or not runs or not done <= plan.keys()
            or 2 * max(runs.values()) >= limit or used + OVERHEAD + len(runs) * limit > BUDGET):
        raise ValueError("Completed worker, insufficient timing margin or insufficient budget")
    return dict(status="exploratory", study=ROOT.name, stage=stage, case_ids=list(CASES), minutes_before=used,
                workers=list(runs), estimates=runs, timeout=limit, model=model_name(stage), reference=reference,
                plan_sha256=PLANS[stage], manifest_sha256=fingerprint(plan), rule_sha256=RULE,
                window_sha256=None if stage == "a" else digest(ROOT / "window.json"))


def items(req: Row) -> list[Row]:
    return [dict(label=label, ids=list(CASES), dtype="bfloat16") for label in req["workers"]]


def describe(batch: Batch) -> Row:
    return dict(variant=batch.variant, strength=batch.strength, layer=batch.layer, sample=batch.sample,
                seed="" if batch.seed is None else batch.seed, temperature=0.7 if batch.sample else "",
                top_p=0.95 if batch.sample else "", top_k=0 if batch.sample else "")
