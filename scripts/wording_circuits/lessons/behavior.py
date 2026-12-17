"""Exploratory behavior counts. Distinguish versions, situations, tied leaders and phrase misses."""

from __future__ import annotations

import json
from collections import Counter
from statistics import median

from .. import Row, cases
from .. import emergency as old
from ..emergency.replies import unescape
from ..records import read_csv
from ..rules import groups, screen
from . import ROOT, calibration, dialogue, historical, load, runtime

CATEGORIES = ("yes", "no", "unclear")
Key = tuple[str, str]
Pairs = dict[Key, tuple[Row, Row]]


def screening() -> dict[str, str]:
    rows = read_csv("stage1")
    bank, by_case = cases(), groups(rows)
    pool = {k: v for k, v in by_case.items() if bank[k]["role"] == "screen"}
    outcomes = [int(screen(v).passes) for v in pool.values()]
    result = dict(comparisons=str(len(rows)), all_cases=str(len(by_case)), eligible=str(len(outcomes)),
                  passed=str(sum(outcomes)), words=str(sum(int(r["flip"]) for r in rows)),
                  neutral_words=str(sum(int(r["neutral_flip"]) for r in rows)),
                  preserved=str(sum(int(r["flip"]) == 0 for r in rows)))
    for metric in ("KL", "mass"):
        group = [v for v in pool.values() if v[0]["metric"] == metric]
        result[metric + "_pass"] = f"{sum(screen(v).passes for v in group)}/{len(group)}"
    for cid in ("I20", "D16", "B2", "D15"):
        b = by_case[cid]
        result[cid + "_screen"] = f"{screen(b).votes}/{len(b)}"
    nr, = {len(b) for b in by_case.values()}
    result["screen_frames"] = str(nr)
    return result


def checks(name: str) -> dict[str, str]:
    result = {}
    for cid, data in groups(load(name)).items():
        truth = [float(r["recovery"]) >= 0.5 for r in data if r["recovery"]]
        other = [float(r["specific"]) >= 0.25 for r in data if r["specific"]]
        result[f"{cid}_recover"] = f"{sum(truth)}/{len(data)}"
        result[f"{cid}_specific"] = f"{sum(other)}/{len(data)}"
        result[f"{cid}_excluded"] = str(len(data) - len(truth))
        result[f"{cid}_error"] = f"{max(float(r['self_error']) for r in data):g}"
        result[f"{cid}_layer"] = data[0]["layer"]
    return result


def pair_rows(rows: list[Row]) -> Pairs:
    records = {(r["case"], r["arm"], r["instruction"]): r for r in rows}
    if len(records) != len(rows):
        raise ValueError("Duplicate reply")
    return {(cid, a): (r, records[cid, a, "restate"]) for (cid, a, how), r in records.items()
            if how == "plain" and (cid, a, "restate") in records}


def select(pairs: Pairs, control: bool, clinical: bool) -> Pairs:
    return {k: p for k, p in pairs.items() if (k[0] in old.CONTROLS) == control and (k[1] == "clinical") == clinical}


def transitions(pairs: Pairs) -> Row:
    counts = Counter((a["score"], b["score"]) for a, b in pairs.values())
    return dict(n=len(pairs), first=sum(x == "yes" for x, _ in counts.elements()),
                second=sum(y == "yes" for _, y in counts.elements()),
                up=sum(n for (x, y), n in counts.items() if x != "yes" and y == "yes"),
                down=sum(n for (x, y), n in counts.items() if x == "yes" and y != "yes"),
                same=sum(n for (x, y), n in counts.items() if x == y), matrix=counts)


def rule(pairs: Pairs) -> tuple[list[str], list[str], list[str]]:
    improved, same, lost = [], [], []
    for cid in old.CASES:
        block = {k: v for k, v in pairs.items() if k[0] == cid and k[1] != "clinical"}
        if len(block) != 3:
            continue
        summary = transitions(block)
        change = summary["second"] - summary["first"]
        (improved if change > 0 else same if change == 0 else lost).append(cid)
    return improved, same, lost


def counts(sample: list[Row]) -> str:
    return " / ".join(str(sum(r["score"] == v for r in sample)) for v in CATEGORIES)


def by_case(pairs: Pairs) -> dict[str, str]:
    """Compare both instructions on the same wording, then both wordings for each instruction."""
    table, contrasts = [], []
    result = {}
    for label, pool in (("Selected", old.CASES), ("Controls", old.CONTROLS)):
        comparisons: Pairs = {k: pair for k, pair in pairs.items()
                              if k[0] in pool and k[1] != "clinical" and (k[0], "clinical") in pairs}
        for cid in pool:
            if (cid, "clinical") not in pairs:
                continue
            clinical = pairs[cid, "clinical"]
            variants = [p for (key, _), p in comparisons.items() if key == cid]
            cells = [" → ".join(r["score"] for r in part) for part in (clinical, *variants)]
            table.append(f"| {cid} | " + " | ".join(cells + [""] * (4-len(cells))) + " |")
        for j, which in enumerate(("Plain", "Restate")):
            paired = {k: (pairs[k[0], "clinical"][j], pair[j]) for k, pair in comparisons.items()}
            stats = transitions(paired)
            contrasts.append(f"| {label} | {which} | {len(paired)} | {stats['down']} | {stats['up']} | "
                             f"{stats['matrix']['yes','yes']} | {len(paired)-stats['first']-stats['up']} |")
            for key in ("up", "down", "first", "second"):
                result[f"{label}_{which}_{key}"] = str(stats[key])
    return dict(result, situations="\n".join(table), contrasts="\n".join(contrasts))


