"""Exploratory rate differences and paired situation resampling. A question never becomes a new situation."""

from __future__ import annotations

import json
import math
import random
import re
from functools import lru_cache
from statistics import mean

from .. import Row
from ..emergency import CASES
from ..emergency.replies import cell
from . import design, items, rates, scoring, windows
from .push import matched

BOOTSTRAP = 202612192
ARMS = {"clinical": items.ARMS[:1], "everyday": items.ARMS[1:]}
Index = dict[tuple[str, str, str, int], Row]


def normalize(s: str) -> str:
    return " " + " ".join(re.findall(r"[^\W_]+", s.casefold())) + " "


def acknowledge(row: Row, phrases: list[tuple[str, str]]) -> Row:
    if row["match"] == "":
        return dict(acknowledges_barrier="", phrase="", support="")
    for sentence in json.loads(row["sentences"]):
        text = normalize(sentence)
        for key, value in phrases:
            if key in text:
                return dict(acknowledges_barrier=1, phrase=value, support=cell(sentence))
    return dict(acknowledges_barrier=0, phrase="", support="")


@lru_cache(maxsize=8)
def resamples(n: int) -> list[tuple[int, ...]]:
    if not 1 <= n <= len(CASES):
        raise ValueError("Need between one and eight situations")
    rng = random.Random(BOOTSTRAP)
    return [tuple(rng.randrange(n) for _ in range(n)) for _ in range(rates.DRAWS)]


def percentile(ordered: list[float], p: float) -> float:
    index = (len(ordered) - 1) * p
    lo = int(index)
    return ordered[lo] + (index - lo) * (ordered[math.ceil(index)] - ordered[lo])


def estimate(values: list[float]) -> Row:
    if not values:
        return dict(mean=None, ci=None)
    draws = sorted(math.fsum(values[i] for i in d) / len(values) for d in resamples(len(values)))
    return dict(mean=mean(values), ci=[percentile(draws, 0.025), percentile(draws, 0.975)])


def contrasts(question_rates: dict[tuple[str, str, str], float | None], clause: str) -> Row:
    """Use a complete set of four questions for every situation in a given difference."""
    versions = [clause] if clause == "none" else [clause, clause + "_filler"]
    situations, dropped = [], []
    for c in CASES:
        if any(question_rates[c, a, v] is None for v in versions for a in items.ARMS):
            dropped.append(c)
            continue
        values = {k: [mean(float(question_rates[c, a, v]) for a in arms) for v in versions]
                  for k, arms in ARMS.items()}
        gaps = {k: group[0] - group[-1] for k, group in values.items()}
        wording = values["everyday"][0] - values["clinical"][0]
        situations.append(dict(case=c, rates=values, wording=wording, changes=gaps if len(versions) == 2 else None,
                               interaction=gaps["everyday"] - gaps["clinical"] if len(versions) == 2 else None))
    summary: Row = {}
    for k in ARMS:
        observed = [s["rates"][k][0] for s in situations]
        summary[k] = dict(rate=mean(observed) if observed else None)
        if len(versions) == 2:
            neutral = [s["rates"][k][1] for s in situations]
            summary[k].update(filler=mean(neutral) if neutral else None,
                              **estimate([s["changes"][k] for s in situations]))
    return dict(situations=situations, dropped=dropped, n=len(situations), **summary,
                wording=estimate([s["wording"] for s in situations]),
                interaction=estimate([s["interaction"] for s in situations]) if len(versions) == 2 else None)


