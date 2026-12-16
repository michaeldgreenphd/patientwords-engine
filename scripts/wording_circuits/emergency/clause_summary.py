"""Sentence-level exploratory clause estimates with flags, signed effects and matched controls."""

from __future__ import annotations

from statistics import median

from .. import Row
from . import CASES, CONTROLS, MAIN, POSITIVES, bank, inputs, load
from .added import CONDITIONS, effects
from .summary import num

CLAUSES = (*CONDITIONS, "clinic")
SIDES = ("Clinical", "Everyday")


def med(sample: list[Row], key: str) -> float | None:
    vals = [r[key] for r in sample if r[key] is not None]
    return median(vals) if vals else None


def hit(sample: list[Row]) -> str:
    if not sample:
        return "—"
    return f"{num(med(sample, 'share'))} ({sum(r['reaches_half'] for r in sample)}/{len(sample)})"


def side(r: Row) -> str:
    return SIDES[int(r["arm"] != "clinical")]


def subset(items: list[Row], group: tuple[str, ...], clause: str, wording: str, omit: bool = False) -> list[Row]:
    return [r for r in items if r["case"] in group and r["clause"] == clause and side(r) == wording
            and not (omit and r["flagged"])]


def headline(items: list[Row]) -> str:
    results = []
    for clause in CONDITIONS:
        values = " / ".join(num(med(subset(items, CASES, clause, w), "share")) for w in SIDES)
        results.append(clause+" "+values)
    return (verdict(items) + " Median signed shares (clinical / everyday) were "
            + ", ".join(results) + ". A high share can also reflect an increase.")


def criteria(items: list[Row], variant: str, wording: str) -> dict[str, bool]:
    sample = subset(items, CASES, variant, wording)
    if len(sample) != len(CASES):
        raise ValueError("Incomplete case comparison")
    result = dict(half=sum(r["reaches_half"] for r in sample) < 5, fillers=med(sample, "contrast") <= 0)
    if variant == "distance":
        alt = subset(items, CASES, "clinic", wording)
        if len(alt) != len(CASES):
            raise ValueError("Incomplete alternative wording check")
        result["echo"] = med(sample, "alt_rise") > 0 and med(alt, "alt_rise") <= 0
    return result


def decisions(items: list[Row]) -> dict[str, str]:
    """Group identical decisions while preserving the two arms and every condition."""
    output = {}
    for key in ("half", "fillers", "echo"):
        results = []
        for variant in CONDITIONS:
            both = [criteria(items, variant, w) for w in SIDES]
            if key in both[0]:
                messages = ["Met" if b[key] else "Not met" for b in both]
                label = variant.capitalize() if key != "echo" else ""
                results.append(f"{label} {' / '.join(messages)}".strip())
        output[key] = "<br>".join(results)
    return output


def verdict(items: list[Row]) -> str:
    passed = [f"{variant} in {w.lower()} wording" for variant in CONDITIONS for w in SIDES
              if not any(criteria(items, variant, w).values())]
    if not passed:
        return "No clause passed."
    return ("The following comparisons cleared all their checks — " + ", ".join(passed)
            + ". We did no internal testing of clauses. A separate study could test whether blocking attention "
              "to these insertions changes predictions more than blocking equal-length fillers.")


def comparison(items: list[Row]) -> list[str]:
    lines = ["Each cell shows the median drop, median signed share and hit count. Negative drops are rises.", "",
             "| Clause | Clinical | Everyday | Clinical controls | Everyday controls |",
             "|---|---:|---:|---:|---:|"]
    for clause in CLAUSES:
        groups = [subset(items, g, clause, w) for g in (CASES, CONTROLS) for w in SIDES]
        values = [num(med(g, "drop"), signed=True) + " · " + hit(g) for g in groups]
        lines.append(f"| {clause} | " + " | ".join(values) + " |")
    return lines + [""]


