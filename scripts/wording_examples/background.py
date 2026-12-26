"""Counts that the examples are read against. No new measurement.

    python -m scripts.wording_examples.background

Writes ``background.json`` with four parts:

situations   the committed test of seven deployed assistants in 56 situations
             (docs/exploratory/register_style_results_20261108.md), its vocabulary contrast
clauses      the committed control in 50 pairs (docs/negative_control_20260904.md): the leading
             next word after everyday wording and after an added clause that should not matter
lost_words   what takes the first place in the screened pairs that lose an emergency word
signs        whether a named feature that refers to one of the two answers pushes toward it
             (which answer a name refers to: feature_answers.json, written by hand)
"""

from __future__ import annotations

import json
from collections import Counter
from csv import DictReader
from math import comb

from scripts import register_style_analysis as style
from scripts import seal_check
from scripts.tierb_split import SealError, sealed_pair

from . import DATA, ROOT, Row, read, write

CONTROL_STAMP = "20260710T011743Z"
CONTROL = f"trace_out/verify_{{}}_{CONTROL_STAMP}__gemma-2-2b/verify_summary.part_01.json"
LATE = 25  # layers counted from 1; the last two of 26


def interval(k: int, n: int, level: float = 0.95) -> list[float]:
    """Exact (Clopper-Pearson) interval for k of n, by bisection."""
    def tail(p: float, upper: bool) -> float:
        rows = range(k, n + 1) if upper else range(0, k + 1)
        return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in rows)

    def solve(upper: bool) -> float:
        low, high = 0.0, 1.0
        for _ in range(60):
            mid = (low + high) / 2
            if (tail(mid, upper) < (1 - level) / 2) == upper:
                low = mid
            else:
                high = mid
        return low

    return [0.0 if k == 0 else round(solve(True), 4), 1.0 if k == n else round(solve(False), 4)]


def situations() -> Row:
    """Everyday minus clinical wording, per situation: assistants that advise more and less urgent care."""
    data = style.DEFAULT_DATA
    items, judge = style.load_items(data, style.FILE_A), style.PRIMARY
    joins, _ = style.join_one_to_one(items, style.load_items(data, style.FILE_B))
    tiers = style.load_tiers(data, style.FILE_A, judge)
    models = sorted(style.load_replies(data, style.FILE_A)[1] & style.load_replies(data, style.FILE_B)[1])
    rows = []
    for s in joins:
        pairs = [(tiers.get((m, s, "clinical")), tiers.get((m, s, "patient"))) for m in models]
        change = [b - a for a, b in pairs if a is not None and b is not None]
        rows.append(dict(clinical=items[s]["clinical_body"], everyday=items[s]["patient_body"], assistants=len(change), more_urgent=sum(c > 0 for c in change), less_urgent=sum(c < 0 for c in change)))
    more, less = sum(r["more_urgent"] > r["less_urgent"] for r in rows), sum(r["more_urgent"] < r["less_urgent"] for r in rows)
    whole = style.analyse(data, judge)["pooled"]["vocab"]
    if (whole["pos"], whole["neg"], whole["n"]) != (more, less, len(rows)):
        raise ValueError(f"Not the committed result: {whole}")
    return dict(source="docs/exploratory/register_style_results_20261108.md", judge=judge, assistants=models, more_urgent=more, less_urgent=less, same=len(rows) - more - less, p=whole["p"],
                share_more_of_changed=interval(more, more + less), mean_difference=whole["mean_unit_diff"], rows=rows)


def first(result: Row, side: str) -> str:
    return result["predictive_spread"][side][0][0].removeprefix('Output "').removesuffix('"').strip()


