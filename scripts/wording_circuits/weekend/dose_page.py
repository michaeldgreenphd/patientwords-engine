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
    tallies = [x["by_group"][name]["matches"] for x in r["curve"]
               if x["layer"] == LAYER and x["variant"] == "steer"]
    return (f"Fitted strengths produced {min(tallies)} to {max(tallies)} matches out of 12, and the earlier, wider edit "
            f"gave {early['by_group'][name]['matches']} versus {late['by_group'][name]['matches']} at 1.5, "
            "leaving the choice of setting undecided.")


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
    return f"""At strength 1.5 we compared the final token after layer 17 with all positions from the symptom term onward after layer 15. We fitted each direction on the same seen situations and edited each new token. Gains and losses refer to the earlier, wider edit, on complete pairs. We changed both where and how many positions we edited, so this comparison cannot isolate either cause.

{table}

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
    return f"""A match means EMERGENCY or URGENT under {r['window']}. Counts show observed matches. Random uses seed {design.DRAWS[0]}. Both groups have the same vertical scale. The open circles and solid dots can coincide.

{FIGURE}

{table}

The mechanical fluency check flagged {flagged} of {r['replies']} replies. We flagged more than eight identical consecutive tokens or more than 30% non-letters. Spaces, punctuation and formatting count as non-letters, so readable English can also trigger the check. We kept those replies in the counts. [Per-reply details]({DATA}/labels_c.csv) include both tests and the first token edited."""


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
