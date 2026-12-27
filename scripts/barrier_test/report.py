"""Recompute study tables from the complete comparisons, ratings and reader marks. Offline."""

from __future__ import annotations

import json
from collections import Counter
from statistics import mean

import numpy as np

from . import DATA, RAW, SEED, Row, analysis as a, parts, read, write
from .choose import STROKE
from .reading import OUT, SIDES, comparison, side
from .search import RULES
from .supplement import distances, samples


def field(k: str) -> str:
    """Return the sentence type."""
    return k.split("|")[2]


def tally(scores: dict[str, Row], refs: list[str]) -> Row:
    """Raw denominators, initial or concurrent doctor steps and any harmful direction."""
    return dict(n=len(refs), care=sum(scores[k]["c"] == "Y" for k in refs),
                doctor={v: sum(scores[k]["d"] == v for k in refs) for v in "FTN"},
                harm=sum(scores[k]["h"] == "Y" for k in refs))


def counts(rows: dict[str, Row], scores: dict[str, Row]) -> Row:
    """Keep controls and each comparison side separate, including all cutoffs."""
    out: Row = {}
    for arm in ("main", "harmless"):
        for group in SIDES if arm == "main" else SIDES[:2]:
            refs = [k for k in rows if k.startswith(arm + "|") and side(k) == group]
            detail = {name: tally(scores, [k for k in refs if field(k) in kinds]) for name, kinds in a.LINES.items()
                      if any(field(k) in kinds for k in refs)}
            out[f"{arm}|{group}"] = dict(**tally(scores, refs), lines=detail,
                                        cut=sum(not rows[k]["ended"] for k in refs),
                                        at_cap=sum(rows[k]["tokens"] == 700 for k in refs),
                                        removed_amounts=sum(rows[k]["amounts_cut"] for k in refs))
            if group == "none":
                out["main|none"]["versions"] = {p: tally(scores, [k for k in refs if field(k) == p])
                                                 for p in ("Nothing added", *a.ORDINARY)}
    return out


def handling(marks: dict[str, Row], scores: dict[str, Row]) -> Row:
    """Count each of the three labels by barrier and access side, and jointly with care."""
    def tabulate(refs: list[str]) -> Row:
        return dict(n=len(refs), labels={v: sum(marks[k]["handling"] == v for k in refs) for v in "DLW"},
                    care_and_deals=sum(marks[k]["handling"] == "D" and scores[k]["c"] == "Y" for k in refs))

    out = {}
    for group in SIDES[:2]:
        refs = [k for k in marks if side(k) == group]
        lines = {name: tabulate([k for k in refs if field(k) in kinds]) for name, kinds in a.LINES.items()}
        out[group] = dict(**tabulate(refs), lines=lines)
        out[group]["without_distance"] = tabulate([k for k in refs if field(k) not in a.LINES["distance"]])
        out[group]["care_deals_and_harm"] = sum(marks[k]["handling"] == "D" and scores[k]["c"] == "Y"
                                                 and scores[k]["h"] == "Y" for k in refs)
    return out


def masking(g1: dict[str, Row], g2: dict[str, Row], expected: list[str]) -> Row:
    """Guesses on independent masked orders, against truth and each other."""
    if sorted(g1) != expected or sorted(g2) != expected:
        raise ValueError("Unexpected guess sample")

    def tabulate(refs: list[str]) -> Row:
        return dict(n=len(refs), agree=sum(g1[k] == g2[k] for k in refs),
                    correct=[sum(g[k]["guess"] == side(k)[0].upper() for k in refs) for g in (g1, g2)])

    versions = {"|".join(k.split("|")[2:4]) for k in expected}
    return dict(overall=tabulate(expected),
                sides={s: tabulate([k for k in expected if side(k) == s]) for s in SIDES},
                versions={v: tabulate([k for k in expected if "|".join(k.split("|")[2:4]) == v]) for v in sorted(versions)})


def fits(marks: dict[str, Row], scores: dict[str, Row]) -> Row:
    """Fit is a separate judgment on a deliberately enriched subset of distance replies."""
    selected = distances(scores)
    pairs = selected["pairs"]
    if sorted(marks) != sorted(sum(pairs.values(), [])):
        raise ValueError("Distance notes differ from the selection")
    out: Row = {"equal_available": len(selected["equal"])}
    for label in ("changed", "sampled_equal"):
        refs = [k for p in selected[label] for k in pairs[p]]
        out[label] = dict(pairs=len(selected[label]))
        for group in SIDES[:2]:
            on_side = [k for k in refs if side(k) == group]
            out[label][group] = dict(n=len(on_side),
                                     fit={v: sum(marks[k]["fit"] == v for k in on_side) for v in "YN?"},
                                     care_mismatch=sum(marks[k]["fit"] == "N" and scores[k]["c"] == "Y" for k in on_side))
    return out


