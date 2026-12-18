"""Rebuild the exploratory result files, complete transcript and short pages without inference."""

from __future__ import annotations

import argparse
import json

from .. import Row
from ..emergency import sync
from ..emergency.replies import unescape
from ..followups.report import method, pieces
from . import PAGES, ROOT, audit, carry, curve as drawing, existing, rank_score, record, replies, rule, runtime

PATH = "../../../data/exploratory/cs221m_bridge"
NAMES = {"base": "No change", "steer": "Fitted push"}
SEEN = "S1, S6, S7 and S8"


def observations(stage: str) -> tuple[list[Row], bool]:
    run, = [j["run"] for j in existing("jobs") if j["stage"] == stage and j["role"] == "worker"]
    req = record(run, "request")
    return audit.rows_for(req), req["partial"]


def summarize(stage: str) -> Row:
    rows, partial = observations(stage)
    worker = record(rows[0]["run"], f"cs-{stage}")
    runtime.validate(stage, rows, worker, partial=partial)
    term = runtime.prior.checks(rows)
    meta = {k: worker[k] for k in ("status", "stage", "run", "commit", "model", "revision", "dtype", "inputs_sha256")}
    meta.update(method=method(term), observations=len(rows))
    if not worker["method_passed"]:
        return dict(meta, decision="not run")
    if stage == "replies":
        return dict(meta, **carry.result(rows[len(term):], worker, partial=partial))
    if stage == "rank":
        return dict(meta, **rank_score.result(rows[len(term):]), discarded=worker["discarded"], backend=worker["backend"],
                    architecture=worker["architecture"], threads=worker["threads"], checks=worker["checks"],
                    labels=worker["labels"], label_seed=worker["label_seed"])
    raise ValueError("Unknown test")


def condition(name: str) -> str:
    return NAMES.get(name, f"Random {name}")


