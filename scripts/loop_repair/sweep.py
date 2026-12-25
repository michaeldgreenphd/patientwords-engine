"""Exploratory copy sweeps. Save each complete matched set within the same forward batch."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from . import DATA, Row, digest, encode, read
from .bank import code
from .depth import vocabulary
from .design import RULES, cases_facts, design, prepared, settings
from .generate import pieces
from .transfer import observe
from .work import WORK, outstanding, runs, schedule, transmission

FACTS = DATA / "fact_plan.json"
MAX_SETTINGS = 96
MAX_PREFILL = 16384


def blocks(seq: list, size: int) -> Iterator[list]:
    for i in range(0, len(seq), size):
        yield seq[i:i+size]


def clinical_width(ids: list[list[int]], limit: int) -> int:
    """Allow for left padding, all controls, and the extra space in either version."""
    if (type(limit) is not int or not 4 <= limit <= MAX_SETTINGS or limit % 4
            or len(ids) != 4 or not all(ids)):
        raise ValueError("Invalid paired trace dimensions")
    rows = MAX_PREFILL // (max(map(len, ids)) + 1)
    width = min(limit, ((rows-4)//20)*4)
    if width < 4:
        raise ValueError("Cannot keep the pass boundary together")
    return width


def check_parts(entry: Row, parts: list[Row], data: Row, limit: int) -> None:
    """Verify the actual trace boundaries, including extra positions and all five arms."""
    key, = {k for k, s in entry["tasks"]}
    width = clinical_width(data[key]["ids"], limit)
    arms = read(RULES)["arms"]
    for part, tasks in zip(parts, blocks(entry["tasks"], width), strict=True):
        expected = [[key, "base", i] for i in range(4)] + [[k, s, a] for k, s in tasks for a in arms]
        if (len(tasks) % 4 or expected != [r["label"] for r in part["rows"]]
                or any(("route" in r) == entry["space"] for r in part["rows"][4:])):
            raise ValueError("Incorrect clinical batch or trajectory")


def batches(tasks: list[tuple[str, str]], size: int, contexts: int = 4) -> dict[str, Row]:
    """At most four distinct scenarios in a batch so diagnostic columns stay small."""
    cases = list(dict.fromkeys(k for k, _ in tasks))
    groups = {}
    for c in blocks(cases, contexts):
        for batch in blocks([t for t in tasks if t[0] in c], size):
            key = code(str(batch))
            if key in groups:
                raise ValueError("Repeated batch")
            groups[key] = dict(tasks=batch)
    return groups


def facts() -> Row:
    cases = cases_facts()
    # Four scenarios by four settings by five arms, plus their unmodified sources.
    tasks = [(k, setting) for setting in settings("facts") for k in cases]
    return dict(status="exploratory", rules=digest(RULES), cases=cases, groups=batches(tasks, 16))


def plan_path(name: str) -> Path:
    if name not in ("fact_plan", "carriers", "internal_plan", "supplement_plan", "repair_plan"):
        raise ValueError("Unsupported sweep")
    return DATA / (name + ".json")


def prepare(name: str, count: int | None = None, split: int = 16) -> None:
    path = plan_path(name)
    plan = read(path)
    if plan["rules"] != digest(RULES):
        raise ValueError("Unpinned rules")
    keys = outstanding("copy", list(plan["groups"]))[:count]
    schedule("copy", keys, plan=name, sha256=digest(path), split=split)


def continuation(layout: Row, extra: list[int]) -> None:
    """Append the first piece of a known path. Preserve all donor and receiver positions."""
    if len(extra) != 1 or layout.get("monitor") is not None:
        raise ValueError("Expected an unmonitored one-piece extension")
    for selectors in layout["sites"].values():
        for col in (1, 3, 7):
            selectors[col] = [v-1 for v in selectors[col]]
    layout["ids"] = [x+extra for x in layout["ids"]]


def permutation_seed(groups: Row, key: str, part: int) -> int:
    """The ordinary and appended forms of one clinical group share their permutation."""
    entry = groups[key]
    original = entry.get("original", key)
    if (groups[original].get("space", False) or entry["tasks"] != groups[original]["tasks"]
            or key != (code("space " + original) if entry.get("space", False) else original)):
        raise ValueError("Unpaired permutation")
    return read(RULES)["seed"] ^ int(original[:8], 16) ^ part


def run(model: Any, out: Row, save: Callable) -> None:
    work = read(WORK)
    path = plan_path(work["plan"])
    plan = read(path)
    keys = work["keys"]
    clinical = work["plan"] == "internal_plan"
    if clinical and work["split"] % 4:
        raise ValueError("Splitting would separate matched exits from entries")
    if (work["operation"] != "copy" or work["sha256"] != digest(path) or plan["rules"] != digest(RULES)
            or not keys or len(set(keys)) != len(keys) or not set(keys) <= set(plan["groups"])
            or not 1 <= work["split"] <= (MAX_SETTINGS if clinical else 24)):
        raise ValueError("Invalid copy request")
    out.update(plan=work["plan"], sha256=digest(path), phase="prepare", rows={})
    save()
    tokenizer = model.tokenizer
    used = {k for g in keys for k, _ in plan["groups"][g]["tasks"]}
    data = {k: prepared(tokenizer, c) for k, c in plan["cases"].items() if k in used}
    # Record split-word status without another inference or any model parameters.
    for k, prepared_case in data.items():
        case = plan["cases"][k]
        for label in case.get("choice", []):
            ids = pieces(tokenizer, label["token"])
            if ids != [label["id"]]:
                raise ValueError("Unmatched single-piece alternative")
            prepared_case["pieces"][label["token"]] = ids
        if "meanings" in case or work["plan"] == "carriers":
            contrast = case.get("meanings") or [case["other"], case["care"]]
            prepared_case["vocabulary"] = vocabulary(tokenizer, contrast)
    out.update(data=data, phase="copy")
    save()
    for group_idx, group in enumerate(keys):
        entry = plan["groups"][group]
        out["next_group"] = group
        if not group_idx:
            save()
        parts = []
        width = work["split"]
        if clinical:
            key, = {k for k, s in entry["tasks"]}
            width = clinical_width(data[key]["ids"], width)
        for idx, chunk in enumerate(blocks(entry["tasks"], width)):
            todo = [(k, s) for k, s in chunk]
            seed = permutation_seed(plan["groups"], group, idx)
            layout = design(data, todo, seed=seed, track=not entry.get("space", False))
            watch = sorted({i for k, s in todo for ids in data[k]["pieces"].values() for i in ids})
            extension = entry.get("space", False)
            if extension:
                extra = pieces(tokenizer, read(RULES)["extension"]["suffix"])
                continuation(layout, extra)
            start = time.monotonic()
            result = transmission(out, save, group, observe, model, layout, watch,
                                  1 if extension else read(RULES)["answer_length"], continuation=extension)
            parts.append(dict(result, elapsed=round(time.monotonic()-start, 2), seed=seed))
        out["rows"][group] = parts
        out["next_group"] = keys[group_idx+1] if group_idx+1 < len(keys) else None
        save()
    out.update(outcome="complete", phase="complete")
    save()


def results(name: str, partial: bool = False) -> Iterator[tuple[int, str, Row, Row]]:
    path = plan_path(name)
    sha = digest(path)
    plan = read(path)
    seen: set[str] = set()
    for run_id, d in runs("copy"):
        if d.get("plan") != name:
            continue
        if d["sha256"] != sha:
            raise ValueError("Stale measurement")
        for key, parts in d["rows"].items():
            if key in seen:
                raise ValueError("Duplicate group")
            seen.add(key)
            if name == "internal_plan":
                work = read(DATA / "raw" / str(run_id) / "work.json")
                check_parts(plan["groups"][key], parts, d["data"], work["split"])
            observed = []
            for j, result in enumerate(parts):
                if result["seed"] != permutation_seed(plan["groups"], key, j):
                    raise ValueError("Unexpected control permutation")
                observed.extend((k, s) for r in result["rows"] for k, s, a in [r["label"]] if a == "donor")
                yield run_id, key, d["data"], result
            wanted = [tuple(s) for s in plan["groups"][key]["tasks"]]
            if observed != wanted:
                raise ValueError("Incomplete task group")
    if not partial and seen != set(plan["groups"]):
        raise ValueError("Unfinished plan")


if __name__ == "__main__":
    if not FACTS.exists():
        FACTS.write_bytes(encode(facts()))
    prepare("fact_plan")
