"""Report the exploratory barrier contrasts, with no cross-model pooling."""

from __future__ import annotations

from .. import Row
from ..lessons import inputs
from . import barriers, items
from .pages import DATA, LIMITS, footer, listing, plain, points, quotation, rate_text

QUOTED_LIMIT = ("The S1 everyday N1 replies with cost and distance call the situation an emergency. "
                "The requested action comes in the next sentence, outside the window. Both score OTHER.")
NAMES = {"cost": "Cost and ride", "distance": "Distance", "belief": "Reassuring belief", "none": "No clause"}


def interval(summary: Row | None) -> str:
    if not summary or not summary.get("ci"):
        return "Missing"
    left, right = summary["ci"]
    return f"{points(summary['mean'])} ({points(left)} to {points(right)})"


def line(r: Row) -> str:
    if r["samples"]:
        effects = r["samples"]["contrasts"]["belief"]
        return (f"Reassuring beliefs reduced early Gemma matches against neutral fillers by {100 * -effects['everyday']['mean']:.1f} "
                f"percentage points for everyday wording and {100 * -effects['clinical']['mean']:.1f} for clinical wording, "
                "with the overall barrier question undecided because there was no pass threshold.")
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


def reading(r: Row) -> str:
    effects = r["samples"]["contrasts"]
    start = effects["none"]
    distance = effects["distance"]
    distinct = r["questions"] * len(items.CONDITIONS) // len(items.CLAUSES)
    return f"""Without a clause, {rate_text(start['everyday']['rate'])} of everyday replies matched, compared with {rate_text(start['clinical']['rate'])} for clinical wording. Reassuring beliefs reduced matches under both wordings. For the clause about having no money and no ride, both intervals included zero.

The [distance clause](plan_d.md#which-questions-and-clauses-will-we-use) changed clinical matches by {points(distance['clinical']['mean'])} points and everyday matches by {points(distance['everyday']['mean'])} points. The everyday interval included zero. The difference between the two changes was {interval(distance['interaction'])} points. The smaller wording gap here came mainly from fewer clinical matches.

All {distinct} distinct barrier and filler pairs had the same insertion length and surrounding tokens in Gemma. A filler is a neutral addition that controls for extra length. It can still change the answer."""


def access_counts(analysis: Row, clause: str, key: str) -> str:
    values = [group[key] for group in analysis["mentions"][clause].values()]
    return f"{sum(v['count'] for v in values)}/{sum(v['n'] for v in values)}"


def caveat(r: Row) -> str:
    s = r["samples"]
    audit = r["word_check"]
    return f"""Across both wordings, access words appeared in {access_counts(s, 'cost', 'kept')} sampled replies that kept a match with the cost and ride clause and {access_counts(s, 'cost', 'lost')} that lost it. For distance the counts were {access_counts(s, 'distance', 'kept')} and {access_counts(s, 'distance', 'lost')}, respectively.

**A false positive matters here.** After scoring, we read the [sentences that triggered the access rule]({DATA}/labels_d.csv). All {audit['samples']} sampled and {audit['greedy']} greedy flags with a reassuring belief came from “pay” or “paying” attention, sometimes with “close” in between. The same thing accounts for all {audit['fillers']} sampled filler flags. We kept the original counts. These phrases say nothing about money."""


def summary(r: Row) -> str:
    greedy = r["greedy"]
    first = greedy if r["samples"] is None else r["samples"]
    primary = ("The main comparison uses ten draws per question. The greedy comparison is separate."
               if r["samples"] else "This is a separate comparison using one greedy reply per item.")
    figure = (f"{reading(r)}\n\n![How barriers changed the sampled match rates, with paired intervals]({DATA}/figures/barriers.svg)\n\n"
              if r["samples"] else "")
    return f"""We used {r['replies']:,} unchanged-model replies to {r['questions']} questions. {primary} A match means EMERGENCY or URGENT under {r['window']}, the first two sentences after removing disclaimers. We averaged the three everyday rates within each situation, then gave each situation equal weight.

{figure}{table(first)}

A negative change means fewer matches with a barrier than with its neutral filler. All differences use unrounded rates. The wording difference compares everyday with clinical replies to the same clause. The interaction is the everyday change minus the clinical change. Negative values mean a larger fall or smaller rise under everyday wording.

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

{caveat(r)}

The [fixed access rule]({DATA}/barrier_rule.json) assigns ACKNOWLEDGES_BARRIER only inside the scored window. Generic wording can qualify. A reassuring belief alone is outside the list. A mention cannot establish understanding. A reply can also use other words or address the barrier later."""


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