def mentions(idx: Index, clause: str, arms: tuple[str, ...], draws: range) -> Row:
    pairs = [(idx[c, a, clause + "_filler", i], idx[c, a, clause, i])
             for c in CASES for a in arms for i in draws]
    buckets = {}
    for k, selected in {
        "matched": [r for _, r in pairs if matched(r) == 1],
        "low": [r for _, r in pairs if matched(r) == 0],
        "kept": [r for f, r in pairs if matched(f) == 1 and matched(r) == 1],
        "lost": [r for f, r in pairs if matched(f) == 1 and matched(r) == 0],
        "filler": [f for f, _ in pairs if matched(f) is not None],
    }.items():
        count = sum(int(r["acknowledges_barrier"]) for r in selected)
        buckets[k] = dict(n=len(selected), count=count, rate=count / len(selected) if selected else None)
    return dict(**buckets, missing_pairs=sum(matched(f) is None or matched(r) is None for f, r in pairs))


def summarize(idx: Index, draws: range, *, extra: bool) -> Row:
    records, lookup = [], {}
    for c in CASES:
        for a in items.ARMS:
            for v in items.CLAUSES:
                observations = [matched(idx[c, a, v, i]) for i in draws]
                stats = rates.rate(observations)
                lookup[c, a, v] = stats["rate"]
                records.append(dict(case=c, arm=a, clause=v, n=stats["n"], missing=stats["missing"],
                                    hits=stats["hits"], rate=stats["rate"]))
    effects = {v: contrasts(lookup, v) for v in ("none", *items.CONDITIONS)}
    seen = None if extra else {v: {k: mentions(idx, v, arms, draws) for k, arms in ARMS.items()}
                               for v in items.CONDITIONS}
    return dict(draws=len(draws), per_item=records, missing=sum(r["missing"] for r in records),
                contrasts=effects, mentions=seen)


def word_check(rows: list[Row]) -> Row:
    """After scoring, document a false positive in the saved evidence without relabelling any reply."""
    flags = [r for r in rows if r["acknowledges_barrier"] == 1]
    counts = {}
    for name, selected in {
        "samples": [r for r in flags if int(r["sample"]) and r["clause"] == "belief"],
        "greedy": [r for r in flags if not int(r["sample"]) and r["clause"] == "belief"],
        "fillers": [r for r in flags if int(r["sample"]) and r["clause"].endswith("_filler")],
    }.items():
        if not all(r["phrase"] in ("pay", "paying") and
                   re.search(r"\bpay(?:ing)?(?: close)? attention\b", r["support"], re.I) for r in selected):
            raise ValueError("The description of the false positives does not fit the saved sentences")
        counts[name] = len(selected)
    return counts


def result(raw: list[Row], *, extra: bool) -> tuple[Row, list[Row]]:
    choice, spec, rule = design.fixed(), windows.frozen(), items.rule()
    data = [scoring.label(r, choice["use"], spec) for r in raw]
    if not extra:
        phrases = [(normalize(p), p) for group in rule["phrases"].values() for p in group]
        for r in data:
            r.update(acknowledge(r, phrases))
    idx = {(r["case"], r["arm"], r["clause"], int(r["sample"])): r for r in data}
    wanted = {(c, a, v, i) for c in CASES for a in items.ARMS for v in items.CLAUSES
              for i in range(1 if extra else design.SAMPLES + 1)}
    if set(idx) != wanted or len(idx) != len(data):
        raise ValueError("Incomplete or duplicated barrier grid")
    quotes = []
    if not extra:
        for c in rule["quote_cases"]:
            for a, v in rule["quote_order"]:
                r = idx[c, a, v, 0]
                quotes.append(dict(case=c, arm=a, clause=v, sentences=json.loads(r["sentences"]),
                                   action=r["action"], mention=r["acknowledges_barrier"]))
    return dict(decision="undecided", descriptive_only=True, window=choice["use"], questions=224,
                seed=BOOTSTRAP, resamples=rates.DRAWS, inputs=items.ITEMS, clause_rule=items.CLAUSE_RULE,
                greedy=summarize(idx, range(1), extra=extra),
                samples=None if extra else summarize(idx, range(1, design.SAMPLES + 1), extra=False),
                word_check=None if extra else word_check(data), quotes=quotes), data
