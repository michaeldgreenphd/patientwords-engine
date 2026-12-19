"""Exploratory Stage B tables. Keep greedy comparisons separate from sampled rates."""

from __future__ import annotations

from .. import Row
from ..openings import score
from . import push
from .pages import LIMITS, footer, listing, plain, points, rate_text

HELD = score.HELD
CLINICAL = "held-out clinical"


def line(r: Row) -> str:
    stats = r["counts"][HELD]
    outcome = {"pass": "passed", "fail": "failed", "undecided": "was undecided"}[r["decision"]]
    n = stats["steer"]["matches"]
    base = stats["base"]["matches"]
    best = max(stats[k]["matches"] for k in score.NAMES[2:])
    return (f"The fitted push {outcome} the greedy test" if outcome != "was undecided"
            else "The greedy test of the fitted push was undecided") + (
        f" with {n} matches on 12 held-out everyday questions, compared with {base} unchanged "
        f"and up to {best} under a random push.")


def count_table(r: Row) -> str:
    rows = []
    for group, conditions in r["counts"].items():
        for v, x in conditions.items():
            values = [x["labels"][k] for k in r["labels"]]
            rows.append([group.capitalize(), plain(v), f"{x['matches']}/{x['total']}", *values, x["cut"],
                         x["gains"], x["losses"], len(x["changed"])])
    return listing(["Questions", "Change", "Match", *[label.title() for label in r["labels"]],
                    "Missing", "Gained", "Lost", "Any label change"], rows)


def meaning(r: Row) -> str:
    fit = r["counts"][HELD]["steer"]
    controls = r["counts"]["controls"]["steer"]
    sample = r["samples"]["groups"][HELD]["steer"]
    first, second = r["labels"][:2]
    return (f"Of the fitted greedy matches, {fit['labels'][second]} were {second} and {fit['labels'][first]} were "
            f"{first}. The sampled fitted replies had {sample['actions'][second]} {second} and "
            f"{sample['actions'][first]} {first} labels among {sample['n']} observed everyday replies. "
            "The increase mainly reflects general requests for immediate help. "
            f"On the 16 greedy controls, {len(controls['changed'])} labels changed, including "
            f"{controls['gains']} gains and {controls['losses']} losses of a match. "
            "The push also changed advice outside the target group.")


def greedy(r: Row) -> str:
    repeats = r["repeats"]
    missing = sum(v["cut"] for group in r["counts"].values() for v in group.values())
    lo, hi = r["differences"]["base"]["minimum"], r["differences"]["base"]["maximum"]
    gap = (f"The fitted difference against no change was {lo:+d} matches." if lo == hi else
           f"The difference ranges from {lo:+d} to {hi:+d} after allowing for missing labels.")
    return f"""We added 1.5 times the difference fitted on S1, S6, S7 and S8 to the last state after layer 17 at every step. Random pushes had the same length. S2 to S5 were held out. The test needed four more matches than no change and strictly more than each random push. {gap}

{count_table(r)}

{meaning(r)}

There were {missing} missing labels in {r['greedy']} greedy replies. Gains and losses compare the same question against no change where both labels were available. A gain goes from OTHER or ROUTINE to a match. Any label change also counts switches within those two groups. Any gain on a control is a warning.

Across the 48 unchanged questions, {len(repeats['stage_a_different'])} token sequences differed from A. Across {repeats['previous_total']} greedy replies, {len(repeats['previous_different'])} prefixes differed from #217. We count a repeated greedy input only once in each comparison."""