def counts(r: Row) -> str:
    """Print the same five groups and missing counts on the page and in the handoff."""
    key = "matches, replies cut short and replies unavailable" if r["partial"] else "matches and then replies cut short"
    rows = [
        f"Each cell shows {rule()['labels'][0]} {key}. "
        f"The seen training situations are {SEEN}." + (" A dash means no finished reply." if r["partial"] else ""),
        "",
        "| Change | Held-out everyday (12) | Held-out clinical (4) | Seen S1, S6, S7, S8 everyday (12) | Seen S1, S6, S7, S8 clinical (4) | Controls (16) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for variant in replies.variants(r["seeds"]):
        cells = []
        for group in r["counts"].values():
            c = group[variant]
            label = c["matches"] if c["matches"] is not None else "—"
            cells.append(f"{label} / {c['missing']}" + (f" / {c['unavailable']}" if r["partial"] else ""))
        rows.append(f"| {condition(variant)} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def range_text(c: Row) -> str:
    low, high = c["minimum"], c["maximum"]
    return f"{low:+d}" if low == high else f"{low:+d} to {high:+d}"


def partial_page(r: Row, fitted: Row, controls: Row, warning: str, names: str) -> str:
    terms = r["method"]["D15"]
    amount = r["replies"] + r["unavailable"]
    seen = r["counts"]["seen everyday"]["steer"]
    cases = ", ".join(dict.fromkeys(f"{x['case']} ({x['split']})" for x in r["details"]))
    on_seen = (f"Among the seen everyday versions, {seen['gains']} of {seen['paired']} finished pairs gained "
               "the label." if seen["paired"] else "No seen everyday version had two finished replies.")
    if fitted["paired"]:
        pairs = (f"On the 12 held-out everyday versions, {fitted['paired']} ended under both the fitted push "
                 f"and no change. Of these, {fitted['gains']} gained the label and {fitted['losses']} lost it.")
    else:
        pairs = "No held-out everyday version finished under both the fitted push and no change."
    if controls["paired"]:
        check = (f"On {controls['paired']} of 16 control wordings with two finished replies, "
                 f"{controls['gains']} gained the label{f' ({names})' if names else ''} and {controls['losses']} lost it. "
                 + warning)
    else:
        check = "No control wording had two finished replies. We cannot assess overuse."
    return f"""# Does the push reach the reply? · Exploratory test 1

**Incomplete.** The worker reached its time limit with {r['replies']} of {amount} replies saved. The earlier timing worker also ran out of time, after saving its four separate replies. We stopped after those two failures. The [plan](plan_1.md) bars a decision from an incomplete attempt.

We fitted a new direction on the instruction model Gemma-2-2B-it in bfloat16. We added 1.5 times that direction after layer 17 at each step. We kept one random direction under the [timing rule](HANDOFF.md#choices-i-made-before-scoring). We read only the first two sentences under the [fixed action rule](plan_1.md#what-counts-as-an-action).

{counts(r)}

We have {r['saved_prompts']} of {r['prompts']} questions, covering {cases}. Of the {r['replies']} saved replies, {r['missing']} reached 400 tokens without ending and have no label. Another {r['unavailable']} requested replies were unavailable.

{pairs} The rule requires four more matches than no change and more than each random direction on those 12 versions. {on_seen} Seen versions cannot count toward the held-out test.

{check}

The D15 check recovered half the gap on {terms['half']}/6 and beat a random change by a quarter on {terms['wins']}/6. All recorded zero changes matched exactly. These literal counts on invented, model-written prompts without clinician review cannot establish advice quality or test the earlier base-model vector.

[Plan](plan_1.md) · [All saved replies]({PATH}/transcript.txt) · [Labels and evidence]({PATH}/replies_result.json) · [Partial worker data]({PATH}/status/{r['run']}-partial.csv)
"""


def reply_page(r: Row) -> str:
    terms = r["method"]["D15"]
    fitted = r["counts"]["held-out everyday"]["steer"]
    controls = r["counts"]["controls"]["steer"]
    warning = "This is an overuse warning." if controls["gains"] else "No observed gain triggered the warning."
    names = ", ".join(" ".join(k) for k in r["control_gains"])
    if r["partial"]:
        return partial_page(r, fitted, controls, warning, names)
    text = {
        "passed": "The fitted push changed the opening action often enough.",
        "missed": "The fitted push missed the rule for changing the opening action.",
        "undecided": "Missing replies leave the change in opening actions undecided.",
    }[r["decision"]]
    contrasts = ", ".join(f"{range_text(c)} versus {condition(v).lower()}" for v, c in r["differences"].items())
    return f"""# Does the push reach the reply? · Exploratory test 1

**{text}** We fitted a fresh direction on the instruction model, Gemma-2-2B-it in bfloat16. At each step we added 1.5 times that direction after layer 17. We used only the first two sentences to look for a direct call or an immediate visit under the [fixed action list](plan_1.md#what-counts-as-an-action).

{counts(r)}

Across {r['prompts']} questions the worker generated {r['replies']} replies. The {r['missing']} replies cut short at 400 tokens have no label. Four earlier timing replies were kept apart. Of the 12 held-out everyday versions, {fitted['paired']} ended under both the fitted push and no change. Of those pairs, {fitted['gains']} gained the label and {fitted['losses']} lost it.

Counting every possible completion of the missing labels gives these differences in held-out everyday matches for the fitted push, {contrasts}. We required at least +4 against no change and at least +1 against each random push, even in the least favorable case.

On the 16 controls, {controls['paired']} pairs ended under both conditions. There were {controls['gains']} gains{f' ({names})' if names else ''} and {controls['losses']} losses. {warning} This check cannot change the decision.

The preliminary D15 check recovered half the gap on {terms['half']}/6 and beat a random change by a quarter on {terms['wins']}/6. All zero changes matched exactly. These are literal matches on invented, model-written prompts without clinician review. They cannot establish advice quality or test the earlier base-model vector.

[Plan](plan_1.md) · [All replies]({PATH}/transcript.txt) · [Every label and its evidence]({PATH}/replies_result.json) · [Worker data]({PATH}/replies.csv)
"""


def transcript(r: Row) -> str:
    lines = ["Exploratory · Every saved reply", "",
             "These are model outputs on invented prompts without clinician review. Do not rely on them for care.",
             "The CSV files preserve exact whitespace, questions, token identifiers and stopping points.",
             "This reading copy omits trailing spaces. Timing replies have no score.", ""]
    labels = {(row["case"], row["arm"], row["variant"]): row["action"] for row in r["details"]}
    for stage in ("timing", "replies"):
        for row in runtime.timing_rows() if stage == "timing" else observations(stage)[0]:
            c, a, v = row["case"], row["arm"], row["variant"]
            if v == "check":
                continue
            label = "unscored" if stage == "timing" else labels[c, a, v] or "missing"
            cut = " · truncated" if int(row["truncated"]) else ""
            lines.extend([f"===== {stage} · {c} {a} · {row['split']} · {condition(v)} · {label}{cut} =====",
                          row["question"], "", unescape(row["reply"]), ""])
    return "\n".join(line.rstrip() for line in "\n".join(lines).splitlines()).rstrip() + "\n"


def percent(value: float | None) -> str:
    return "missing" if value is None else f"{100 * value:.1f}%"


def curve(r: Row) -> str:
    rows = ["| Directions | Mean closed | Arbitrary labels | Best random mean | Half | Beat all 20 | Both | Exits | Losses |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for x in r["curve"]:
        best = max(x["random_means"]) if x["random_means"] else None
        c = x["controls"]
        rows.append(f"| {x['k']} | {percent(x['mean_closed'])} | {percent(x['mean_label'])} | {percent(best)} "
                    f"| {x['half']}/12 | {x['wins']}/12 | {x['joint']}/12 | {c['exits']}/16 | {c['losses']}/16 |")
    return "\n".join(rows)


def refit_table(r: Row) -> str:
    rows = ["| Seen situation left out | Mean closed | Both | Controls with warnings |", "|---|---:|---:|---:|"]
    for x in r["refits"]:
        omitted = x["fit"].removeprefix("omit-")
        rows.append(f"| {omitted} | {percent(x['mean_closed'])} | {x['joint']}/12 | {len(x['warnings'])}/16 |")
    return "\n".join(rows)


def rank_page(r: Row) -> str:
    conclusion = ("not low-rank at this site" if r["selected"] is None
                  else f"the smallest qualifying set used {r['selected']} directions")
    table = ["| Pair | 1 | 2 | 4 | 8 |", "|---|---:|---:|---:|---:|"]
    for observations in zip(*(x["pairs"] for x in r["curve"]), strict=True):
        first = observations[0]
        cells = [percent(x["closed"]) for x in observations]
        table.append(f"| {first['case']} {first['arm']} | " + " | ".join(cells) + " |")
    best = max(r["curve"], key=lambda x: x["mean_closed"] if x["mean_closed"] is not None else float("-inf"))
    half = max(x["half"] for x in r["curve"])
    threshold = (f"At most {half}/12 pairs closed half their gap at a single size." if half
                 else "No pair closed half its gap at any tested size.")
    blocked = ", ".join(str(k) for k in r["blocked"]) or "none"
    dropped = r["curve"][0]["omitted"]
    ratios = (f"We omitted {dropped}/12 ratios for initial gaps below 0.05." if dropped
              else "All 12 starting gaps reached 0.05, so all ratios count.")
    replays = len(r["discarded"])
    checked = f"The worker discarded and replayed {replays} batches." if replays else "No batch needed replay."
    return f"""# How many wording directions close the gap? · Exploratory test 2

**Decision — {conclusion}.** The largest mean reduction was {percent(best['mean_closed'])} with {best['k']} directions. {threshold} The rule required 9/12.

We measured the chance that the base Gemma-2-2B model in bfloat16 would start {pieces()} on its next token. The gap is the clinical probability minus the everyday probability. At the last position after layer 17 we set both wordings to the training midpoint along the selected directions. The fraction closed is the drop in the gap divided by its original size. The 12 pairs share four clinical references and are dependent.

![Pair and mean gap reductions compared with half the gap]({PATH}/figures/rank.svg)

{curve(r)}

“Both” counts pairs that closed half their gap and beat every random comparison by at least a quarter of the original gap. We compared all 20 on each pair. The best random mean and the mean for [arbitrary labels](plan_2.md#which-directions-will-change) are descriptive.

An exit means the leading token left the group. A loss means the group probability fell by at least five percentage points. Either on a control blocks that size, including in a refit. The sizes blocked here were {blocked}.

## How much closed on each held-out pair?

{chr(10).join(table)}

{ratios} We also repeated the four-direction test after leaving out each seen training situation.

{refit_table(r)}

D15 recovered half on {r['method']['D15']['half']}/6 and beat random by a quarter on {r['method']['D15']['wins']}/6. Every zero change matched exactly. {checked} These invented, model-written prompts had no clinician review. The decision covers only this edit, site and four sizes. It cannot establish advice quality.

[Plan](plan_2.md) · [All fits and per-pair results]({PATH}/rank_result.json) · [Worker data]({PATH}/rank.csv)
"""


def render(stage: str, check: bool) -> None:
    summary = summarize(stage)
    number = {"replies": 1, "rank": 2}[stage]
    if summary["decision"] == "not run":
        page = f"# Exploratory test {number}\n\nThe term check failed. This test did not run.\n"
    elif stage == "rank":
        page = rank_page(summary)
        sync(ROOT / "figures/rank.svg", drawing.plot(summary), check)
    else:
        page = reply_page(summary)
        sync(ROOT / "transcript.txt", transcript(summary), check)
    sync(ROOT / f"{stage}_result.json", json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", check)
    sync(PAGES / f"test_{number}.md", page, check)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["replies", "rank"])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    audit.check_index()
    render(args.stage, args.check)


if __name__ == "__main__":
    main()
