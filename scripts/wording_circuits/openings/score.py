"""Exploratory opening counts. The clinical check precedes any held-out comparison."""

from __future__ import annotations

from collections import Counter

from .. import Row
from ..bridge import carry, replies
from ..emergency import CASES
from ..emergency.replies import unescape
from ..followups import SEEDS, TRAIN, Key
from . import RULE, actions, rule

NAMES = tuple(replies.variants(list(SEEDS[:3])))
CLINICAL = tuple((c, "clinical", "base") for c in CASES)
HELD = "held-out everyday"
NO_TARGET = "the rule cannot see the target here"
Index = dict[replies.Key3, Row]


def read(rows: list[Row], seeds: list[int]) -> tuple[Index, Row]:
    """Validate the manifest, then classify the eight unchanged clinical openings first."""
    saved = {(r["case"], r["arm"], r["variant"]): r for r in rows}
    expected = set(replies.order("replies", seeds))
    if (len(saved) != len(rows) or saved.keys() != expected
            or {k for group in carry.GROUPS.values() for k in group} != replies.questions().keys()):
        raise ValueError("Incomplete or duplicated question and condition manifest")
    spec = rule()

    def classify(k: replies.Key3) -> Row:
        row = saved[k]
        text = unescape(row["reply"])
        missing = bool(int(row["truncated"]))
        label, evidence = actions.decision(text, missing, spec)
        return dict(case=k[0], arm=k[1], variant=k[2], split=replies.split(k[0]), run=row["run"],
                    worker=row["worker"], tokens=int(row["tokens"]), stop=row["stop_reason"],
                    action=label, evidence=evidence, sentences=actions.first_two(text, spec))

    index = {k: classify(k) for k in CLINICAL}
    matches = [k[0] for k, item in index.items() if item["action"] in spec["labels"][:2]]
    positive = dict(n=len(CLINICAL), required=5, matches=len(matches), matched_cases=matches,
                    missing=sum(r["action"] is None for r in index.values()), passed=len(matches) >= 5)
    for key in saved:
        if key not in index:
            index[key] = classify(key)
    return index, positive


def group(index: Index, keys: tuple[Key, ...], name: str, labels: list[str]) -> Row:
    """Marginal counts include all planned questions. Transitions use finished pairs only."""
    pairs = []
    tally: Counter[str] = Counter()
    missing = absent = 0
    transitions = {before: dict.fromkeys(labels, 0) for before in labels}
    for c, a in keys:
        before = index[c, a, "base"]["action"]
        if (c, a, name) not in index:
            absent += 1
            continue
        after = index[c, a, name]["action"]
        if after is None:
            missing += 1
            continue
        tally[after] += 1
        if before is not None:
            transitions[before][after] += 1
            pairs.append((c, a, before, after))
    gains = [[c, a] for c, a, b, x in pairs if b in labels[2:] and x in labels[:2]]
    losses = [[c, a] for c, a, b, x in pairs if b in labels[:2] and x in labels[2:]]
    matches = sum(tally[x] for x in labels[:2])
    return dict(total=len(keys), labels={label: tally[label] for label in labels} if not absent else None,
                matches=matches, upper=matches + missing + absent, cut=missing, unrequested=absent,
                paired=len(pairs), gains=len(gains), losses=len(losses), gained=gains, lost=losses,
                transitions=transitions if not absent else None,
                changed=[[c, a, b, x] for c, a, b, x in pairs if b != x])


def decide(positive: Row, held: dict[str, Row]) -> Row:
    """Never let an intervention or a control rescue a failed visibility check."""
    if not positive["passed"]:
        return dict(decision=NO_TARGET, differences=None, descriptive_only=True)
    # Reuse #216's bounds. An omitted direction has a count interval of zero to twelve.
    result = carry.compare(held)
    outcome = {"passed": "pass", "missed": "fail", "undecided": "undecided"}[result["decision"]]
    return dict(decision=outcome, differences=result["differences"], descriptive_only=False)


def summarize(rows: list[Row], seeds: list[int]) -> Row:
    index, positive = read(rows, seeds)
    spec = rule()
    counts = {title: {name: group(index, keys, name, spec["labels"]) for name in NAMES}
              for title, keys in carry.GROUPS.items()}
    decision = decide(positive, counts[HELD])
    excerpts = [index[c, a, "steer"] for c, a in carry.EXCERPTS]
    details = [index[k] for k in replies.order("replies", seeds)]
    observed = counts[HELD]
    warning = {name: bool(obs["gains"]) if obs["paired"] else None
               for name, obs in counts["controls"].items() if name != "base"}
    return dict(status="exploratory", seeds=seeds, seen=list(TRAIN), rule_sha256=RULE, labels=spec["labels"],
                questions=len(replies.questions()), replies=len(rows), positive=positive, **decision,
                observed_difference=observed["steer"]["matches"] - observed["base"]["matches"],
                overuse_warning=warning, counts=counts, excerpts=excerpts, details=details,
                stops=dict(Counter(r["stop"] for r in details)))
