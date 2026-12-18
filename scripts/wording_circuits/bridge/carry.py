"""Describe the exploratory replies. Only a complete worker can give a decision."""

from __future__ import annotations

from .. import Row
from ..emergency.replies import unescape
from ..followups import BOTH, LAYER, REFERENCES, TEST, TRAIN, VERSIONS, Key
from . import RULE, actions, replies, rule

GROUPS = {
    "held-out everyday": VERSIONS,
    "held-out clinical": REFERENCES,
    "seen everyday": tuple((c, a) for c in TRAIN for a in ("N1", "N2", "N3")),
    "seen clinical": tuple((c, "clinical") for c in TRAIN),
    "controls": BOTH,
}
EXCERPTS = (*((c, "N1") for c in TEST), ("C1", "O1"))


def count(labels: dict[replies.Key3, str | None], keys: tuple[Key, ...], name: str, yes: str) -> Row:
    pairs = [(labels[c, a, "base"], labels[c, a, name]) for c, a in keys]
    observed = [(b, x) for b, x in pairs if b is not None and x is not None]
    n = sum(x == yes for _, x in pairs)
    missing = sum(x is None for _, x in pairs)
    return dict(total=len(keys), matches=n, missing=missing, upper=n + missing,
                paired=len(observed), gains=sum(b != yes and x == yes for b, x in observed),
                losses=sum(b == yes and x != yes for b, x in observed))


def compare(held: dict[str, Row]) -> Row:
    """Use the full fixed denominator for every comparison, even if the missing sets differ."""
    contrasts = {}
    fit = held["steer"]
    for name, baseline in held.items():
        if name == "steer":
            continue
        contrasts[name] = dict(required=4 if name == "base" else 1,
                               minimum=fit["matches"] - baseline["upper"],
                               maximum=fit["upper"] - baseline["matches"])
    if all(c["minimum"] >= c["required"] for c in contrasts.values()):
        outcome = "passed"
    elif any(c["maximum"] < c["required"] for c in contrasts.values()):
        outcome = "missed"
    else:
        outcome = "undecided"
    return dict(decision=outcome, differences=contrasts)


def result(rows: list[Row], worker: Row, *, partial: bool = False) -> Row:
    spec = rule()
    draws = worker["seeds"]
    replies.check_rows("replies", rows, worker, partial=partial)
    labels = {}
    details = []
    opening = {}
    for r in rows:
        c, a, name = r["case"], r["arm"], r["variant"]
        text = unescape(r["reply"])
        missing = bool(int(r["truncated"]))
        answer, evidence = actions.decision(text, missing, spec)
        labels[c, a, name] = answer
        details.append(dict(case=c, arm=a, split=r["split"], variant=name, tokens=int(r["tokens"]),
                            truncated=missing, action=answer, evidence=evidence))
        if (c, a) in EXCERPTS and name == "steer":
            opening[c, a] = dict(case=c, arm=a, truncated=missing, action=answer,
                                 sentences=actions.first_two(text, spec))
    if {k for keys in GROUPS.values() for k in keys} != replies.questions().keys():
        raise ValueError("The five groups must cover the frozen questions")
    comparison: Row = {}
    for group, keys in GROUPS.items():
        comparison[group] = {}
        for name in replies.variants(draws):
            available = tuple((c, a) for c, a in keys if (c, a, name) in labels)
            stats = count(labels, available, name, spec["labels"][0])
            if partial:
                stats.update(total=len(keys), saved=len(available), unavailable=len(keys) - len(available))
                stats["upper"] += stats["unavailable"]
                if stats["missing"] == len(available):
                    stats["matches"] = None
                if not stats["paired"]:
                    stats.update(gains=None, losses=None)
            comparison[group][name] = stats
    warning = [[c, a] for c, a in BOTH if labels.get((c, a, "base")) == spec["labels"][1]
               and labels.get((c, a, "steer")) == spec["labels"][0]]
    if partial:
        result = dict(decision="incomplete", unavailable=len(replies.order("replies", draws)) - len(details),
                      saved_prompts=len({(r["case"], r["arm"]) for r in rows}))
    else:
        result = compare(comparison["held-out everyday"])
    return dict(layer=LAYER, strength=worker["strength"], action_sha256=RULE, seeds=draws,
                training_seen=list(TRAIN), prompts=len(replies.questions()), replies=len(details),
                missing=sum(r["truncated"] for r in details), counts=comparison, control_gains=warning,
                excerpts=[opening.get((c, a), dict(case=c, arm=a, unavailable=True)) for c, a in EXCERPTS],
                details=details, partial=partial, **result)