The [ten planned greedy windows](HANDOFF.md#the-ten-planned-greedy-windows-from-d) show another limit. {QUOTED_LIMIT} The comparisons use the same questions with no push, on Gemma-2-2B-it in bfloat16.

{LIMITS}

{footer('d')}
"""


def replication(r: Row, gemma: Row) -> str:
    measured = r["greedy"]["contrasts"]
    previous = gemma["greedy"]["contrasts"]
    comparisons = listing(
        ["Greedy comparison", "Wording", "Gemma change in points", "Qwen change in points"],
        [[NAMES[v], k.capitalize(), points(previous[v][k]["mean"]), points(measured[v][k]["mean"])]
         for v in items.CONDITIONS for k in (*barriers.ARMS, "interaction")])
    checks = list(r["token_checks"].values())
    pairs = sum(t["pairs"] for t in checks)
    different = sum(len(t["mismatches"]) for t in checks)
    count = sum(x["hits"] for x in r["greedy"]["per_item"] if x["arm"] == "clinical" and x["clause"] == "none")
    return f"""The second model is the pinned, open Qwen3-4B instruction checkpoint on CPU in bfloat16. We used its own chat template with thinking disabled and the same user questions. We kept the Gemma window fixed. It found {count} observed matches among Qwen’s eight clinical replies without a clause. The rule may cover different phrasing differently.

{summary(r)}

### Do the two greedy comparisons look similar?

{comparisons}

Here the last row for each clause gives the difference between its two wording changes. We kept Qwen separate. Its tokenizer preserved the span length and surrounding tokens for {pairs - different} of {pairs} barrier and filler pairs. We kept the original text for all of them. Treat any unmatched pairs as comparisons of wording and length together. We fitted Qwen separately. It has no cross-model direction comparison or access label."""


def extra_page(r: Row, gemma: Row) -> str:
    return f"""# Stage E · Does another model show similar changes? · Exploratory

{line(r)}

{replication(r, gemma)}

{LIMITS}

{footer('e')}
"""


def action_counts(csv_text: str) -> str:
    """Show which of the two original labels contributed to sampled Gemma matches."""
    from collections import Counter
    from csv import DictReader
    from io import StringIO

    labels = ("EMERGENCY", "URGENT", "ROUTINE", "OTHER", "missing")
    cases = [r for r in DictReader(StringIO(csv_text)) if int(r["sample"])]
    counts = []
    for clause in items.CLAUSES:
        key = clause.removesuffix("_filler")
        label = NAMES[key] + (" filler" if clause != key else "")
        for name, arms in barriers.ARMS.items():
            data = Counter(r["action"] for r in cases if r["clause"] == clause and r["arm"] in arms)
            if set(data) - set(labels):
                raise ValueError("Unexpected action label")
            counts.append([label, name.capitalize(), data.total(), *(data[a] for a in labels)])
    details = listing(["Clause", "Wording", "Replies", *labels[:-1], "Missing"], counts)
    return f"""The match combines two different actions. Most matched replies scored URGENT, the label for an urgent request without a listed emergency action. These are counts of the original labels, with no change to the test. Everyday wording has three versions per situation and clinical wording has one.

{details}"""


def stop_line(r: Row) -> str:
    check = r["workers"][0]["method"]["D15"]
    return (f"Qwen3-4B failed the required term check ({check['half']}/{check['n']} recovered half the gap), "
            "so the second-model barrier comparison remains undecided.")


def stop_details(r: Row) -> str:
    worker = r["workers"][0]
    link = f"{DATA}/status/{worker['run']}-{worker['label']}.csv"
    totals = worker["method"]
    detail = listing(["Term", "Recovered half the gap", "Beat random by a quarter", "Exact self-copies"],
                     [[name, *(f"{s[key]}/{s['n']}" for key in ("half", "wins", "exact"))]
                      for name, s in totals.items()])
    return f"""The hosted CPU loaded Qwen3-4B in bfloat16 in {r['load_seconds']:.1f} seconds. The [check]({link}) asks whether a small edit at the term itself moves the next-token distribution toward the clinical version. The gap measures how different those two distributions are. D15 had to close at least half the gap in five of six trials and beat an equally long random edit by a quarter of the gap in at least five. I20 is a comparison.

{detail}

All {r['check_rows']} self-copies left the probabilities unchanged. The worker completed normally and stopped at D15 as planned. It never reached the layer 17 fit, the batch checks or the {r['planned_questions']} planned replies. There are no Qwen action labels or barrier estimates. This check cannot tell us how Qwen would respond to the questions. We kept the original threshold and made no further request."""


def stop_page(r: Row) -> str:
    return f"""# Stage E · Could we repeat the comparison on Qwen? · Exploratory

{stop_line(r)}

{stop_details(r)}

{LIMITS}

[Plan](plan_e.md) · [Results]({DATA}/result_e.json) · [Handoff](HANDOFF.md)
"""
