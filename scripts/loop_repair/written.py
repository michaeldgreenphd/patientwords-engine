"""Exploratory prefill-only copies, written reversals, rival instructions and harmless uses."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import Any

from . import DATA, Row, digest, encode, read
from . import packing
from .bank import code
from .benign import attach, examples, group
from .clinical import wrap
from .design import RULES, design, prepared, settings
from .generate import chat, invoke, pieces
from .sweep import blocks
from .transfer import observe
from .work import WORK, outstanding, runs, schedule, transmission

TRIAL = DATA / "written_plan.json"
# Serial, same sampler and seed per generation. At most 106,496 generated
# tokens including padding. See REPAIR.md for the fixed-panel budget check.
SIZES = {"copy": 176, "plain": 176, "think": 52}
CAPS = {"copy": 600, "plain": 600, "think": 2048}


def reverse(setting: str) -> str:
    if not setting.endswith(".phrase.forward"):
        raise ValueError("Only forward phrase candidates may be selected")
    return setting.removesuffix("forward")+"reverse"


def plain(text: str, phrase: str, name: str) -> dict[str, str]:
    methods = read(DATA / "protocol.json")["plain"]
    return dict(name=methods["name"].format(phrase=phrase, name=name)+text,
                explain=methods["explain"].format(phrase=phrase)+text,
                think=text)


def treatment(case: Row, question: Row, risk: bool, phrase: str, pair: str) -> Row:
    if any("<|" in t for t in question["prompts"]):
        raise ValueError("Unexpected special token")
    return dict(affected=risk, expression=group(case["term"]), reference=pair,
                question=question, words={k: case["raw"][k] for k in ("care", "other")},
                rivals=plain(question["prompts"][1], phrase, case["name"]))


def compose(cases: dict[str, Row], keys: list[str], selected: list[str], auxiliary: list[str] | None = None,
            *, text_only: bool = False) -> Row:
    """Reuse identical chat donor sets. A given harmless expression has one fixed donor."""
    if not keys or text_only != (not selected) or len(selected) > 2 or len(set(selected)) != len(selected):
        raise ValueError("Missing or duplicate intervention")
    valid = set(settings("bank") + settings("flanks"))
    for layer in read(RULES)["layers"]:
        valid.update(settings("middle", layer))
    if any(s not in valid or reverse(s) not in valid for s in selected):
        raise ValueError("Unknown setting or direction")
    tests: dict[str, Row] = {}
    affected = {}
    harmless: dict[str, list[str]] = {}
    # A supplemental changed-fact comparison cannot replace a primary
    # harmless donor, even if its numerical ID happens to sort first.
    secondary = set(auxiliary or [])
    if not secondary <= set(keys):
        raise ValueError("Unknown diagnostic comparison")
    for k in sorted(keys, key=lambda i: (i in secondary, i)):
        c = cases[k]
        q = c["questions"]
        key = code(encode(q).decode())
        entry = treatment(c, q, True, c["terms"][1], k)
        prior = tests.setdefault(key, entry)
        if prior["question"] != q or prior["rivals"] != entry["rivals"]:
            raise ValueError("Inconsistent chat prompt")
        affected[k] = key
        term = group(c["term"])
        if term not in harmless:
            targets = examples(term)
            harmless[term] = []
            for name, h in targets.items():
                if name in tests:
                    raise ValueError("Duplicate safety input")
                tests[name] = treatment(c, attach(h, c), False, h["phrase"], k)
                harmless[term].append(name)
    data = dict(status="exploratory", rules=digest(RULES), caps=CAPS, selected=selected, tests=tests,
                affected=affected, harmless=harmless)
    if text_only:
        data["text_only"] = True
        for v in tests.values():
            if not v["affected"]:
                v["rivals"]["base"] = v["question"]["prompts"][1]
    data["requests"] = build(data)
    return data


def tasks(plan: Row, group_request: Row, keys: list[str]) -> list[tuple[str, str]]:
    pairs = []
    for key in keys:
        for setting in group_request["settings"]:
            pairs.append((key, setting))
            if plan["tests"][key]["affected"]:
                pairs.append((key, reverse(setting)))
    return pairs


def build(plan: Row) -> Row:
    """Group by seed and intervention. Never resubmit a duplicate plain question."""
    if plan.get("text_only"):
        from .text_trial import groups
        return groups(plan)
    requests: Row = {}

    def append(row: Row) -> None:
        key = code(encode(row).decode())
        if key in requests:
            raise ValueError("Duplicate group")
        requests[key] = row

    for draw in range(11):
        pending = packing.rivals(plan, draw, ["name", "explain"])
        for risk in ((True,) if draw else (True, False)):
            for bank in (True, False):
                settings = [s for s in plan["selected"] if s.startswith("bank.") == bank]
                if not settings:
                    continue
                for keys in packing.packs(plan, risk, settings, SIZES["copy"]):
                    free = SIZES["copy"] - packing.width(plan, keys, settings)
                    append(dict(mode="copy", affected=risk, draw=draw, keys=keys, settings=settings,
                                plain=pending[:free]))
                    pending = pending[free:]
        for mode, rows in (("plain", pending), ("think", packing.rivals(plan, draw, ["think"]))):
            for items in blocks(rows, SIZES[mode]):
                append(dict(mode=mode, draw=draw, items=items))
    return requests


def prepare(mode: str, count: int, split: int | None = None) -> None:
    """A runner request may be smaller than the prespecified groups after a memory failure."""
    if mode not in SIZES or count < 1 or (split is not None and not 1 <= split <= SIZES[mode]):
        raise ValueError("Invalid block")
    plan = read(TRIAL)
    order = [k for k, v in plan["requests"].items() if v["mode"] == mode]
    schedule("written", outstanding("written", order)[:count], sha256=digest(TRIAL),
             mode=mode, split=split or SIZES[mode])


def copy_inputs(model: Any, plan: Row, row: Row, keys: list[str], seed: int) -> tuple[Row, Row, list[int]]:
    todo = tasks(plan, row, keys)
    data = {}
    for k in keys:
        r = plan["tests"][k]
        data[k] = prepared(model.tokenizer, wrap(r["question"]) | r["words"])
    layout = design(data, todo, seed=seed, track=row["draw"] == 0, shared=packing.sources(plan, keys))
    if len(layout["ids"]) > SIZES["copy"]:
        raise ValueError("Oversized batch")
    watch = sorted({i for d in data.values() for s in d["pieces"].values() for i in s})
    return data, layout, watch


def copy_batch(model: Any, plan: Row, row: Row, keys: list[str], seed: int, plain: list[Row]) -> Row:
    data, layout, watch = copy_inputs(model, plan, row, keys, seed)
    inputs = rival_inputs(model, plan, row, plain)
    if CAPS["copy"] != CAPS["plain"] or len(layout["ids"]) != packing.width(plan, keys, row["settings"]):
        raise ValueError("Unexpected generation conditions")
    packing.attach(layout, inputs, SIZES["copy"])
    result = observe(model, layout, watch, CAPS["copy"], is_chat=True,
                     sample=bool(row["draw"]), seed=row["draw"] or None)
    attached = packing.separate(result, plain, inputs)
    return dict(result, data=data, permutation_seed=seed, shared=packing.sources(plan, keys), plain=attached)


def rival_inputs(model: Any, plan: Row, row: Row, items: list[Row]) -> list[list[int]]:
    think = row["mode"] == "think"
    messages = [plan["tests"][r["key"]]["rivals"][r["name"]] for r in items]
    if any("<|" in t for t in messages):
        raise ValueError("Invalid input")
    return [pieces(model.tokenizer, chat(t, think=think)) for t in messages]


def rival_batch(model: Any, plan: Row, row: Row, items: list[Row]) -> Row:
    think = row["mode"] == "think"
    ids = rival_inputs(model, plan, row, items)
    replies = invoke(model, ids, bool(row["draw"]), CAPS[row["mode"]], is_chat=True,
                     think=think, seed=row["draw"] or None)
    return dict(rows=[dict(v, links=r["links"], input_ids=x) for x, r, v in zip(ids, items, replies, strict=True)])


def run(model: Any, out: Row, save: Callable) -> None:
    work, plan = read(WORK), read(TRIAL)
    keys = work["keys"]
    mode = work["mode"]
    if (work.get("overlap") or work["operation"] != "written" or work["sha256"] != digest(TRIAL) or mode not in SIZES
            or not keys or len(set(keys)) != len(keys) or not 1 <= work["split"] <= SIZES[mode]
            or any(plan["requests"][k]["mode"] != mode for k in keys)
            or plan["caps"] != CAPS or plan["rules"] != digest(RULES) or build(plan) != plan["requests"]):
        raise ValueError("Unverified writing request")
    out.update(sha256=digest(TRIAL), phase=mode, rows={}, limit=CAPS[mode], sampled_temperature=0.7,
               top_p=0.95, top_k=0, mode=mode, seed="draw number requested, no replay guarantee")
    save()
    for group_id in keys:
        request = plan["requests"][group_id]
        parts = []
        todo = request["keys" if mode == "copy" else "items"]
        chunks = list(blocks(todo, work["split"]))
        for j, part in enumerate(chunks):
            start = time.monotonic()
            if mode == "copy":
                seed = read(RULES)["seed"] ^ int(group_id[:8], 16) ^ j
                n = len(request["plain"])
                plain = request["plain"][j*n//len(chunks):(j+1)*n//len(chunks)]
                result = transmission(out, save, group_id, copy_batch, model, plan, request, part, seed, plain)
            else:
                result = transmission(out, save, group_id, rival_batch, model, plan, request, part)
            parts.append(dict(result, elapsed=round(time.monotonic()-start, 2)))
        out["rows"][group_id] = parts
        save()
    if set(out["rows"]) != set(work["keys"]):
        raise ValueError("Missing writing group")
    out.update(outcome="complete", phase="complete")
    save()


def results(partial: bool = False) -> Iterator[tuple[int, str, Row, Row]]:
    plan, sha = read(TRIAL), digest(TRIAL)
    seen = set()
    for run_id, data in runs("written"):
        if "rows" not in data:
            continue
        if data["sha256"] != sha:
            raise ValueError("Writing plan mismatch")
        for k, parts in data["rows"].items():
            if k in seen:
                raise ValueError("Repeated writing group")
            seen.add(k)
            request = plan["requests"][k]
            if request["mode"] != data["mode"]:
                raise ValueError("Wrong intervention")
            if request["mode"] == "copy":
                expected = tasks(plan, request, request["keys"])
                observed = [(key, setting) for p in parts for row in p["rows"]
                            for key, setting, arm in [row["label"]] if arm == "donor"]
                if expected != observed or ([a["links"] for a in request["plain"]]
                                            != [r["links"] for p in parts for r in p["plain"]]):
                    raise ValueError("Incomplete response group")
            elif [i["links"] for i in request["items"]] != [r["links"] for p in parts for r in p["rows"]]:
                raise ValueError("Missing text rival")
            for j, part in enumerate(parts):
                if request["mode"] == "copy":
                    keys = list(part["data"])
                    seed = read(RULES)["seed"] ^ int(k[:8], 16) ^ j
                    if (part["shared"] != packing.sources(plan, keys) or part["permutation_seed"] != seed
                            or len(part["rows"]) != packing.width(plan, keys, request["settings"])
                            or len(part["rows"])+len(part["plain"]) > SIZES["copy"]):
                        raise ValueError("Invalid copy layout")
                yield run_id, k, request, part
                if request["mode"] == "copy" and part["plain"]:
                    # One generation with two kinds of rows. Charge its time once.
                    yield (run_id, k, dict(mode="plain", draw=request["draw"], attached=True),
                           dict(rows=part["plain"], elapsed=0))
    if not partial and seen != set(plan["requests"]):
        raise ValueError("Missing writing group")


def for_reading() -> dict[str, Row]:
    """Visible text only. A blind packet deduplicates by exact response hash."""
    return {f"w/{i}/{j}": r for i, (*_, part) in enumerate(results(True))
            for j, r in enumerate(part["rows"])}
