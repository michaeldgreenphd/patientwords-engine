"""Verify exploratory insertion lengths and surrounding tokens in the actual formatted chat."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any

from .. import Row
from ..hooks import offsets_for_span
from ..readout import compact
from . import design, items


def mark(prompt: str, question: str, item: Row, ids: list[int], offsets: list[tuple[int, int]]) -> Row:
    if prompt.count(question) != 1 or item["question"] != question:
        raise ValueError("Question differs from plan or template")
    start = prompt.index(question) + item["start"]
    stop = start + len(item["addition"])
    if prompt[start:stop] != item["addition"]:
        raise ValueError("Wrong insertion point")
    span = offsets_for_span(ids, ids, offsets, start, stop) if start < stop else []
    outside = [ids[:span[0]], ids[span[-1] + 1:]] if span else [ids, []]
    return dict(length=len(ids), span=span, count=len(span), full=stamp(ids), outside=stamp(outside))


def stamp(values: list) -> str:
    return hashlib.sha256(compact(values).encode()).hexdigest()


def compare(left: Row, right: Row) -> bool:
    return all(left[k] == right[k] for k in ("length", "span", "count", "outside"))


def key(item: design.Item) -> str:
    return "/".join((item.case, item.arm, item.clause))


def prepare(tokenizer: Any, parts: list[design.Batch], render: Callable[[str], str]) -> dict[str, Row]:
    planned = {(r["case"], r["arm"], r["clause"]): r for r in items.fixed()}
    out = {}
    for batch in parts:
        for item in batch.items:
            if key(item) in out:
                continue
            actual = planned[item.case, item.arm, item.clause]
            prompt = render(item.question)
            encoded = tokenizer(prompt, add_special_tokens=False, return_offsets_mapping=True)
            out[key(item)] = mark(prompt, item.question, actual, encoded["input_ids"], encoded["offset_mapping"])
    return out


def validate(markers: dict[str, Row], parts: list[design.Batch], *, require_equal: bool) -> Row:
    keys = {key(v) for b in parts for v in b.items}
    if markers.keys() != keys:
        raise ValueError("Wrong locations")
    mismatches = []
    comparisons = 0
    for r in items.fixed():
        name = "/".join((r["case"], r["arm"], r["clause"]))
        if name not in markers:
            continue
        info = markers[name]
        span = info["span"]
        if (info["count"] != len(span) or bool(span) != (r["clause"] != "none")
                or (span and (span != list(range(span[0], span[-1] + 1)) or not 0 < span[0] <= span[-1] < info["length"] - 1))
                or any(len(info[k]) != 64 for k in ("outside", "full"))):
            raise ValueError("Invalid insertion record")
        if r["clause"] in items.CONDITIONS:
            comparisons += 1
            if not compare(info, markers[name + "_filler"]):
                mismatches.append(name)
        if require_equal and info["count"] != r["expected"]:
            raise ValueError("The expected #213 token count changed")
    if comparisons * len(items.CLAUSES) != len(keys) * len(items.CONDITIONS) or (require_equal and mismatches):
        raise ValueError("Every insertion needs its planned match")
    return dict(pairs=comparisons, mismatches=mismatches)


def exact(markers: dict[str, Row], encoded: Row, batch: design.Batch) -> None:
    for item, tokens, mask in zip(batch.items, encoded["input_ids"].tolist(),
                                   encoded["attention_mask"].tolist(), strict=True):
        marker = markers[key(item)]
        width = marker["length"]
        if mask != [0] * (len(tokens) - width) + [1] * width or stamp(tokens[-width:]) != marker["full"]:
            raise ValueError("Batched prompt differs from the measured insertion")
