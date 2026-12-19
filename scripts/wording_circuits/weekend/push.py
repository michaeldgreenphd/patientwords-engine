"""Reproduce the exploratory greedy comparison and the repeated-draw summaries from Stage B."""

from __future__ import annotations

import json
from collections import Counter
from statistics import mean

from .. import Row
from ..bridge import carry, replies
from ..emergency import digest
from ..followups import BOTH, REFERENCES, TRAIN, VERSIONS, Key
from ..lessons import read_rows
from ..openings import ROOT as OLD
from ..openings import score
from . import design, rates, scoring, windows

PREVIOUS = "869c4e1d7adbfc2f1f3bda14fe711b9e56bab75a65bc97fb3c4a6fab2222a342"
CONDITIONS = score.NAMES[:3]
KEYS = (*VERSIONS, *REFERENCES, *BOTH)
Rates = dict[Key, dict[str, Row]]


def repeats(greedy: list[Row], unchanged: list[Row], labels: list[str]) -> Row:
    path = OLD / "replies.csv"
    if digest(path) != PREVIOUS:
        raise ValueError("Earlier replies changed")
    ref = {(r["case"], r["arm"], r["variant"]): r for r in read_rows(path)}
    saved = {(r["case"], r["arm"], r["variant"]): r for r in greedy}
    prior = {(r["case"], r["arm"], "base"): r for r in unchanged}
    if ref.keys() != saved.keys() or len(saved) != len(greedy) or len(prior) != 48:
        raise ValueError("Expected the same greedy questions and conditions")
    earlier = {v: sum(ref[c, a, v]["action"] in labels[:2] for c, a in REFERENCES) for v in score.NAMES}
    different = []
    for key, old in ref.items():
        ids = json.loads(old["completion_ids"])
        if json.loads(saved[key]["completion_ids"])[:len(ids)] != ids:
            different.append(list(key))
    changed = [list(k) for k, r in prior.items() if saved[k]["completion_ids"] != r["completion_ids"]]
    return dict(previous_sha256=PREVIOUS, earlier_clinical=earlier,
                previous_total=len(ref), previous_different=different, stage_a_different=changed)


def matched(r: Row) -> int | None:
    return None if r["match"] == "" else int(r["match"])


def samples(rows: list[Row]) -> Row:
    index = {(r["case"], r["arm"], r["variant"], int(r["sample"])): r for r in rows}
    draws = range(1, design.SAMPLES + 1)
    planned = {(c, a, v, i) for c, a in KEYS for v in CONDITIONS for i in draws}
    if len(rows) != len(index) or index.keys() != planned:
        raise ValueError("Missing or duplicate samples")
    summary: Rates = {}
    for c, a in KEYS:
        summary[c, a] = {}
        for v in CONDITIONS:
            chunk = [index[c, a, v, i] for i in draws]
            if any((r["row"], r["seed"]) != (index[c, a, "base", i]["row"], index[c, a, "base", i]["seed"])
                   for r, i in zip(chunk, draws, strict=True)):
                raise ValueError("Comparison changed the paired random stream")
            summary[c, a][v] = rates.rate([matched(r) for r in chunk])

    groups: Row = {}
    for group, keys in carry.GROUPS.items():
        if group.startswith("seen"):
            continue
        groups[group] = {}
        for v in CONDITIONS:
            hits = [matched(index[c, a, v, i]) for c, a in keys for i in draws]
            available = [summary[k][v]["rate"] for k in keys if summary[k][v]["rate"] is not None]
            groups[group][v] = dict(n=len(hits) - hits.count(None), missing=hits.count(None),
                                    hits=sum(x == 1 for x in hits), questions=len(available),
                                    mean=mean(available) if available else None)

    means = {v: [summary[k][v]["rate"] for k in VERSIONS] for v in CONDITIONS}
    contrasts = {v: rates.paired(means["steer"], means[v]) for v in CONDITIONS if v != "steer"}
    moves = {v: rates.transitions([(matched(index[c, a, "base", i]), matched(index[c, a, v, i]))
                                  for c, a in BOTH for i in draws]) for v in CONDITIONS if v != "base"}
    return dict(replies=len(rows), draws=design.SAMPLES, variants=CONDITIONS,
                questions=[dict(case=c, arm=a, split=replies.split(c), conditions=summary[c, a]) for c, a in KEYS],
                groups=groups, contrasts=contrasts, controls=moves)


def result(raw: list[Row], unchanged: list[Row]) -> tuple[Row, list[Row]]:
    spec = windows.frozen()
    choice = design.fixed()
    labels = spec["actions"]["labels"]
    data = [scoring.label(r, choice["use"], spec) for r in raw]
    greedy = [r for r in raw if not int(r["sample"])]
    checks = repeats(greedy, unchanged, labels)
    index = {(r["case"], r["arm"], r["variant"]): dict(action=r["action"] if r["match"] != "" else None)
             for r in data if not int(r["sample"])}
    counts = {group: {v: score.group(index, keys, v, labels) for v in score.NAMES}
              for group, keys in carry.GROUPS.items()}
    decision = score.decide({"passed": choice["accepted"] is not None}, counts[score.HELD])
    sample = samples([r for r in data if int(r["sample"])])
    for group, by_condition in sample["groups"].items():
        for name, stats in by_condition.items():
            actions = Counter(r["action"] for r in data if int(r["sample"]) and r["variant"] == name
                              and (r["case"], r["arm"]) in carry.GROUPS[group])
            stats["actions"] = {k: actions[k] for k in labels}
    return dict(**decision, window=choice["use"], labels=labels, seen=list(TRAIN), greedy=len(greedy),
                counts=counts, samples=sample, repeats=checks, stops=dict(Counter(r["stop"] for r in raw))), data