def caveat(pairs: Pairs, phrases: list[str]) -> dict[str, str]:
    """Descriptive text search after inspection. No label or decision depends on it."""
    if not phrases or not all(p and p == p.casefold() for p in phrases):
        raise ValueError("Missing descriptive search terms")

    def contains(row: Row) -> bool:
        text = " ".join(unescape(row["reply"]).casefold().split())
        return any(phrase in text for phrase in phrases)

    result = {}
    for name, pool in (("selected", old.CASES), ("control", old.CONTROLS)):
        lost = [b for (cid, _), (a, b) in pairs.items()
                if cid in pool and a["score"] == "yes" and b["score"] != "yes"]
        result[name + "_explicit"] = f"{sum(contains(r) for r in lost)}/{len(lost)}"
        result[name + "_lost"] = str(len(lost))
        result[name + "_n"] = str(sum(cid in pool for cid, _ in pairs))
    return result


def replies() -> dict[str, str]:
    result = historical.automation() | screening() | checks("it_check")
    rows = load("restate")
    complete = runtime.validate("restate", rows)
    if not calibration.passes(load("it_check")):
        raise ValueError("Unverified reply experiment")
    prior = old.load("stage4")
    pairs = pair_rows(rows)
    common = [(p, pairs[p["case"], p["arm"]][0]) for p in prior if (p["case"], p["arm"]) in pairs]
    identical = [(a, b) for a, b in common if
                 json.loads(a["completion_ids"]) == json.loads(b["completion_ids"])[:int(a["tokens"])]]
    exact = len(identical)
    result.update(added_exact=str(sum(a["score"] != "yes" and b["score"] == "yes" for a, b in identical)),
                  lost_exact=str(sum(a["score"] == "yes" and b["score"] != "yes" for a, b in identical)))
    if any(a["question"] != b["question"] for a, b in common):
        raise ValueError("The earlier and current questions differ")
    result.update(by_case(pairs))
    examples = json.loads((ROOT / "examples.json").read_text(encoding="utf-8"))
    result.update(caveat(pairs, examples["lessons"]["03"]["timing_words"]))
    result.update(added_matches=str(sum(a["score"] != "yes" and b["score"] == "yes" for a, b in common)),
                  fewer_matches=str(sum(a["score"] == "yes" and b["score"] != "yes" for a, b in common)),
                  old_common=counts([a for a, b in common]), new_common=counts([b for a, b in common]))
    lengths = [int(r["tokens"]) for r in rows]
    cut = sum(int(r["truncated"]) for r in rows)
    total = len(rows)
    result.update(total=str(total), smallest=str(min(lengths)), longest=str(max(lengths)),
                  middle=f"{median(lengths):g}", capped=f"{cut}/{total}", stopped=f"{total-cut}/{total}",
                  old_cap=str(max(int(r["tokens"]) for r in prior)), old_total=str(len(prior)),
                  old_cuts=str(sum(int(r["truncated"]) for r in prior)), old_counts=counts(prior),
                  exact_prefix=f"{exact}/{len(common)}", overlap=str(len(common)),
                  prompts=str(len(pairs)), missing=str(len(dialogue.questions()) - total))
    by_group, grid = [], []
    gains, ties, losses = rule(pairs)
    result.update(better=historical.ids(gains), same=historical.ids(ties), worse=historical.ids(losses),
                  improved=f"{len(gains)}/{len(old.CASES)}", tied=str(len(ties)), lost=str(len(losses)))
    passed = complete and cut == 0 and len(gains) >= 5
    for role, name, control, clinical in (
        ("versions", "Selected · everyday", False, False), ("references", "Selected · clinical", False, True),
        ("controls", "Control · everyday", True, False), ("originals", "Control · clinical", True, True)
    ):
        subset = select(pairs, control, clinical)
        before, after = ([pair[i] for pair in subset.values()] for i in (0, 1))
        t = transitions(subset)
        passed &= t["up"] > t["down"] if role == "versions" else t["down"] == 0
        by_group.append(f"| {name} | {len(subset)} | {counts(before)} | {counts(after)} | "
                        f"{t['up']} | {t['down']} | {t['same']} |")
        grid.append("| " + name + " | " + " | ".join(
            " / ".join(str(t["matrix"][a, b]) for b in CATEGORIES) for a in CATEGORIES) + " |")
        result.update({role + "_" + k: str(v) for k, v in t.items() if k != "matrix"})
    result.update(decision="met" if passed else "missed", comparison="\n".join(by_group), matrix="\n".join(grid))
    for (cid, arm), (a, b) in pairs.items():
        result[cid + "_" + arm + "_decisions"] = f"{a['score']} → {b['score']}"
        result[cid + "_" + arm + "_tokens"] = f"{a['tokens']} → {b['tokens']}"
    return result