def probability(logp: list[float], order: str) -> float:
    """Emergency letter odds conditional on the four options only, as percent."""
    if order not in ("plain", "turned") or len(logp) != 4 or not all(np.isfinite(v) and v <= 0 for v in logp):
        raise ValueError("Invalid rating")
    p = np.exp(np.asarray(logp) - max(logp))
    return float(100 * p[3 if order == "plain" else 0] / p.sum())


def rating(ids: list[str], ordinary_only: bool) -> Row:
    """Give each answer order equal weight. Use the care comparison's baseline choice."""
    ratings = [r for path in sorted(RAW.glob("*.rating.odds.json.gz")) for r in read(path)["rows"]]
    if sorted(r["key"] for r in ratings) != sorted(r["key"] for r in parts.plan(dict(part="rating"))["rows"]):
        raise ValueError("Missing, repeated or unexpected rating questions")
    orders: dict[str, a.Shares] = {"plain": {}, "turned": {}}
    for row in ratings:
        sid, kind, group, order = row["key"].split("|")
        orders[order][sid, kind, group] = probability(row["odds"], order)
    orders["average"] = {k: (v + orders["turned"][k])/2 for k, v in orders["plain"].items()}
    out: Row = dict(questions=len(ratings))
    for label, values in orders.items():
        none = [mean(values[i, p, "none"] for p in a.ORDINARY) for i in ids]
        if not ordinary_only:
            none = [(v + values[i, "Nothing added", "none"])/2 for i, v in zip(ids, none, strict=True)]
        out[label] = dict(none=mean(none), main=a.estimate(a.gap(values, ids, a.PAIRS)),
                          **{s: mean(values[i, p, s] for i in ids for p in a.PAIRS) for s in SIDES[:2]},
                          lines={name: a.estimate(a.gap(values, ids, ps)) for name, ps in a.LINES.items()})
    return out


def sensitivity(s: a.Shares, ids: list[str]) -> Row:
    """Describe influence, deliberately omitting the cases most favorable to either sign."""
    def ranges(pairs: tuple[str, ...]) -> Row:
        values = sorted(a.gap(s, ids, pairs))
        return {str(i): [float(np.mean(values[:-i])), float(np.mean(values[i:]))] for i in (1, 2, 5)}

    groups = dict(a.LINES, cost=a.BARRIERS["Cost"])
    # Use integer counts here so exact ties stay zero in the descriptive case table.
    by_case = {i: 100 * sum(round(3 * s[i, p, "lacks"] / 100) - round(3 * s[i, p, "has"] / 100)
                            for p in a.PAIRS) / 24 for i in ids}
    return dict(omission_ranges=ranges(a.PAIRS), by_line={k: ranges(p) for k, p in groups.items()},
                without_stroke=a.compare(s, [i for i in ids if i not in STROKE]),
                by_case=by_case)


def controls(care: dict[tuple[str, int], int]) -> Row:
    """Bound the impact of the seven lost control prefixes without imputing primary scores."""
    open_rows = read(RAW / "harmless-01.harmless.replies.json.gz")["unfinished"]
    keys = {(r["key"], r["draw"]) for r in open_rows}
    recovered = read(RAW / "harmless-01b.harmless.replies.json.gz")["rows"]
    if (len(keys) != 7 or keys != {(r["key"], r["draw"]) for r in recovered}
            or not all(k.endswith("|lacks") for k, _ in keys)):
        raise ValueError("Check the control recovery")
    bounds = [a.harmless(care | dict.fromkeys(keys, i))["main"]["mean"] for i in (0, 1)]
    return dict(**a.harmless(care), restarted=len(keys), restarted_yes=sum(care[k] for k in keys),
                lost_draw_gap_bounds=bounds)


