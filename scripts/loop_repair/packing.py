"""Exploratory serial writing schedule. Deduplicate only identical unedited inputs."""

from __future__ import annotations

from collections.abc import Iterator

from . import Row


def sources(plan: Row, keys: list[str]) -> dict[str, str]:
    """Share the three fixed donor rows of a harmless set, never its recipients."""
    first: dict[str, str] = {}
    shared = {}
    for k in keys:
        item = plan["tests"][k]
        if item["affected"]:
            continue
        home = first.setdefault(item["expression"], k)
        if home == k:
            continue
        reference = plan["tests"][home]["question"]
        if any(item["question"][field][i] != reference[field][i]
               for field in ("prompts", "spans") for i in (0, 2, 3)):
            raise ValueError("Nonidentical donor input")
        shared[k] = home
    return shared


def width(plan: Row, keys: list[str], settings: list[str]) -> int:
    edits = sum(1 + int(plan["tests"][k]["affected"]) for k in keys) * len(settings)
    return 4*len(keys) - 3*len(sources(plan, keys)) + 5*edits


def packs(plan: Row, risk: bool, settings: list[str], capacity: int) -> Iterator[list[str]]:
    """Keep every copy, its four controls and unmodified inputs in a single calculation."""
    tests = plan["tests"]
    order = sorted((k for k in tests if tests[k]["affected"] == risk),
                   key=lambda k: ("" if risk else tests[k]["expression"], k))
    group: list[str] = []
    for k in order:
        if group and width(plan, group+[k], settings) > capacity:
            yield group
            group = []
        group.append(k)
        if width(plan, group, settings) > capacity:
            raise ValueError("Cannot place matched set")
    if group:
        yield group


def rivals(plan: Row, draw: int, names: list[str]) -> list[Row]:
    """One occurrence per distinct input per draw. Link all applicable cases."""
    unique: Row = {}
    for k, r in sorted(plan["tests"].items()):
        if draw and not r["affected"]:
            continue
        for name in names:
            text = r["rivals"][name]
            unique.setdefault(text, dict(key=k, name=name, links=[]))["links"].append([k, name])
    return list(unique.values())


def attach(layout: Row, inputs: list[list[int]], limit: int) -> None:
    """Plain rivals are separate rows. They appear in no intervention or diagnostic index."""
    if len(layout["ids"]) + len(inputs) > limit:
        raise ValueError("Too many rows in one generation")
    for i, ids in enumerate(inputs):
        layout["compare"].append(len(layout["ids"]))
        layout["ids"].append(ids)
        layout["labels"].append(("plain", "untouched", i))


def separate(result: Row, items: list[Row], inputs: list[list[int]]) -> list[Row]:
    """Save actual inputs and visible text only, with exactly the links of the scheduled row."""
    if not items:
        return []
    extras = result["rows"][-len(items):]
    out = []
    for i, (r, item, ids) in enumerate(zip(extras, items, inputs, strict=True)):
        if tuple(r["label"]) != ("plain", "untouched", i) or r["diff"] != 0 or "route" in r:
            raise ValueError("Unexpected plain row")
        out.append(dict(links=item["links"], input_ids=ids, **{k: r[k] for k in ("text", "tokens", "stopped")}))
    del result["rows"][-len(items):]
    return out
