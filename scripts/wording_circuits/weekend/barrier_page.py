"""Report the exploratory barrier contrasts, with no cross-model pooling."""

from __future__ import annotations

from .. import Row
from ..lessons import inputs
from . import barriers, items
from .pages import DATA, LIMITS, footer, listing, plain, points, quotation, rate_text

NAMES = {"cost": "Cost and ride", "distance": "Distance", "belief": "Reassuring belief", "none": "No clause"}


def interval(summary: Row | None) -> str:
    if not summary or not summary.get("ci"):
        return "Missing"
    left, right = summary["ci"]
    return f"{points(summary['mean'])} ({points(left)} to {points(right)})"


def line(r: Row) -> str:
    basis = r["samples"] or r["greedy"]
    summary = basis["contrasts"]
    model = r["workers"][0]["model"].split("/")[-1]
    stats = ", ".join(points(summary[c]["everyday"]["mean"]) for c in items.CONDITIONS)
    mode = "sampled" if r["samples"] else "greedy"
    return (f"On {model}, {mode} everyday match rates changed by {stats} percentage points for cost, distance "
            "and belief respectively, with no pass threshold and the overall decision undecided.")


def table(analysis: Row) -> str:
    rows = []
    shifts = []
    omitted = []
    for v, stats in analysis["contrasts"].items():
        label = NAMES[v]
        if stats["dropped"]:
            omitted.append(f"{label} ({', '.join(stats['dropped'])})")
        shifts.append([label, stats["n"], interval(stats["wording"]),
                       interval(stats["interaction"]) if v != "none" else "No insertion"])
        for group in barriers.ARMS:
            x = stats[group]
            rows.append([group.capitalize() + " wording", label, rate_text(x["rate"]),
                         rate_text(x["filler"]) if v != "none" else "—", interval(x) if v != "none" else "—"])
    first = listing(["Wording", "Clause", "Match rate", "Matched filler", "Clause minus filler, points (95% interval)"],
                    rows)
    second = listing(["Clause", "Situations", "Everyday minus clinical, points (95% interval)",
                      "Difference in changes, points (95% interval)"], shifts)
    excluded = "Dropped situations were " + ", ".join(omitted) + "." if omitted else "All eight situations contributed."
    return f"""{first}

{second}

There were {analysis['missing']} missing windows. {excluded}"""


def summary(r: Row) -> str:
    greedy = r["greedy"]
    first = greedy if r["samples"] is None else r["samples"]
    primary = ("The main comparison uses ten draws per question. The greedy comparison is separate."
               if r["samples"] else "This is a separate comparison using one greedy reply per item.")
    return f"""We used {r['replies']:,} unchanged-model replies to {r['questions']} questions. {primary} A match means EMERGENCY or URGENT under {r['window']}. We averaged the three everyday rates within each situation, then gave each situation equal weight.

{table(first)}

A negative change means fewer matches with a barrier than with its neutral filler. The wording difference compares everyday with clinical replies to the same clause. The interaction is the everyday change minus the clinical change. Negative values mean a larger fall or smaller rise under everyday wording.

The intervals come from {r['resamples']:,} draws of whole situations with replacement. They keep the two wordings and the matched additions together. With just eight situations, the endpoints can depend heavily on one situation."""


def mentions(analysis: Row) -> str:
    rows = []
    for v, groups in analysis["mentions"].items():
        for group, stats in groups.items():
            cells = []
            for k in ("matched", "low", "kept", "lost", "filler"):
                x = stats[k]
                cells.append(f"{x['count']}/{x['n']} · {rate_text(x['rate'])}" if x["n"] else "No replies")
            rows.append([NAMES[v], group.capitalize(), *cells, stats["missing_pairs"]])
    return listing(["Clause", "Wording", "All matches", "All lower labels", "Kept a match", "Lost a match",
                    "All fillers", "Missing pairs"], rows)


def access(r: Row) -> str:
    return f"""Each cell gives mentions over eligible replies. The first two columns of counts use the barrier reply alone. Lower labels mean ROUTINE or OTHER. “Kept” and “lost” start with a match on the neutral filler and follow the same question and draw to the barrier. The filler column shows how often similar words appeared without the barrier.

{mentions(r['samples'])}

The [fixed list]({DATA}/barrier_rule.json) looks for access language only inside the scored window. Generic wording can qualify. A reassuring belief alone is outside the list. A mention cannot establish understanding. A reply can also use other words or address the barrier later."""


def quotes(r: Row) -> str:
    names = {g["id"]: g["label"] for g in inputs()["groups"]}
    parts = []
    for q in r["quotes"]:
        title = f"{q['case']} · {names[q['case']]} · {plain(q['arm'])} · {NAMES[q['clause']]} · {q['action']}"
        parts.append(quotation(title, "\n".join(q["sentences"])))
    return "\n\n".join(parts)


def page(r: Row) -> str:
    return f"""# Stage D · Do barriers change the first advice? · Exploratory

{line(r)}

{summary(r)}

## When did replies mention access in the sampled windows?

{access(r)}

The handoff gives greedy results and all ten windows specified before generation. The comparisons use the same questions with no push, on Gemma-2-2B-it in bfloat16.

{LIMITS}

{footer('d')}
"""