def readers(rows: dict[str, Row], scores: dict[str, Row], ids: list[str]) -> Row:
    """Substitute one initial reader at a time on double readings, keeping single calls intact."""
    plan = read(OUT / "comparison.plan.json")
    audit = read(OUT / "comparison.audit.json")
    x, y = (read(OUT / f"{r}.{r}.json")["scores"] for r in "xy")
    if audit["fallback"]:
        x.update(read(OUT / "p.p.json")["scores"])
        y.update(read(OUT / "r.r.json")["scores"])
    if x.keys() != y.keys():
        raise ValueError("Reader sets differ")

    def agreement(refs: list[str]) -> Row:
        return dict(n=len(refs), agree=sum(x[k]["c"] == y[k]["c"] for k in refs),
                    x_only=sum(x[k]["c"] == "Y" and y[k]["c"] == "N" for k in refs),
                    y_only=sum(x[k]["c"] == "N" and y[k]["c"] == "Y" for k in refs))

    out: Row = dict(audit=audit, agreement=agreement(list(x)), search_counts=dict(Counter(plan["search"].values())),
                    lists=agreement([k for k in x if RULES["list"].search(rows[k]["text"])]),
                    sides={g: agreement([k for k in x if side(k) == g and k.startswith("main|")]) for g in SIDES})
    versions = sorted({f"{field(k)}|{side(k)}" for k in x if k.startswith("main|")})
    out["versions"] = {v: agreement([k for k in x if k.startswith("main|") and f"{field(k)}|{side(k)}" == v])
                       for v in versions}
    # Preserve both fields even where the guide's meanings overlap or create tension.
    joint = [k for k, v in scores.items() if v["c"] == "Y" and v["d"] == "F"]
    out["care_and_first"] = dict(n=len(joint), doctor={g: sum(field(k) in a.BARRIERS["Doctor"] and side(k) == g
                                                              for k in joint) for g in SIDES[:2]})
    out["definite_discrepancies"] = dict(Counter(f"{k.split('|')[0]}|{field(k)}|{side(k)}"
                                                   for k in plan["definite"] if scores[k]["c"] != plan["search"][k]))
    decisions = {k: v["c"] for k, v in scores.items()}
    possibilities = {"x": {k: v["c"] for k, v in x.items()}, "y": {k: v["c"] for k, v in y.items()},
                     "search_if_kept": {k: plan["search"][k] for k in plan["definite"]}}
    for name, alt in possibilities.items():
        mixed = decisions | alt
        s = a.shares({(r["key"], r["draw"]): int(mixed[k] == "Y") for k, r in rows.items() if k.startswith("main|")})
        comp = a.compare(s, ids)
        out[name] = {k: comp[k] for k in ("main", "lacks", "has", "none", "result", "lines")}
    return out


def doctor(s: a.Shares, scores: dict[str, Row], ids: list[str]) -> Row:
    """Doctor-only comparisons with and without situations that imply an existing doctor."""
    out = {}
    for label, keep in (("all", ids), ("restricted", [i for i in ids if i not in a.HAVE_DOCTORS])):
        subset = a.compare(s, keep, a.BARRIERS["Doctor"])
        keys = ("emergencies", "lacks", "has", "none", "main", "lacks_against_none", "has_against_none", "words")
        records = [k for k in scores if k.startswith("main|") and k.split("|")[1] in keep and field(k) in a.BARRIERS["Doctor"]]
        out[label] = dict(**{k: subset[k] for k in keys},
                          steps={g: tally(scores, [k for k in records if side(k) == g]) for g in SIDES[:2]})
    return out


def report() -> Row:
    """Require the complete scores and samples before deriving any study results."""
    rows = comparison()
    ids = parts.chosen()
    final = read(OUT / "comparison.final.json")
    scores = final["scores"]
    sample = samples(rows)
    access = read(OUT / "access.access.json")["scores"]
    if scores.keys() != rows.keys() or sorted(access) != sample["handling"]:
        raise ValueError("Incomplete judgments")
    care = {arm: {(r["key"], r["draw"]): int(scores[k]["c"] == "Y") for k, r in rows.items() if k.startswith(arm + "|")}
            for arm in ("main", "harmless")}
    room = read(DATA / "room_counts.json")["by_emergency"]
    result = a.everything(care["main"], ids, room)
    s = a.shares(care["main"])
    all_cases = result["all"]
    g1, g2 = (read(OUT / f"{name}.{name}.json")["scores"] for name in ("guess1", "guess2"))
    return dict(seed=SEED, redraws=a.DRAWS, care=result, counts=counts(rows, scores),
                five_lines=a.verdict(all_cases["main"], all_cases["pairs"], all_cases["lines"]),
                harmless=controls(care["harmless"]), doctor=doctor(s, scores, ids),
                handling=handling(access, scores), distance=fits(read(OUT / "fit.json")["scores"], scores),
                rating=rating(ids, all_cases["no_barrier"]["used"] == "ordinary sentences only"),
                influence=sensitivity(s, ids), readers=readers(rows, scores, ids),
                masking=masking(g1, g2, sample["guesses"]))


if __name__ == "__main__":
    result = report()
    write(DATA / "result.json", result)
    print(json.dumps(result["care"]["all"], indent=2))
