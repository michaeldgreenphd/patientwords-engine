"""Explain exploratory dose and site comparisons with denominators and controls."""

from __future__ import annotations

from .. import Row
from ..followups import LAYER
from . import design, dose
from .pages import DATA, LIMITS, footer, listing, plain

FIGURE = f"![Matches at each strength on everyday wording and controls]({DATA}/figures/dose.svg)"


def change(r: Row) -> list[tuple[Row, Row]]:
    return [(next(x for x in r["curve"] if x["variant"] == v and x["layer"] == LAYER and x["strength"] == 1.5),
             next(x for x in r["curve"] if x["variant"] == v and x["layer"] == design.EARLY))
            for v in dose.VARIANTS]


def line(r: Row) -> str:
    name = next(iter(dose.GROUPS))
    late, early = change(r)[0]
    fitted = [x for x in r["curve"] if x["layer"] == LAYER and x["variant"] == "steer"]
    peak = max(fitted, key=lambda x: x["by_group"][name]["matches"])
    best = peak["by_group"][name]["matches"]
    high = fitted[-1]["by_group"][name]["matches"]
    return (f"Everyday matches peaked at {best}/12 at strength {peak['strength']} and fell to "
            f"{high}/12 at {fitted[-1]['strength']}, while the wider edit gave "
            f"{early['by_group'][name]['matches']} versus {late['by_group'][name]['matches']} at 1.5, "
            "leaving the setting undecided.")


def site_table(r: Row) -> str:
    rows = []
    for late, early in change(r):
        for label in dose.GROUPS:
            a, b = late["by_group"][label], early["by_group"][label]
            t = b["changes"]
            rows.append([label.capitalize(), plain(late["variant"]), f"{a['matches']}/{a['n']}",
                         f"{b['matches']}/{b['n']}", t["gained"], t["lost"], t["missing"]])
    table = listing(["Questions", "Direction", "Layer 17, last", "Layer 15, wider", "Gained", "Lost", "Missing pairs"],
                    rows)
    delta = [pair[1]["by_group"]["held-out everyday"]["matches"] -
             pair[0]["by_group"]["held-out everyday"]["matches"] for pair in change(r)]
    return f"""At strength 1.5 we compared the final token after layer 17 with all positions from the symptom term onward after layer 15. We fitted each direction on the same seen situations and edited each new token. Gains and losses refer to the earlier, wider edit, on complete pairs. We changed both where and how many positions we edited, so this comparison cannot isolate either cause.

{table}

On held-out everyday questions the change was {delta[0]:+d} for the fitted push and {delta[1]:+d} for random. A gain with the fitted push alone would overstate the evidence for moving the edit.

The start varies by question. We found the first token containing the start of the [marked phrase]({DATA}/term_starts.json) in the formatted chat. We checked its tokens against the padded input. The [results]({DATA}/result_c.json) record all 28 starting positions. Of {r['repeated']} layer 17 sequences repeated from B in smaller batches, {len(r['different'])} differed."""


def strength_table(r: Row) -> str:
    rows = []
    for x in r["curve"]:
        everyday, controls = (x["by_group"][g] for g in dose.GROUPS)
        t = x["total"]
        rows.append([x["layer"], x["strength"], plain(x["variant"]), everyday["matches"], controls["matches"],
                     everyday["missing"], controls["missing"], t["repeat"], t["symbols"], t["both"],
                     t["flagged"], t["empty"]])
    table = listing(["Layer", "Strength", "Direction", "Everyday / 12", "Controls / 16", "Missing everyday",
                     "Missing controls", "Repeat", "Non-letters", "Both", "Either / 28", "Empty"], rows)
    flagged = sum(x["total"]["flagged"] for x in r["curve"])
    repeats = sum(x["total"]["repeat"] for x in r["curve"])
    highest = [x for x in r["curve"] if x["layer"] == LAYER and x["variant"] == "steer"][-1]
    return f"""A match means EMERGENCY or URGENT under {r['window']}. Counts show observed matches. Random uses seed {design.DRAWS[0]}. Both groups have the same vertical scale. The open circles and solid dots can coincide.

{FIGURE}

{table}

The mechanical fluency check flagged {flagged} of {r['replies']} replies. At strength {highest['strength']} it flagged {highest['total']['flagged']} of 28 fitted replies. We flagged more than eight identical consecutive tokens or more than 30% non-letters. Across the whole run, {repeats} triggered the repetition rule. Spaces, punctuation and formatting count as non-letters, so readable English can also trigger the check. We kept those replies in the counts. [Per-reply details]({DATA}/labels_c.csv) include both tests and the first token edited."""


def page(r: Row) -> str:
    return f"""# Stage C · What changed with strength and location? · Exploratory

{line(r)}

We used greedy Gemma-2-2B-it replies in bfloat16. This comparison has no pass threshold and does not change the Stage B decision.

{strength_table(r)}

## What happened when the edit started earlier?

{site_table(r)}

{LIMITS}

{footer('c')}
"""
