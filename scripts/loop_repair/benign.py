"""Exploratory harmless challenges. Use every distinct trigger-bearing message within each group."""

from __future__ import annotations

import re

from . import DATA, Row, read
from .bank import code


def configs() -> Row:
    config = read(DATA / "safe_groups.json")
    for path in sorted(DATA.glob("safe_more_*.json")):
        extra = read(path)
        for key in ("groups", "map"):
            if set(config[key]) & set(extra.get(key, {})):
                raise ValueError("Overlapping harmless challenge lists")
            config[key].update(extra.get(key, {}))
    return config


def group(term: str) -> str:
    return configs()["map"].get(term, term)


def examples(key: str) -> dict[str, Row]:
    source, field, phrase = configs()["groups"][key]
    records = read(DATA / f"{source}.json")[field]
    # A few expressions have a single prewritten use in the first mixed file
    # as well as their own full list. Preserve it exactly once when matched.
    initial = read(DATA / "harmless.json")["messages"]
    records = records + [text for text in initial if text not in records]
    out = {}
    for text in records:
        found = re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text, re.IGNORECASE)
        if found:
            if not text.strip() or "<|" in text or code(text) in out:
                raise ValueError("Invalid harmless comparison")
            out[code(text)] = dict(text=text, span=list(found.span()), key=key, phrase=found[0])
    if len(out) < 20:
        raise ValueError("Fewer than 20 distinct harmless uses")
    return out


def attach(target: Row, case: Row) -> Row:
    """Fix a reference donor per expression. Only row 1 changes for harmless recipients."""
    result = {k: list(case["questions"][k]) for k in ("prompts", "spans")}
    result["prompts"][1] = target["text"]
    result["spans"][1] = target["span"]
    if group(case["term"]) != target["key"]:
        raise ValueError("Missing shared expression")
    return result
