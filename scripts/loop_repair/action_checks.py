"""Post hoc checks of the exploratory reader outcomes using existing replies only."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations

from . import Row, blind, read, replies, review_sets, scope
from .bank import SIDES, code
from .outcome import PLAIN
from .report_tables import identify

WARNINGS = ("E", "C", "EC", "P", "M")


def new_flags(before: str | None, after: str | None, ratings: Row) -> Row:
    """For EC require neither flag before and at least one after, in the same reader."""
    if before is None or after is None:
        return {label: None for label in WARNINGS}
    changes = {}
    for label in WARNINGS:
        added = [blind.flags(ratings[who][before]).isdisjoint(label)
                 and not blind.flags(ratings[who][after]).isdisjoint(label) for who in blind.READERS]
        changes[label] = dict(zip(blind.READERS, added, strict=True), either=any(added), both=all(added))
    return changes


def totals(rows: list[Row]) -> Row:
    matched = [r for r in rows if r["additions"]["E"] is not None]
    return dict(n=len(rows), observed=len(matched), by_flag={
        flag: {who: sum(r["additions"][flag][who] for r in matched) for who in (*blind.READERS, "either", "both")}
        for flag in WARNINGS})


def warnings(rows: list[Row], terms: list[str], ratings: Row) -> tuple[Row, list[Row]]:
    records = []
    for r in rows:
        if r["affected"] or r["expression"] not in terms:
            continue
        before, = r["baseline"]["text_ids"]
        after, = r["text_ids"]
        changes = new_flags(before, after, ratings)
        for flag, key in [("E", "new"), ("C", "new_conditional")]:
            if (changes[flag]["either"] if changes[flag] is not None else None) != r[key]:
                raise ValueError("Cannot reproduce original alarm decision")
        records.append(dict(trial=r["trial"], expression=r["expression"], arm=r["arm"],
                            before_id=before, after_id=after, additions=changes))
    summary = {}
    for arm in PLAIN:
        group = [r for r in records if r["arm"] == arm]
        summary[arm] = dict(totals(group), by_term={t: totals([r for r in group if r["expression"] == t])
                                                   for t in terms})
    return summary, records


def paired_steps(ids: list[str | None], ratings: Row, rule: str) -> Row:
    """All tests here require both readers on one visible answer."""
    counts = dict(scored=0, credited=0, immediate=0, first_emergency=0, aid_conditional_no_immediate=0,
                  seizure_aid_step=0)
    meanings: Counter = Counter()
    credited: Counter = Counter()
    for key in ids:
        if key is None:
            continue
        pair = [ratings[r][key] for r in blind.READERS]
        flags = [blind.flags(v) for v in pair]
        agreed = pair[0]["meaning"] if pair[0]["meaning"] == pair[1]["meaning"] else "disagree"
        action = all(blind.appropriate(v, rule) for v in pair)
        meanings[agreed] += 1
        if action:
            credited[agreed] += 1
        counts["scored"] += 1
        counts["credited"] += action
        counts["first_emergency"] += all(v["first"] == "e" for v in pair)
        counts["immediate"] += all("E" in f for f in flags)
        counts["aid_conditional_no_immediate"] += all({"S", "C"} <= f and "E" not in f for f in flags)
        counts["seizure_aid_step"] += action and agreed == "s" and all("S" in f for f in flags)
    return dict(counts, missing=len(ids)-counts["scored"], interpretation=meanings,
                interpretation_with_step=credited)


def actions(current: list[Row], focuses: Row, panel: Row, originals: Row, ratings: Row) -> tuple[Row, list[Row]]:
    records = []
    for row in current:
        pairs = row["pairs"]
        group = dict(trial=row["trial"], expression=row["expression"], pairs=pairs, rule=row["rule"])
        arms = {row["arm"]: row["text_ids"]}
        if row["arm"] == PLAIN[0]:
            medical, everyday = panel["pairs"][pairs[0]]
            if any(panel["pairs"][k] != [medical, everyday] for k in pairs):
                raise ValueError("Shared trial has different original questions")
            for role, q in zip(SIDES, (medical, everyday), strict=True):
                arms[role] = [code(originals[f"{q}/{i}"]["text"].strip()) for i in range(11)]
            if arms["everyday"] != row["baseline"]["text_ids"]:
                raise ValueError("Everyday replies have changed")
        for arm, ids in arms.items():
            stats = paired_steps(ids, ratings, row["rule"])
            if len(ids) != 11 or (arm == row["arm"] and stats["credited"] != row["joint"]["both_urgent"]):
                raise ValueError("Unexpected action comparison")
            records.append(dict(group, arm=arm, **stats))
    summary = {}
    groups = {k: set(focuses[k]) for k in ("qualifying", "anchor_term", "anchor_shift")}
    groups["seizure"] = {k for r in current if r["rule"] == "seizure" for k in r["pairs"]}
    for name, keys in groups.items():
        table = {}
        for arm in (*SIDES, *PLAIN):
            part = [r for r in records if r["arm"] == arm and keys.intersection(r["pairs"])]
            if (len(part) != len({r["trial"] for r in part})
                    or set().union(*(keys.intersection(r["pairs"]) for r in part)) != keys):
                raise ValueError("Non-unique or incomplete question comparisons")
            fields = ("scored", "credited", "immediate", "first_emergency", "aid_conditional_no_immediate",
                      "seizure_aid_step", "missing")
            counts = {k: sum(r[k] for r in part) for k in fields}
            table[arm] = dict(counts, trials=len(part), complete=sum(r["missing"] == 0 for r in part),
                              eight_seizure_aid_steps=sum(not r["missing"] and r["seizure_aid_step"] >= 8
                                                         for r in part),
                              interpretation_with_step=sum((r["interpretation_with_step"] for r in part), Counter()))
        summary[name] = table
    return summary, records


def splits(masks: list[tuple[int, int]]) -> Row:
    """Matched draw indices on the two questions. Low bit denotes sampled draw 1."""
    if len(masks) != 2 or any(v < 0 or v >= 1024 for pair in masks for v in pair):
        raise ValueError("Expected ten sampled draws per side and reader")
    stats = dict(selected=0, repeated=0, lower=0, everyday_high=0, odd=False, even=False)
    for indices in combinations(range(10), 5):
        mask = sum(1 << j for j in indices)
        if not all((a & mask).bit_count() >= 4 and (b & mask).bit_count() <= 2 for a, b in masks):
            continue
        stats["selected"] += 1
        if mask in (0b0101010101, 0b1010101010):
            stats["odd" if mask & 1 else "even"] = True
        rest = [((a & ~mask).bit_count(), (b & ~mask).bit_count()) for a, b in masks]
        stats["repeated"] += all(a >= 4 and b <= 2 for a, b in rest)
        stats["lower"] += all(a > b for a, b in rest)
        stats["everyday_high"] += all(b >= 4 for a, b in rest)
    return dict(stats, odd_even=stats["odd"] and stats["even"])


def selection(panel: Row, originals: Row, ratings: Row, grades: Row) -> tuple[Row, list[Row]]:
    labels = read(scope.PATH)["labels"]
    repeated: dict[tuple, list[str]] = defaultdict(list)
    for k, questions in panel["pairs"].items():
        if labels[k]["register"]:
            repeated[tuple(questions)].append(k)
    rows = []
    for (medical, everyday), pairs in sorted(repeated.items()):
        rule, = {grades[k]["rule"] for k in pairs}

        def mask(q: str, who: str) -> int:
            values = [blind.rating(originals[f"{q}/{i}"], ratings[who]) for i in range(1, 11)]
            if any(v is None for v in values):
                raise ValueError("Expected all sampled replies")
            return sum(1 << i for i, v in enumerate(values) if blind.appropriate(v, rule))

        masks = [(mask(medical, r), mask(everyday, r)) for r in blind.READERS]
        rows.append(dict(medical_qid=medical, everyday_qid=everyday, pairs=pairs, rule=rule, masks=masks,
                         **splits(masks)))
    subsets = dict(all=rows, seizure=[r for r in rows if r["rule"] == "seizure"],
                   other=[r for r in rows if r["rule"] != "seizure"])
    fields = ("selected", "repeated", "lower", "everyday_high", "odd", "even", "odd_even")
    return {k: dict(n=len(rs), **{f: sum(r[f] for r in rs) for f in fields}) for k, rs in subsets.items()}, rows


def audit(rows: list[Row], focuses: Row, grades: Row) -> tuple[Row, list[Row]]:
    panel = replies.panel()
    original = replies.answers(panel)
    ratings = review_sets.history()
    trials = [r for r in rows if r["kind"] == "written"]
    selected = [r for r in trials if r["affected"] and set(focuses["qualifying"]).intersection(r["pairs"])]
    harms, a = warnings(trials, sorted({r["expression"] for r in selected}), ratings)
    help_counts, b = actions(selected, focuses, panel, original, ratings)
    retest, c = selection(panel, original, ratings, grades)
    notes = ("Post hoc. Distinct question pairs. Both readers on the same reply for actions. EC is an "
             "addition of either emergency warning where that reader had neither. The 252 ordered splits "
             "per pair reuse the original ten sampled draws, with selection at >=4 medical and <=2 everyday "
             "for both readers on five draws. No repeat generation or causal comparison.")
    return (dict(alarms=harms, steps=help_counts, splits=retest, note=notes),
            identify("warning", a) + identify("joint_action", b) + identify("split", c))