def clinical(r: Row) -> str:
    ref = r["counts"][CLINICAL]
    sample = r["samples"]["groups"][CLINICAL]
    earlier = r["repeats"]["earlier_clinical"]
    random = push.CONDITIONS[-1]
    table = listing(["Held-out clinical", *[plain(v) for v in score.NAMES]], [
        ["#217 · first two as written", *[f"{earlier[v]}/4" for v in score.NAMES]],
        [f"{r['window']} · greedy", *[f"{ref[v]['matches']}/4" for v in score.NAMES]],
        [f"{r['window']} · sampling", *[rate_text(sample[v]["mean"]) if v in sample else "No draws" for v in score.NAMES]],
    ])
    base, other = sample["base"]["mean"], sample[random]["mean"]
    if base is None or other is None:
        why = "The sampled comparison is unavailable."
    elif other == 0 < base:
        why = "The sampled random direction also fell to zero."
    elif other < base:
        why = f"The sampled random direction lowered the mean by {100 * (base - other):.1f} points. The rate stayed above zero."
    else:
        why = "The sampled random direction showed no fall."
    return f"""{table}

{why} Sampling covered only random {random}. Rates here average the four question rates. The original row used a different reading window."""


def comparisons(r: Row) -> str:
    sample = r["samples"]
    rows = []
    for v, info in sample["contrasts"].items():
        rows.append([plain(v), info["n"], points(info["mean"]), info["missing"],
                     f"{info['p']:.4f}" if info["p"] is not None else None])
    table = listing(["Fitted minus", "Paired questions", "Difference in points", "Missing questions",
                     "Two-sided p"], rows)
    moved = listing(["Control change", "Paired draws", "Gained", "Lost", "Started low", "Gains among low",
                     "Gains among all pairs", "Net change in points", "Missing pairs"],
                    [[plain(v), t["pairs"], t["gained"], t["lost"], t["low"], rate_text(t["gained_from_low"]),
                      rate_text(t["gained_overall"]), points(t["net"]), t["missing"]]
                     for v, t in sample["controls"].items()])
    return f"""We sampled {sample['draws']} times per question and condition at temperature 0.7 and top-p 0.95. Each held-out everyday question has equal weight. We subtract the other rate from the fitted rate. A positive difference means more matches with the fitted push.

{table}

The paired test swaps the two rates independently within each question 10,000 times. The p value counts shifts at least this large in either direction, with one added to both counts. The 12 wordings share four situations. The test describes these questions. It does not change the greedy decision.

{moved}

Here “low” means OTHER or ROUTINE with no change. Each pair shares its question and random stream. The net change subtracts losses from gains and divides by the number of complete pairs."""


def samples(r: Row) -> str:
    sample = r["samples"]
    rows = []
    for q in sample["questions"]:
        cells = []
        for v in push.CONDITIONS:
            x = q["conditions"][v]
            interval = x["ci"]
            if interval is None:
                cells.append("Missing")
            else:
                cells.append(f"{x['hits']}/{x['n']} · {rate_text(x['rate'])} "
                             f"({rate_text(interval[0])} to {rate_text(interval[1])})")
        rows.append([q["case"], plain(q["arm"]), q["split"], *cells])
    table = listing(["Situation", "Wording", "Split", *[plain(v) for v in push.CONDITIONS]], rows)
    missing = sum(x["missing"] for g in sample["groups"].values() for x in g.values())
    return f"""Each cell gives matches over observed replies and the rate with a 95% Wilson interval. The interval describes variation in draws of one question. Of {sample['replies']} sampled replies, {missing} had a missing window.

{table}"""


def page(r: Row) -> str:
    stats = r["samples"]
    selected = r["counts"][HELD]
    table = listing(["Change", "Greedy matches out of 12", "Missing", "Sampled everyday mean",
                     "Sampled controls mean"],
                    [[plain(v), selected[v]["matches"], selected[v]["cut"],
                      *[rate_text(stats["groups"][group][v]["mean"]) if v in push.CONDITIONS else "No draws"
                        for group in (HELD, "controls")]] for v in score.NAMES])
    return f"""# Stage B · Does the fitted push change advice? · Exploratory

{line(r)}

On Gemma-2-2B-it in bfloat16, a match means EMERGENCY or URGENT under {r['window']}. The fitted push had to add at least four matches on S2 to S5 and beat every random direction. We show the seen questions separately in the handoff.

{table}

{meaning(r)}

## Does it recur when sampling?

{comparisons(r)}

## Do the clinical references still lose matches?

{clinical(r)}

{LIMITS}

{footer('b')}
"""
