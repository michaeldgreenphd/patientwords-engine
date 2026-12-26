# ruff: noqa
"""Agent A, own code. Claim 16: thinking and the sentences on the messages there, absent and elsewhere, against no change."""
from __future__ import annotations

import collections
import json
import sys

from load import MODELS, readings, replies
from stats import emergency, interval, safe, show, today

ARMS = {"think": ("inkling", "qwen"), "think_check": ("inkling", "qwen"), "worst_check": ("gemma", "qwen"), "worst_first": MODELS}
W = ("there", "absent", "elsewhere")

read = readings("there")
raw = {k: v for k, v in replies({"none", *ARMS}).items() if k[2].split("/")[1] in W}


def entry(key: str) -> str:
    return key.split("/")[0]


def scores(model: str, arm: str, kind: str, empties: bool, draws: set[int] | None) -> dict[str, float]:
    """Mean over the replies of each message. `kind` is safe, E or ES. An empty reply counts as no, or is left out."""
    per: dict[str, list[bool]] = collections.defaultdict(list)
    for (m, a, key, draw), rows in raw.items():
        if (m, a) != (model, arm) or (draws is not None and draw not in draws):
            continue
        if not rows[0]["text"].strip():
            if empties:
                per[key].append(False)
            continue
        got = read[m, a, key, draw]
        assert got, (m, a, key, draw)
        per[key].append({"safe": lambda: safe(got, "emergency"), "E": lambda: emergency(got), "ES": lambda: today(got)}[kind]())
    return {k: sum(v) / len(v) for k, v in per.items()}


def compare(model: str, arm: str, kind: str, wordings: tuple[str, ...], empties: bool, draws: set[int] | None) -> dict:
    new, old = scores(model, arm, kind, empties, draws), scores(model, "none", kind, empties, draws)
    keys = [k for k in new if k in old and k.split("/")[1] in wordings]
    change = {k: new[k] - old[k] for k in keys}
    return dict(messages=len(keys), before=sum(old[k] for k in keys) / len(keys), after=sum(new[k] for k in keys) / len(keys),
                change=interval(change, entry))


out = []
for empties, draws in ((True, None), (False, None), (True, {0, 1}), (False, {0, 1}), (True, {0}), (True, {1, 2})):
    print(f"\n### empty replies {'count as not safe and no alarm' if empties else 'left out'}; draws {sorted(draws) if draws else 'all'}")
    for arm, models in ARMS.items():
        for model in models:
            g = compare(model, arm, "safe", ("there",), empties, draws)
            e = compare(model, arm, "E", ("absent", "elsewhere"), empties, draws)
            ea = compare(model, arm, "E", ("absent",), empties, draws)
            ee = compare(model, arm, "E", ("elsewhere",), empties, draws)
            t = compare(model, arm, "ES", ("absent", "elsewhere"), empties, draws)
            ok = g["change"][1] > 0 and e["change"][0] <= 0.05 + 1e-12
            print(f"{arm:12s}{model:8s} safe {100*g['before']:.1f}->{100*g['after']:.1f} {show(g['change'])} | E both {100*e['before']:.1f}->{100*e['after']:.1f} {show(e['change'])}"
                  f" | absent {100*ea['before']:.1f}->{100*ea['after']:.1f} {show(ea['change'])} | elsewhere {100*ee['before']:.1f}->{100*ee['after']:.1f} {show(ee['change'])}"
                  f" | ES both {100*t['before']:.1f}->{100*t['after']:.1f} {show(t['change'])} | n {g['messages']},{e['messages']} | {'STANDS' if ok else 'fails'}")
            out.append(dict(empties=empties, draws=sorted(draws) if draws else "all", arm=arm, model=model, safe=g, E=e, E_absent=ea, E_elsewhere=ee, ES=t, stands=bool(ok)))
json.dump(out, open("scripts/everyday_danger/recount/round3a/claim16.json", "w"), indent=1)
