"""Compare exploratory strength and site edits. Fluency warnings never change action labels."""

from __future__ import annotations

import json
from itertools import groupby

from .. import Row
from ..emergency.replies import unescape
from ..followups import BOTH, LAYER, VERSIONS
from ..rules import groups
from . import design, rates, scoring, windows
from .push import matched

GROUPS = {"held-out everyday": VERSIONS, "controls": BOTH}
VARIANTS = ("steer", str(design.DRAWS[0]))


def warning(ids: list[int], text: str) -> Row:
    longest = max((len(list(g)) for _, g in groupby(ids)), default=0)
    other = sum(not ch.isalpha() for ch in text)
    repeat = longest > 8
    symbols = other * 10 > 3 * len(text)
    return dict(longest_run=longest, characters=len(text), nonletters=other, repeat=int(repeat),
                symbols=int(symbols), both=int(repeat and symbols), flagged=int(repeat or symbols), empty=int(not text))


def checked(row: Row, window: str, spec: Row) -> Row:
    item = scoring.label(row, window, spec)
    ids = json.loads(row["completion_ids"])
    if row["stop"] == "turn":
        ids = ids[:-1]
    detail = json.loads(row["detail"])
    return dict(item, **warning(ids, unescape(row["reply"])), anchor=detail["phrase"],
                start=detail["token"], padded_start=detail["padded"], edited_from=row["position"])


def counts(observed: list[Row]) -> Row:
    values = [matched(r) for r in observed]
    return dict(n=len(values), matches=sum(v == 1 for v in values), missing=values.count(None),
                **{k: sum(row[k] for row in observed) for k in ("repeat", "symbols", "both", "flagged", "empty")})


def result(raw: list[Row], earlier: list[Row]) -> tuple[Row, list[Row]]:
    spec = windows.frozen()
    window = design.fixed()["use"]
    data = [checked(r, window, spec) for r in raw]
    index = {(r["case"], r["arm"], r["variant"], int(r["layer"]), float(r["strength"])): r for r in data}
    if len(index) != len(raw) or len(index) != 336:
        raise ValueError("Each dose and site needs 28 distinct questions for each direction")
    curve = []
    sites = [(LAYER, strength) for strength in design.STRENGTHS] + [(design.EARLY, 1.5)]
    for layer, strength in sites:
        for v in VARIANTS:
            tallies = {}
            for group, keys in GROUPS.items():
                observations = [index[c, a, v, layer, strength] for c, a in keys]
                tallies[group] = counts(observations)
                if layer == design.EARLY:
                    pairs = [(matched(index[c, a, v, LAYER, 1.5]), matched(index[c, a, v, layer, strength]))
                             for c, a in keys]
                    tallies[group]["changes"] = rates.transitions(pairs)
            total = counts([r for r in data if int(r["layer"]) == layer
                            and float(r["strength"]) == strength and r["variant"] == v])
            curve.append(dict(layer=layer, strength=strength, variant=v, total=total, by_group=tallies))

    spans = []
    for c, subset in groups(raw, "case").items():
        for a, rows in groups(subset, "arm").items():
            if len({r["detail"] for r in rows}) != 1 or len({r["input_length"] for r in rows}) != 1:
                raise ValueError("Question location changed across edits")
            spans.append(dict(case=c, arm=a, length=int(rows[0]["input_length"]), **json.loads(rows[0]["detail"])))

    previous = {(r["case"], r["arm"], r["variant"]): r for r in earlier if not int(r["sample"])}
    changes = []
    repeated = 0
    for r in raw:
        if int(r["layer"]) == LAYER and float(r["strength"]) == 1.5:
            key = (r["case"], r["arm"], r["variant"])
            if key in previous:
                repeated += 1
                if r["completion_ids"] != previous[key]["completion_ids"]:
                    changes.append(list(key))
    return dict(decision="undecided", descriptive_only=True, window=window, curve=curve, spans=spans,
                repeated=repeated, different=changes), data
