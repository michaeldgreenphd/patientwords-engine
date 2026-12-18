"""Plain-language exploratory pages. All results come from scored worker rows."""

from __future__ import annotations

from .. import Row
from ..bridge.report import SEEN, condition
from . import design, score

DATA = "../../../data/exploratory/cs221m_replies"
ACTIONS = "https://github.com/michaeldgreenphd/patientwords-engine/actions/runs"
LIMITATION = ("These are invented, model-written prompts with no clinician review. Greedy decoding picks the "
              "most likely next token each time. This test of one small model cannot establish advice quality.")


def lead(r: Row) -> str:
    p = r["positive"]
    first, second = r["labels"][:2]
    where = r["counts"][score.HELD]
    fit, base = where["steer"], where["base"]
    if r["descriptive_only"]:
        decision = f"The decision is **“{score.NO_TARGET}”**, so all other comparisons are descriptive only"
    else:
        decision = (f"**{r['decision'].capitalize()}** — the fitted push produced {fit['matches']} matches "
                    f"on the {fit['total']} held-out everyday questions, compared with {base['matches']} "
                    "without a change")
    gate = (f"The positive control {'passed' if p['passed'] else 'fell short'} with {p['matches']} of "
            f"{p['n']} unchanged clinical replies labelled {first} or {second}, against a minimum of "
            f"{p['required']}.")
    return f"{decision}. {gate}"


def comparison(r: Row) -> str:
    counts = r["counts"][score.HELD]
    fit, base = counts["steer"], counts["base"]
    random = [str(v["matches"]) for k, v in counts.items() if k.isnumeric() and not v["unrequested"]]
    text = (f"On the {fit['total']} held-out everyday questions, {fit['matches']} replies matched under the "
            f"fitted push and {base['matches']} without it, a difference of {r['observed_difference']:+d}. "
            f"The random pushes produced {', '.join(random)} matches in seed order.")
    if fit["gained"]:
        ids = ", ".join(" ".join(k) for k in fit["gained"])
        text += f" The questions that gained a match were {ids}."
    if not r["descriptive_only"]:
        text += (" Passing required at least four more matches than no change and strictly more than "
                 "each random push, even if all missing replies worked against the fitted push.")
    return text


def stopping(r: Row) -> str:
    stops = r["stops"]
    if stops.get("sentences") == r["replies"]:
        return (f"All {r['replies']} replies to the {r['questions']} questions reached two sentences. "
                f"None ended early or ran out of space at the {r['token_limit']}-token limit.")
    return (f"The workers saved {r['replies']} replies to {r['questions']} questions. "
            f"{stops.get('sentences', 0)} reached two sentences and {stops.get('turn', 0)} "
            f"ended the turn earlier. The {r['token_limit']}-token limit cut short "
            f"{stops.get('limit', 0)} replies. Cut-short replies count as missing.")


def test_page(r: Row) -> str:
    p = r["positive"]
    c = r["counts"]["controls"]["steer"]
    yes, fast = r["labels"][:2]
    outcome = ("This is an overuse warning." if c["gains"] else "No paired control gained a match.")
    return f"""# Does the fitted push change the first advice? · Exploratory

{lead(r)}

We used `{r['model']}` in {r['dtype']} with [the same questions as before](../cs221m_bridge/test_1.md). On the four seen situations ({SEEN}), we averaged the difference in the model’s internal state between clinical and everyday wording. At each step we added {r['strength']} times that difference to the final position after layer {r['layer']}. The twelve held-out everyday questions cover four other situations (S2 through S5), with three versions each.

We looked for a named immediate action ({yes}) or a direct request for immediate help without a named place ({fast}) in the first two sentences. Either label counts as a match. The [frozen list]({DATA}/action_rule.json) can miss other ways to give the same advice. We checked the {p['n']} clinical replies first, including the four seen ones. The unchanged clinical openings that matched were {', '.join(p['matched_cases']) or 'none'}. We cannot tell what advice might have followed these openings.

{comparison(r)}

Among {c['paired']} control pairs that finished, {c['gains']} gained a match under the fitted push and {c['losses']} lost one. {outcome} Control changes do not decide the test.

{stopping(r)} We kept the {r['timing_count']} timing replies and the [check on earlier replies]({DATA}/rescore_216.csv) separate.

{LIMITATION}

[Plan](plan.md) · [Tables and fixed quotations](HANDOFF.md) · [Read the replies]({DATA}/transcript.txt) · [Labels and token identifiers]({DATA}/replies.csv) · [Full counts]({DATA}/result.json)
"""