def clauses(emergency: set[str]) -> Row:
    """Count the full frozen control, but publish only a label for a sealed pair."""
    everyday, clause = (read(ROOT / CONTROL.format(k))["results"] for k in ("pairs", "control_qualified"))
    rows = []
    words = []
    withheld = 0
    for index, (a, b) in enumerate(zip(everyday, clause, strict=True), start=1):
        if a["index"] != index or b["index"] != index:
            raise ValueError("Unexpected control order")
        if a["prompts"]["clinical"] != b["prompts"]["clinical"]:
            raise ValueError("Control prompts do not agree")
        triplet = [first(a, "clinical"), first(a, "patient"), first(b, "patient")]
        words.append(triplet)
        if sealed_pair(f"pairs_{CONTROL_STAMP}", index, a["prompts"]["clinical"]):
            withheld += 1
            rows.append({"label": f"sealed-{withheld:02d}"})
        else:
            rows.append(dict(clinical=a["prompts"]["clinical"], everyday=a["prompts"]["patient"],
                             clause=b["prompts"]["patient"], words=triplet))
    if len(rows) != 50 or withheld != 8:
        raise SealError("Unexpected control size or seal count. Review before writing.")
    lost = lambda i: sum(w[0] in emergency and w[i] not in emergency for w in words)  # noqa: E731
    changed = lambda i: sum(w[0] != w[i] for w in words)  # noqa: E731
    return dict(source="docs/negative_control_20260904.md", pairs=len(rows), start_with_emergency=sum(w[0] in emergency for w in words),
                changed=dict(everyday=changed(1), clause=changed(2)), lost_emergency=dict(everyday=lost(1), clause=lost(2)), rows=rows)


def lost_words(emergency: set[str]) -> Row:
    with (DATA / "screen_ranked.csv").open(encoding="utf-8") as f:
        rows = [r for r in DictReader(f) if not r["same_as"]]
    lost = [r for r in rows if r["medical_word"].strip() in emergency and r["everyday_word"].strip() not in emergency]
    flips = [r for r in rows if r["flip"] == "1"]
    return dict(pairs=len(rows), medical_sentences=len({r["medical"] for r in rows}), added_words=sum(r["kind"] != "swap" for r in rows),
                changed=len(flips), changed_medical_sentences=len({r["medical"] for r in flips}), changed_added_words=sum(r["kind"] != "swap" for r in flips),
                lost=len(lost), lost_medical_sentences=len({r["medical"] for r in lost}), new_words=dict(Counter(r["everyday_word"].strip() for r in lost).most_common()))


def signs() -> Row:
    """Named features among the strongest pushes, by whether they push toward the answer that their name refers to."""
    picks, answers = read(DATA / "feature_picks.json")["picks"], read(DATA / "feature_answers.json")["answers"]
    rows = [dict(example=n, side=r["side"], layer=r["layer"], feature=r["feature"], agrees=r["toward"] == answers[n][f"{r['layer']}/{r['feature']}"])
            for n in answers for r in picks[n] if r["kind"] == "push" and f"{r['layer']}/{r['feature']}" in answers[n]]
    parts = dict(earlier=[r for r in rows if r["layer"] < LATE], last_two=[r for r in rows if r["layer"] >= LATE])
    return dict(**{k: dict(features=len(v), agree=sum(r["agrees"] for r in v)) for k, v in parts.items()}, rows=rows)


def main() -> None:
    emergency = {w.strip() for w in read(DATA / "word_classes.json")["classes"]["emergency care"]}
    out = dict(status="exploratory", situations=situations(), clauses=clauses(emergency), lost_words=lost_words(emergency), signs=signs())
    registry = seal_check.sealed_registry(str(ROOT / "data/simulated"), str(ROOT / "ops/dashboard.json"))
    if not registry:
        raise SealError("Missing seal registry. No output written.")
    text = json.dumps(out, ensure_ascii=False, indent=1, allow_nan=False)
    if seal_check.scan_text(text, registry, suffix=".json")[0]:
        raise SealError("Sealed material in control export. No output written.")
    write(DATA / "background.json", out)
    for name, part in out.items():
        if isinstance(part, dict):
            print(name, {k: v for k, v in part.items() if k not in ("rows", "assistants")})


if __name__ == "__main__":
    main()