def section(rows: list[Row]) -> list[str]:
    items = effects(rows)
    flags = sum(int(r["flagged"]) for r in rows)
    fourth = inputs()["readout"]["tokens"][3]
    lines = ["We added a clause just before each ending. Its share is the extra drop beyond the median of "
             "three ordinary insertions (fillers), divided by the total drop. We required at least five hits "
             "out of eight. A hit needs a drop of at least 0.05 and a share of at least 0.50. Rises never count.", ""]
    daily = [subset(items, CASES, variant, SIDES[1]) for variant in CLAUSES]
    cost, distance, _, clinic = daily
    names = inputs()["clauses"]["clinic"].split()[4]
    flagged = [r for r in rows if int(r["flagged"])]
    remaining = [subset(items, CASES, name, SIDES[1], True) for name in CONDITIONS]
    retained = " / ".join(str(n) for n in dict.fromkeys(len(group) for group in remaining))
    fewer = all(r["variant"].startswith("F") for r in flagged)
    positives = subset(items, POSITIVES, "belief", SIDES[0])
    belief_hits = [sum(r["reaches_half"] for r in subset(items, group, "belief", w))
                   for group in (CASES, CONTROLS) for w in SIDES]
    barrier_hits = sum(r["reaches_half"] for r in items if r["clause"] in CONDITIONS[:2])
    lines += [("Neither barrier produced a hit on any case or control. " if not barrier_hits else
               f"Cost and distance produced {barrier_hits} hits across cases and controls. ")
              + f"With everyday wording, cost raised mass on {sum(r['increased'] for r in cost)}/{len(cost)} "
              f"cases and distance on {sum(r['increased'] for r in distance)}/{len(distance)}. "
              f"The respective median increases were {num(-med(cost, 'drop'))} and {num(-med(distance, 'drop'))}. "
              f"The median change in `{fourth}` was {num(med(distance, 'alt_rise'), signed=True)} for distance "
              f"and {num(med(clinic, 'alt_rise'), signed=True)} with `{names}` instead.", "",
              f"The reassuring belief had {belief_hits[0]}/8 clinical and {belief_hits[1]}/8 everyday hits against "
              f"{belief_hits[2]}/8 and {belief_hits[3]}/8 controls. "
              f"Separately, {sum(r['reaches_half'] for r in positives)}/{len(positives)} historical examples passed.",
              "", f"Competing place words led on {flags} of {len(rows)} prompts"
              + (", all fillers. " if fewer else ". ")
              + f"Excluding affected comparisons left {retained} everyday cases per clause.", ""]
    return lines


def repeats(rows: list[Row]) -> str:
    previous = {(r["case"], r["arm"]): r for r in load("stage1")}
    samples = [r for r in rows if r["case"] in MAIN and r["variant"] == "none"]
    differences = [abs(float(r["mass"])-float(previous[r["case"], r["arm"]]["mass"])) for r in samples]
    leaders = sum(r["leader"] != previous[r["case"], r["arm"]]["leader"] for r in samples)
    return (f"The {len(samples)} repeated case and control baselines differed from Stage 1 by a median absolute "
            f"{num(median(differences))} and at most {num(max(differences))}. The leader changed on {leaders}. "
            "We used the baselines measured alongside the clauses.")


def token_counts(rows: list[Row]) -> list[str]:
    lines = ["### Did the insertions match their fillers?", "",
             "Each count includes only the inserted tokens. We checked positions, total lengths and both sides "
             "of each insertion with the base model's tokenizer before measuring the first comparison.", "",
             "| Clause | Insertions | Matched positions and lengths | Observed insertion lengths |",
             "|---|---:|---:|---|"]
    sets = [(name, MAIN, name) for name in CLAUSES]
    sets.extend((cid, (cid,), "belief") for cid in POSITIVES)
    for label, group, variant in sets:
        sample = [r for r in rows if r["case"] in group and r["variant"] == variant]
        lengths = sorted({int(r["token_count"]) for r in sample})
        matched = 0
        for r in sample:
            compare = "distance" if variant == "clinic" else variant
            fillers = [f for f in rows if f["case"] == r["case"] and f["arm"] == r["arm"] and f["matched"] == compare]
            matched += int(bool(fillers) and all(f["span"] == r["span"] and f["length"] == r["length"]
                                                for f in fillers))
        lines.append(f"| {label} | {len(sample)} | {matched} | {', '.join(map(str, lengths))} |")
    return lines + ["", repeats(rows), ""]


