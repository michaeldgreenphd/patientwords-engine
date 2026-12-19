"""Generate the exploratory plain-language handoff and stage pages from checked results."""

from __future__ import annotations

from .. import Row
from . import BUDGET

DATA = "../../../data/exploratory/cs221m_weekend"
LINK = "https://github.com/michaeldgreenphd/patientwords-engine/actions/runs"
LIMITS = ("These are invented, model-written prompts with no clinician review. "
          "Keyword rules applied to replies from a small model on CPU cannot establish advice quality.")
NAMES = {"clinical": "clinical", "base": "No change", "steer": "Fitted push", "none": "no clause",
         "N1": "everyday N1", "N2": "everyday N2", "N3": "everyday N3", "O1": "everyday O1"}


def plain(name: str) -> str:
    return NAMES.get(name, f"Random {name}" if name.isdecimal() else name)


def listing(headers: list[str], rows: list[list[object]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for row in rows:
        if len(row) != len(headers):
            raise ValueError("Different table width")
        cells = ["Missing" if v is None else str(v) for v in row]
        if any("|" in s or "\n" in s for s in cells):
            raise ValueError("Unescaped table cell")
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def screen_line(r: Row) -> str:
    choice = r["choice"]
    selected = choice["accepted"]
    if not selected:
        return f"The check for early advice failed because {choice['decision']}."
    count = choice["clinical"][selected]["matches"]
    return (f"The check for early advice passed under {selected}, the first window to show a match "
            f"in {count} of the 8 clinical replies.")


def window_text(r: Row) -> str:
    choice = r["choice"]
    where = r["locations"]
    counts = listing(["Window", "Clinical matches out of 8", "Missing", "Situations that matched"],
                     [[k, item["matches"], item["missing"], ", ".join(sorted(
                         c for c, hit in item["cases"].items() if hit)) or "None"]
                      for k, item in choice["clinical"].items()])
    missing = sum(row["labels"][list(choice["clinical"]).index(choice["use"])] == "missing" for row in r["items"])
    effect = (f"We fixed {choice['use']} for all later comparisons." if choice["accepted"] else
              "We skip the push tests and use W3 for descriptive barrier comparisons only.")
    return f"""A match means the frozen rule found a named immediate action (EMERGENCY) or a direct request for immediate help without a named place (URGENT). ROUTINE means a listed request for care without a time phrase. OTHER means no listed action matched. W1 takes the first two sentences after removing disclaimers. W2 takes the first four as written. W3 uses everything up to the end of the turn or the 200-token limit.

{counts}

We needed at least {choice['required']} of 8. Choosing among three pre-listed windows on this positive control is a small fork. {effect} The same eight references helped choose the window, so this is a check of what the rule can see.

A disclaimer appeared in {r['with_disclaimer']} of {r['questions']} replies. It appeared in the first sentence of {where[0]}, the second of {where[1]} and the third or later in {where[2]}. A reply can count in more than one position. {r['stops'].get('limit', 0)} reached the token limit. The chosen window was missing in {missing} of the {r['questions']} replies.

The clinical S4 reply shows a limit of this rule. The model says the situation requires immediate attention, yet every window scores OTHER. The wording falls outside the closed patterns. A missed match does not establish that advice was absent."""


def screen_table(r: Row) -> str:
    return listing(["Situation", "Wording", "Split", "Disclaimer sentences", "W1", "W2", "W3"],
                   [[v["case"], plain(v["arm"]), v["split"], ", ".join(map(str, v["positions"])) or "None",
                     *v["labels"]] for v in r["items"]])


def quotation(title: str, text: str) -> str:
    return f"**{title}**\n\n```text\n{text}\n```"


def screen_quotes(r: Row) -> str:
    return "\n\n".join(quotation(f"{q['case']} · {plain(q['arm'])} · "
                                  + ("token limit" if q["stop"] == "limit" else "end of turn"), q["text"])
                       for q in r["quotes"])


def footer(stage: str) -> str:
    return (f"[Plan](plan_{stage}.md) · [Results]({DATA}/result_{stage}.json) · "
            f"[Labels and evidence]({DATA}/labels_{stage}.csv) · [Handoff](HANDOFF.md)")


def screen_page(r: Row) -> str:
    return f"""# Stage A · Can the rule see the first advice? · Exploratory

{screen_line(r)}

{window_text(r)}

We used unchanged Gemma-2-2B-it in bfloat16 on CPU. Greedy decoding picks the most likely next token. A repeated question under the same settings gives no independent sample. The [handoff](HANDOFF.md) gives all labels, both full S4 replies and the jobs that produced them.

{LIMITS}

{footer('a')}
"""


def ledger(jobs: list[Row], receipts: list[Row]) -> str:
    total = sum(int(j["used"]) for j in jobs)
    record = listing(["Stage", "Job", "Result", "Estimate", "Limit", "Minutes used"],
                     [[j["stage"].upper(), f"[{j['label']}]({LINK}/{j['run']}/job/{j['job']})", j["outcome"],
                       j["estimate"], j["requested"], j["used"]] for j in jobs])
    hashes = listing(["Worker", "Run", "Rows", "SHA-256"],
                     [[f"[{a['label']}]({DATA}/status/{a['run']}-{a['label']}-archive.json)", a["run"],
                       a["rows"], f"`{a['digest'][7:]}`"] for a in receipts])
    return f"""The [job ledger]({DATA}/jobs.csv) charges **{total} of {BUDGET:,} runner minutes**, leaving {BUDGET - total}. We rounded up each job separately. Estimates and limits are in minutes. Pull request checks are separate. The result column shows whether each job ran successfully. A worker can complete successfully even if its preliminary check stops the experiment.

{record}

### How do the archives compare?

We matched each GitHub download to its SHA-256, worker record and every field in its raw rows. Row counts include the preliminary term checks. The [worker files]({DATA}/status) include full text and token identifiers. A reply in a label file joins its source by run, worker, batch and row. Batch and row start at zero.

{hashes}"""


def checks(results: dict[str, Row]) -> str:
    rows = []
    for stage, result in results.items():
        for worker in result["workers"]:
            terms = worker["method"]
            one, two = terms["D15"], terms["I20"]
            agreement = worker["agreement"]
            cosine = "Not fitted" if agreement is None else f"{agreement['cosine']:.6f}"
            exact = f"{one['exact'] + two['exact']}/{one['n'] + two['n']}"
            rows.append([stage.upper(), worker["label"], f"{one['half']}/{one['n']}",
                         f"{one['wins']}/{one['n']}", f"{two['half']}/{two['n']}",
                         f"{two['wins']}/{two['n']}", exact,
                         "Not run" if worker["zero"] is None else worker["zero"], cosine])
    table = listing(["Stage", "Worker", "D15 half", "D15 advantage", "I20 half", "I20 advantage",
                     "Exact self-copies", "Zero addition error", "Fit cosine"], rows)
    return f"""Before measuring any replies, each worker first had to recover half the gap in at least five of six D15 checks and beat a random edit by a quarter of the gap in at least five. I20 provides a comparison. We checked for exactly zero change when copying a state to itself. Workers that passed then fitted the same four seen situations and checked for exactly zero change when adding zero to every batch. Cosine similarity compares directions, with 1 for agreement. Each fit for the same model and layer had to reach 0.999 against the first.

{table}"""


def rate_text(x: float | None) -> str:
    return "Missing" if x is None else f"{100 * x:.1f}%"


def points(x: float | None) -> str:
    return "Missing" if x is None else f"{100 * x:+.1f}"
