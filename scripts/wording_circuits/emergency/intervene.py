"""Test a frozen exploratory component set against twenty within-layer placebos."""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from collections.abc import Callable, Iterator
from typing import Any

from .. import Row
from ..readout import compact
from . import COMMON, CONTROLS, ROOT, bank, inputs, load, prompts
from .attribution import LAYERS, WIDTH, align, names, ranking
from .screen import eligible, token_ids

PICKS = ROOT / "components.json"
FIELDS = COMMON + ("seed source positions draw chosen overlap clean changed gap mass shift recovery").split()
Unit = tuple[int, int]


def draws(chosen: list[Unit], seed: int) -> list[list[Unit]]:
    """Use distinct components in a draw and exclude real senders wherever possible."""
    if (len(chosen) != 10 or len(set(chosen)) != 10
            or any(i not in range(LAYERS) or j not in range(WIDTH+1) for i, j in chosen)):
        raise ValueError("Expected ten unique components")
    counts = Counter(i for i, _ in chosen)
    rng = random.Random(seed)
    output = []
    for _ in range(20):
        draw = []
        for layer, n in sorted(counts.items()):
            pool = [(layer, j) for j in range(WIDTH+1)]
            distinct = [x for x in pool if x not in chosen]
            draw.extend(rng.sample(distinct if len(distinct) >= n else pool, n))
        output.append(draw)
    return output


def picks() -> Row:
    selected = [(i, j) for _, i, j in ranking(load("stage2_discovery"), load("stage1"))[:10]]
    seed = inputs()["placebo_seed"]
    return dict(status="exploratory", seed=seed, chosen=selected, controls=draws(selected, seed))


def frozen() -> list[list[Unit]]:
    spec = picks()
    if json.loads(PICKS.read_bytes()) != json.loads(compact(spec)):
        raise ValueError("Intervention differs from the frozen ranking")
    return [spec["chosen"], *spec["controls"]]


def percentile(values: list[float]) -> float:
    if len(values) != 20 or not all(map(math.isfinite, values)):
        raise ValueError("Need twenty finite placebo values")
    ordered = sorted(values)
    return ordered[18] + .05 * (ordered[19]-ordered[18])


def decision(rows: list[Row]) -> tuple[float | None, bool]:
    if [int(r["draw"]) for r in rows] != list(range(21)):
        raise ValueError("Incomplete intervention")
    if float(rows[0]["gap"]) == 0:
        return None, False
    threshold = percentile([float(r["recovery"]) for r in rows[1:]])
    value = float(rows[0]["recovery"])
    return threshold, float(rows[0]["gap"]) > 0 and value >= .5 and value > threshold


def worklist(screen: list[Row]) -> list[tuple[str, str]]:
    entries = bank()
    result = []
    for cid in [*eligible(screen), *CONTROLS]:
        for arm in prompts(entries[cid]):
            if arm == "clinical" or (cid in ("S1", "S2", "S3", "S4") and arm.startswith("O")):
                continue
            result.append((cid, arm))
    return result


def hook_for(cache: Any, src: list[int], dst: list[int], key: str,
             heads: list[int]) -> tuple[str, Callable]:
    """Copy only the chosen vectors, leaving unaligned positions alone."""
    def change(value: Any, hook: Any) -> Any:
        answer = value.clone()
        if heads == [WIDTH]:
            answer[0, dst, :] = cache[key][0, src, :]
        else:
            for head in heads:
                answer[0, dst, head, :] = cache[key][0, src, head, :]
        return answer
    return key, change


def hooks(cache: Any, src: list[int], dst: list[int], group: list[Unit]) -> list[tuple[str, Callable]]:
    selected: dict[str, list[int]] = {}
    for layer, head in group:
        name = names(layer)[int(head == WIDTH)]
        selected.setdefault(name, []).append(head)
    return [hook_for(cache, src, dst, key, heads) for key, heads in selected.items()]


def measure(model: Any, keys: list[tuple[str, str]], first_draw: int = 0) -> Iterator[Row]:
    ids = token_ids(model.tokenizer, inputs()["readout"]["tokens"])[:3]
    groups = frozen()
    keep = sorted({names(layer)[int(head == WIDTH)] for group in groups for layer, head in group})

    def mass(logits: Any) -> float:
        return sum(logits[0, -1].float().softmax(-1)[ids].tolist())

    for index, (cid, arm) in enumerate(keys):
        clean, changed, src, dst, _ = align(model, cid, arm)
        logits, cache = model.run_with_cache(clean, names_filter=keep)
        a = mass(logits)
        b = mass(model(changed))
        gap = a - b
        for number, group in enumerate(groups):
            if index == 0 and number < first_draw:
                continue
            value = mass(model.run_with_hooks(changed, fwd_hooks=hooks(cache, src, dst, group)))
            yield dict(case=cid, arm=arm, seed=inputs()["placebo_seed"], source=compact(src), positions=compact(dst),
                       draw=number, chosen=compact(group), overlap=len(set(group) & set(groups[0])),
                       clean=a, changed=b, gap=gap, mass=value, shift=value-b, recovery=(value-b)/gap if gap else "")