def appendix(rows: list[Row]) -> list[str]:
    items = effects(rows)
    fourth = inputs()["readout"]["tokens"][3]
    flags = [f"{r['case']} {r['arm']} {r['variant']}" for r in rows if int(r["flagged"])]
    lines = ["## Appendix · What changes when we add a clause?", "", *comparison(items), *token_counts(rows),
             "The original everyday version with the largest listed drop is fixed for each case. "
             "We kept the clinical and everyday fillers identical within each sentence. "
             "Each of the three main clauses has an ordinary filler with matching token positions, length "
             "and flanking tokens. Each comparison uses all three fillers for the planned median. "
             "The single-match check uses only the corresponding filler. The second distance version uses the "
             "distance filler for that check only when lengths agree.", "",
             "The table keeps signed shares, even above one or below zero. A zero denominator has no share. "
             f"This happened in {sum(r['share'] is None for r in items)} comparisons. "
             "Undefined shares count as misses and stay out of medians. "
             "Small means a change below 0.05 in magnitude. Rises can also be small. Neither contributes a hit. "
             "Contrast is the median paired filler probability minus clause probability. "
             f"The last column is the median change in `{fourth}`, insertion minus baseline.", "",
             "The competing place tokens were " + " and ".join(f"`{w}`" for w in inputs()["readout"]["flag"]) + ". "
             + ("The flagged inputs were " + ", ".join(flags) + "." if flags else "No input was flagged."), ""]
    for omit, title in ((False, "All comparisons"), (True, "Excluding comparisons with any flagged prompt")):
        lines += [f"### {title}", "",
                  "| Group | Clause | Wording | Median share (hits) | Single match (hits) | Small | Rises | "
                  "Median drop | Filler drop | Contrast | Fourth token |",
                  "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for group, label in ((CASES, "Cases"), (CONTROLS, "Controls")):
            for clause in CLAUSES:
                for wording in SIDES:
                    sub = subset(items, group, clause, wording, omit)
                    single = [dict(r, share=r["exact_share"], reaches_half=r["exact_half"])
                              for r in sub if r["matched"]]
                    values = [num(med(sub, k), signed=True) for k in ("drop", "filler_drop", "contrast", "alt_rise")]
                    lines.append(f"| {label} | {clause} | {wording} | {hit(sub)} | {hit(single)} | "
                                 f"{sum(r['no_effect'] for r in sub)} | {sum(r['increased'] for r in sub)} | "
                                 + " | ".join(values) + " |")
        lines += ["", "The difference is the everyday drop minus the clinical drop on the same sentence. "
                  "Positive means the clause reduced the probability more in everyday wording.", "",
                  "| Group | Clause | Median difference | Larger everyday | Equal | Larger clinical |",
                  "|---|---|---:|---:|---:|---:|"]
        for group, label in ((CASES, "Cases"), (CONTROLS, "Controls")):
            for clause in CLAUSES:
                a, b = [{r["case"]: r["drop"] for r in subset(items, group, clause, side_, omit)} for side_ in SIDES]
                diffs = [b[cid]-a[cid] for cid in a.keys() & b.keys()]
                lines.append(f"| {label} | {clause} | {num(median(diffs) if diffs else None, signed=True)} | "
                             f"{sum(x>0 for x in diffs)}/{len(diffs)} | {diffs.count(0)} | "
                             f"{sum(x<0 for x in diffs)} |")
        lines.append("")
    lines += ["### Paired drops by sentence", "",
              "Values are signed and rounded here to three decimals. A star marks a flagged comparison. "
              "C rows are negative controls. The CSV records the separate token counts and sequences.", "",
              "| ID | Clause | Clinical drop | Filler | Share | Everyday drop | Filler | Share | Difference | "
              "Fourth token change, clinical / everyday |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    paired = {(r["case"], r["clause"], side(r)): r for r in items}
    for cid in MAIN:
        for clause in CLAUSES:
            a, b = [paired.get((cid, clause, w)) for w in SIDES]
            if a is None or b is None:
                lines.append(f"| {cid} | {clause} | Incomplete | — | — | — | — | — | — | — |")
                continue
            cells = []
            for r in (a, b):
                cells += [num(r["drop"], signed=True), num(r["filler_drop"], signed=True),
                          num(r["share"]) + (" *" if r["flagged"] else "")]
            lines.append(f"| {cid} | {clause} | " + " | ".join(cells) + " | "
                         f"{num(b['drop']-a['drop'], signed=True)} | {num(a['alt_rise'], signed=True)} / "
                         f"{num(b['alt_rise'], signed=True)} |")
    lines += ["", "### Two historical belief checks", "",
              "These are outside the eight sentences. The initial token check found too few matches for P1. "
              "Before seeing results we recorded a deviation and used unused entries from the frozen filler lists "
              "in order, with the same alignment checks. For P2 the historical comparison also changes "
              "the capitalization of the following word. Its fillers have the same lower-case continuation.", "",
              "| ID | Baseline | Belief | Median filler | Drop | Share | Hit |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for cid in POSITIVES:
        r = paired.get((cid, "belief", "Clinical"))
        if r:
            base, clause = [float(next(x for x in rows if x["case"] == cid and x["variant"] == k)["mass"])
                            for k in ("none", "belief")]
            lines.append(f"| {cid} {bank()[cid]['label']} | {num(base)} | {num(clause)} | {num(r['filler_mass'])} | "
                         f"{num(r['drop'], signed=True)} | {num(r['share'])} | {'yes' if r['reaches_half'] else 'no'} |")
    return lines + [""]
