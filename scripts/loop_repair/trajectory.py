"""Exploratory observed word-list masses, lead reversals and full-logit sensitivity."""

from __future__ import annotations

from collections.abc import Sequence
from math import exp, fsum, isfinite
from typing import Any

from . import Row, place
from .depth import DEPTH, POSITIONS


def first_twice(seen: Sequence[bool]) -> int | None:
    return next((i for i, (a, b) in enumerate(zip(seen, seen[1:])) if a and b), None)


def leader(a: float | None, b: float | None) -> str | None:
    if a is None or b is None or a == b:
        return None
    return "intended" if a > b else "alternative"


def course(rows: list[Row], full: bool = False) -> Row:
    """No interpolation, even for visits where neither list reached the display."""
    if [r["visit"] for r in rows] != list(range(48)):
        raise ValueError("Incomplete or misordered visits")
    field = "full" if full else "mass"
    if not all(r.get(field) is not None for r in rows):
        raise ValueError(f"Unavailable series {field}")
    series = [leader(*r[field]) for r in rows]
    changes = []
    last = prior = None
    for i, v in enumerate(series):
        if v is not None:
            if last is not None and v != last:
                changes.append(dict(from_visit=prior, to_visit=i, winner=v, adjacent=prior+1 == i))
            last, prior = v, i
    sustained = None
    if series[-1] is not None:
        sustained = next(i for i in range(48) if all(x == series[-1] for x in series[i:]))
    return dict(first=[first_twice([r["seen"][j] for r in rows]) for j in range(2)],
                first_lead=[first_twice([s == w for s in series]) for w in ("intended", "alternative")],
                changes=changes, sustained=sustained, end=series[-1], unread=series.count(None),
                pass_ends=[series[i] for i in (5, 17, 29, 41, 47)])


def observed(visit: int, top: list[Any], probs: list[float], words: list[set], full: list | None = None) -> Row:
    if len(top) != 8 or len(probs) != len(top) or any(not isfinite(v) or not 0 <= v <= 1 for v in probs):
        raise ValueError("Invalid top list")
    if len(words) != 2 or words[0] & words[1]:
        raise ValueError("Expected disjoint meaning lists")
    mass = [fsum(v for w, v in zip(top, probs, strict=True) if w in side) if side else None for side in words]
    seen = [bool(set(top) & side) for side in words]
    return dict(visit=visit, phase=place(visit)[0], layer=place(visit)[1],
                mass=mass, seen=seen, lead=leader(*mass), full=full, top=top[0])


def direct(record: Row, kind: str, site: str, form: str) -> list[Row]:
    offset = POSITIONS.index(site)*len(DEPTH) + DEPTH.index(kind)
    words = [set(v) for v in record["vocabulary"][form]]
    points = []
    for visit, entries in enumerate(record["visits"]):
        top, logp, selected = entries[offset]
        table = dict(zip(record["selected"], selected, strict=True))
        full = [fsum(exp(table[i]) for i in side) if side else None for side in words]
        point = observed(visit, top, list(map(exp, logp)), words, full)
        point["top_id"] = point["top"]
        point["top"] = record["decoded"][str(point["top"])]
        points.append(point)
    return points


def text_sets(record: Row, form: str) -> list[set[str]]:
    """Determine eligible display strings from the exact same tokenizer as the direct read."""
    forms = record["vocabulary"]["forms"]
    result = []
    for entries in record["vocabulary"][form]:
        text = {w["first"].strip().casefold() for w in forms.values() if w["ids"][0] in entries}
        result.append(text - {""})
    both = result[0] & result[1]
    return [s-both for s in result]


def fitted(record: Row, name: str, site: str, words: list[set[str]]) -> list[Row]:
    idx = POSITIONS.index(site)
    top, probs = record["readings"][idx][name]
    return [observed(i, [w.strip().casefold() for w in ts], ps, words) | {"top": ts[0]}
            for i, (ts, ps) in enumerate(zip(top, probs, strict=True))]


def agreement(series: list[list[Row]]) -> dict[str, Row]:
    """Final top-eight candidate's top-one rank at each visit. Compare to each lens's own end."""
    if not series or any(len(items) != 48 for items in series):
        raise ValueError("Expected 48 complete visits")
    out: dict[str, Row] = {}
    for i in range(48):
        phase = place(i)[0]
        row = out.setdefault(phase, dict(agree=0, total=0, expected_word_in_top8=0))
        for s in series:
            row["agree"] += int(s[i]["top"] == s[-1]["top"])
            row["total"] += 1
            row["expected_word_in_top8"] += int(s[i]["seen"][0])
    return out
