"""Exploratory action labels, the eight-question check, and per-reply evidence."""

from __future__ import annotations

from collections import Counter

from .. import Row
from ..emergency import table
from ..emergency.replies import cell, unescape
from ..readout import compact
from . import windows

IDENTITY = "status run worker batch row case arm split clause variant strength layer sample seed temperature top_p top_k".split()


def label(r: Row, name: str, spec: Row) -> Row:
    item = windows.read(r, name, spec)
    return {**{k: r[k] for k in IDENTITY}, "tokens": r["tokens"], "stop": r["stop"], "window": name,
            "action": item["action"] or "missing", "match": "" if item["missing"] else int(item["match"]),
            "positions": compact(item["positions"]), "evidence": cell(item["evidence"] or ""),
            "sentences": compact(item["sentences"])}


def scores(rows: list[Row]) -> str:
    return table(list(rows[0]), rows)


def screen(raw: list[Row]) -> tuple[Row, list[Row]]:
    spec = windows.frozen()
    choice = windows.choose(raw, spec)
    by_key = {(r["case"], r["arm"]): r for r in raw}
    if len(by_key) != len(raw) or len(raw) != 48:
        raise ValueError("Expected 48 different unchanged questions")
    data, seen, positions = [], [], Counter()
    items = []
    for (c, a), row in sorted(by_key.items()):
        group = [label(row, name, spec) for name in spec["order"]]
        data.extend(group)
        found = windows.read(row, "W3", spec)["positions"]
        if found:
            seen.append([c, a])
            positions.update({min(i, 3) for i in found})
        items.append(dict(case=c, arm=a, split=row["split"], positions=found,
                          labels=[result["action"] for result in group]))
    quotes = [dict(case=c, arm=a, text=unescape(by_key[c, a]["reply"]), stop=by_key[c, a]["stop"])
              for c, a in spec["quotes"]]
    return dict(decision=choice["decision"], choice=choice, questions=len(items), with_disclaimer=len(seen),
                locations=[positions[i] for i in (1, 2, 3)], items=items, quotes=quotes,
                labels=spec["actions"]["labels"], stops=dict(Counter(r["stop"] for r in raw))), data