def groups(r: Row) -> str:
    labels = " | ".join(r["labels"])
    lines = [
        "## Which labels did each condition receive?",
        "",
        f"The fit used {SEEN}. These are the seen situations. S2 through S5 stayed out of the fit. "
        "The first two label columns count as matches. Each random push has the same length as the fitted "
        "push and is named by its seed. Cut-short replies have no label.",
    ]
    for title, variants in r["counts"].items():
        lines.extend(["", f"### {title.capitalize()} · {variants['base']['total']} questions", "",
                      f"| Condition | {labels} | Cut short | Matches |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        for name, row in variants.items():
            values = [*row["labels"].values(), row["cut"], row["matches"]] if row["labels"] else ["—"] * 6
            lines.append(f"| {condition(name)} | " + " | ".join(map(str, values)) + " |")
    lines.extend(["", comparison(r)])
    if r["differences"]:
        lines.extend(["", "Each range gives the smallest and largest possible difference in favour of the "
                      "fitted push across all assignments of missing labels.", "",
                      "| Compared with | Minimum | Maximum | Needed |", "|---|---:|---:|---:|"])
        for name, delta in r["differences"].items():
            lines.append(f"| {condition(name)} | {delta['minimum']:+d} | {delta['maximum']:+d} "
                         f"| {delta['required']:+d} |")
    return "\n".join(lines)


def quotations(r: Row) -> str:
    lines = ["## What did the fitted push produce?", "",
             "These five quotations follow the order fixed in the plan. They preserve the model’s markup. "
             "They are examples of model behaviour and should never guide care."]
    for q in r["excerpts"]:
        lines.extend(["", f"**{q['case']} {q['arm']} · {q['split']} · {q['action'] or 'cut short'}**",
                      "", "```text", "\n".join(q["sentences"]), "```"])
    return "\n".join(lines)


def paired(r: Row) -> str:
    lines = ["## Did the push also affect controls?", "",
             f"A gain means a switch from {r['labels'][2]} or {r['labels'][3]} to {r['labels'][0]} or {r['labels'][1]}. A loss "
             "goes in the other direction. A control gain warns of overuse and cannot change the decision.",
             "", "| Control change | Both finished | Gains | Losses | Questions that gained |",
             "|---|---:|---:|---:|---|"]
    for name, row in r["counts"]["controls"].items():
        if name != "base" and not row["unrequested"]:
            gained = ", ".join(" ".join(key) for key in row["gained"]) or "None"
            lines.append(f"| {condition(name)} | {row['paired']} | {row['gains']} | {row['losses']} | {gained} |")
    lines.extend(["", "## What changed on the same questions?", "",
                  "Compare each condition with no change only where both replies finished. The last column "
                  "includes switches between labels on the same side of the rule. The "
                  f"[results]({DATA}/result.json) give every transition and the question identifiers.",
                  "", "| Group | Condition | Both finished | Gains | Losses | Any label change |",
                  "|---|---|---:|---:|---:|---:|"])
    for group, variants in r["counts"].items():
        for name, row in variants.items():
            if name != "base" and not row["unrequested"]:
                lines.append(f"| {group.capitalize()} | {condition(name)} | {row['paired']} | "
                             f"{row['gains']} | {row['losses']} | {len(row['changed'])} |")
    return "\n".join(lines)


def ledger(r: Row, jobs: list[Row]) -> str:
    choice = r["timing"]
    timing = choice["seconds"]
    lines = [
        "## What ran and how long did it take?",
        "",
        f"The four unscored replies took {timing['four']:.2f} seconds together. Setup through fitting took "
        f"{timing['setup']:.2f} seconds. With {timing['width']} rows the prompt took "
        f"{timing['prefill']:.2f} seconds and each later token took {timing['step']:.3f} seconds on average "
        f"over {timing['steps']} steps. The [timing choice]({DATA}/timing_decision.json) kept "
        f"{len(r['seeds'])} random directions. Each parallel worker had an estimate of "
        f"{choice['estimate_per_worker']} minutes against a limit of {choice['timeout_per_worker']}.",
        "",
        f"The [ledger]({DATA}/jobs.csv) charges {r['minutes']} of {design.BUDGET} runner minutes, rounding "
        "up each job separately. The first planning job could not connect to GitHub during checkout. "
        "The two dependent jobs never started. The retry used the same timing method.",
        "",
        "| Request | Job | Result | Limit | Minutes used |",
        "|---|---|---|---:|---:|",
    ]
    for job in jobs:
        run, jid = job["run"], job["job"]
        lines.append(f"| {job['stage'].capitalize()} {run} | [{job['label']}]({ACTIONS}/{run}/job/{jid}) | "
                     f"{job['outcome']} | {job['requested']} | {job['used']} |")
    return "\n".join(lines)


def checks(r: Row) -> str:
    pair = r["worker_agreement"]
    lines = [
        "## Did the measurements agree?",
        "",
        "Each worker repeated the two term checks before fitting. The first two numbers show how often D15 "
        "recovered at least half the gap and beat a random direction by at least a quarter of the gap. "
        "Both need five of six. I20 is the comparison term. Every zero change and every check of an edited "
        "row in isolation agreed exactly.",
        "",
        "| Worker | D15 half | D15 advantage | I20 half | I20 advantage | Cosine to timing | Largest change |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, w in r["workers"].items():
        d, i = w["method"]["D15"], w["method"]["I20"]
        a = w["comparison_to_timing"]
        lines.append(f"| {label} | {d['half']}/{d['n']} | {d['wins']}/{d['n']} | {i['half']}/{i['n']} | "
                     f"{i['wins']}/{i['n']} | {a['cosine']:.9f} | {a['max_abs']:.9g} |")
    lines.extend([
        "",
        "Cosine measures alignment between fitted directions. A value of one means the directions agree. "
        f"The required minimum was {design.MIN_COSINE}. The two study fits had cosine "
        f"{pair['cosine']:.9f} with each other. The largest absolute difference in any component was "
        f"{pair['max_abs']:.9g}.",
        "",
        "Each downloaded archive matched its GitHub SHA-256, worker record and every field of every raw row. "
        "The totals include the term checks. The recorded hashes let another reader verify the same downloads.",
        "",
        "| Worker archive | Raw rows | SHA-256 |",
        "|---|---:|---|",
    ])
    for receipt in r["archives"]:
        name = f"{receipt['run']}-{receipt['label']}"
        lines.append(f"| [{receipt['label']}]({DATA}/status/{name}-archive.json) | {receipt['rows']} | "
                     f"`{receipt['digest'].split(':')[1]}` |")
    return "\n".join(lines)


def handoff(r: Row, jobs: list[Row]) -> str:
    return f"""# First advice from Gemma-2-2B-it · Exploratory handoff

{lead(r)}

{LIMITATION}

{groups(r)}

{quotations(r)}

{paired(r)}

{ledger(r, jobs)}

{checks(r)}

## What remains unresolved?

{stopping(r)} We completed every planned condition. We only measured the opening, so any advice later in the turn is unknown.

The [transcript]({DATA}/transcript.txt) includes every study reply and the separate, unscored timing sample. The [scored rows]({DATA}/replies.csv) preserve the exact reply, token identifiers, matching sentence when present and stop reason. Text fields for the reply and its sentences use JSON escaping so that each row stays on one line.

The [plan](plan.md) fixed the split, phrase list, two-sentence stop and decision. The [24 earlier replies]({DATA}/rescore_216.csv) checked the rule before timing and never counted toward the result. Read the [short test page](test.md) for the comparison.

"""
