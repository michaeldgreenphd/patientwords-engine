"""Post-screen challenges to the visibility of a meaning. Only the archived top eight."""

from __future__ import annotations

from collections import Counter, defaultdict
from math import fsum

from . import DATA, Row, place, read
from .ordinary import accuracy, local
from .report_lens import agreement_window
from .report_tables import identify
from .trajectory import leader


def limited(row: Row, rank: int, omit: str | None = None) -> list[str | None]:
    """Recompute both displayed masses from the matched entries alone, preserving missing lists."""
    if not 1 <= rank <= 8:
        raise ValueError("Rank outside the archive")
    words = [set(side) - {omit} for side in row["words"]]
    result: list[str | None] = [None] * 48
    for index, hits in row["matches"].items():
        masses = [fsum(p for j, token, p in group if j <= rank and token.strip().casefold() in allowed)
                  if allowed else None for group, allowed in zip(hits, words, strict=True)]
        result[int(index)] = leader(*masses)
    if rank == 8 and omit is None and result != row["lead"]:
        raise ValueError("Failed to reproduce the original lead")
    return result


def first(measurements: dict[str, list[str | None]], side: str) -> int | None:
    return agreement_window({k: [v == side for v in values] for k, values in measurements.items()})["first"]


def challenge(series: dict[str, Row]) -> Row:
    """Hold lens and two-visit requirements constant as the display narrows."""
    if len(series) != 3:
        raise ValueError("Expected all lenses")
    words = next(iter(series.values()))["words"]
    if any(r["words"] != words or len(r["seen"]) != 48 for r in series.values()):
        raise ValueError("Different word sets or coverage")
    seen = [hit for row in series.values() for hit in row["seen"]]
    cuts: Row = {"intended": [], "alternative": []}
    for rank in range(1, 9):
        votes = {name: limited(r, rank) for name, r in series.items()}
        for label in cuts:
            cuts[label].append(first(votes, label))
    leave = {w: first({name: limited(r, 8, w) for name, r in series.items()}, "alternative")
             for w in words[1]}
    return dict(strings=[len(side) for side in words], displays=len(seen),
                seen_intended=sum(a for a, b in seen), seen_alternative=sum(b for a, b in seen),
                seen_together=sum(a and b for a, b in seen), first_by_rank=cuts,
                first_without_alternative_word=leave)


def phase_histogram(group: list[Row]) -> Row:
    """Include every pair in each column. No deduplication in this main summary."""
    phases = ["before", "pass1", "pass2", "pass3", "after", "unresolved"]
    hist = {}
    for i in range(8):
        counts = Counter("unresolved" if v is None else place(v)[0] for v in
                         (r["first_by_rank"]["alternative"][i] for r in group))
        hist[str(i+1)] = {p: counts[p] for p in phases}
    return hist


def visibility(rows: list[Row]) -> Row:
    """Repeated visits, prompts and fitted lenses are related, not independent measurements."""
    if not rows or any(len(v) != 48 for v in rows):
        raise ValueError("Expected full visibility series")
    return dict(series=len(rows), hits=[sum(int(row[i]) for row in rows) for i in range(48)],
                windows=[sum(int(row[i] and row[i+1]) for row in rows) for i in range(47)])


def fact_positions(truth: Row, names: list[str]) -> tuple[Row, list[Row]]:
    """Use the actual first generated piece with spaces, at the phrase instead of the last token."""
    questions = read(DATA / "hosted_facts.json")["items"]
    records = local("hosted_facts")
    out = []
    index = {questions[k]["name"]: r for k, r in records.items()}
    for lens in names:
        tops = {questions[k]["name"]: row["readings"][0][lens][0] for k, row in records.items()}
        out.extend(dict(lens=lens, **r) for r in accuracy(tops, truth)["visits"])
    view: Row = {}
    for name, keys in [("all", list(truth)), ("nonblank", [k for k, v in truth.items() if v.strip()])]:
        view[name] = visibility([[r["rank"] is not None for r in out if r["fact"] == k and r["lens"] == lens]
                                 for k in keys for lens in names])
    keep = [k for k in truth if truth[k].strip()]
    if len({truth[k] for k in keep}) != len(keep):
        raise ValueError("Repeated nonblank target")
    for same, label in ((True, "correct"), (False, "other")):
        # The same two lenses must both display the same target twice.
        series = [[all(truth[target] in index[k]["readings"][0][lens][0][i] for lens in names)
                   for i in range(48)] for k in keep for target in keep if (k == target) == same]
        view["both_"+label] = visibility(series)
    return view, out


def audit(rows: list[Row], vocab: Row, targets: Row, subsets: Row) -> tuple[Row, list[Row]]:
    """Use the same stage 2 table that readers can inspect in the released CSV."""
    keys = ("pair", "task", "site", "form", "side")
    by_key: dict[tuple, Row] = defaultdict(dict)
    for r in rows:
        if r["kind"] == "lens":
            cell = by_key[tuple(r[k] for k in keys)]
            if r["lens"] in cell:
                raise ValueError("Repeated lens")
            cell[r["lens"]] = r
    table = []
    for key, group in sorted(by_key.items()):
        record = dict(zip(keys, key, strict=True))
        ids = vocab[record["pair"]]["vocabulary"][record["form"]]
        table.append(dict(record, eligible_token_ids=[len(s) for s in ids], **challenge(group)))
    primary = [r for r in table if r["pair"] in subsets["qualifying"] and r["task"] == "questions"
               and r["site"] == "phrase" and r["form"] == "exact" and r["side"] == "everyday"]
    if len(primary) != len(subsets["qualifying"]):
        raise ValueError("Missing primary rank tests")
    fitted = read(DATA / "protocol.json")["lenses"][1:]
    key_stats, details = fact_positions(targets, fitted)
    examples = {}
    for section in ("anchor_term", "anchor_shift"):
        individuals = {}
        for r in rows:
            if r["kind"] == "pair_profile" and r["pair"] in subsets[section]:
                individuals[r["questions"]] = min(r["pair"], individuals.get(r["questions"], r["pair"]))
        members = sorted(individuals.values())
        summary = {}
        for task in ("questions", "raw"):
            for side, form, target in (("medical", "widened", 0), ("everyday", "exact", 1)):
                hits = [[v[target] for v in by_key[k, task, "phrase", form, side][lens]["seen"]]
                        for k in members for lens in fitted]
                summary["/".join((task, side, form))] = visibility(hits)
        examples[section] = dict(distinct=members, fitted=summary)
    metrics = dict(n=len(primary), more_alternatives=sum(r["strings"][1] > r["strings"][0] for r in primary),
                   first_by_rank=phase_histogram(primary), fitted_names=fitted, phrase_facts=key_stats,
                   examples=examples, note="Post hoc. Rank arrays use cutoffs 1 to 8. Omission removes that "
                   "display string in all lenses. A missing list or tie has no leader. Visits indexed from zero. "
                   "Visibility counts lens-visit hits, including displayed zeros. Overlapping visits are dependent.")
    return metrics, identify("rank_display", table) + identify("fact_phrase", details)
