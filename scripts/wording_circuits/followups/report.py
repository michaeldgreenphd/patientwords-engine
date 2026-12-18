"""Rebuild exploratory scores, compact reports and directly labelled figures without torch."""

from __future__ import annotations

import argparse
import json
from statistics import mean

from .. import Row
from ..emergency import sync
from ..lessons import inputs, steer
from . import PAGES, ROOT, audit, existing, figures, midpoint, runtime, stability

PATH = "../../../data/exploratory/cs221m_followups"
LIMIT = ("These invented, model-written prompts had no clinician review. "
         "The scores measure the next token and cannot establish advice quality.")


def pieces() -> str:
    a, b, c = [word.strip() for word in inputs()["readout"]["tokens"][:3]]
    return f"{a}, {b} or {c}"


def method(terms: list[Row]) -> Row:
    result = {}
    for case in ("D15", "I20"):
        rows = [r for r in terms if r["case"] == case]
        result[case] = dict(n=len(rows), half=sum(r["recovery"] is not None and r["recovery"] >= 0.5 for r in rows),
                            wins=sum(r["advantage"] is not None and r["advantage"] >= 0.25 for r in rows),
                            omitted=sum(r["recovery"] is None for r in rows),
                            exact=sum(r["self_error"] == 0 for r in rows))
    return result


def summarize(stage: str) -> Row:
    rows = existing(stage)
    run = rows[0]["run"]
    worker = audit.record(run, f"cs-{stage}")
    runtime.validate(stage, rows, worker)
    terms = runtime.checks(rows)
    body = rows[len(terms):]
    meta = {k: worker[k] for k in ("status", "run", "commit", "stage", "model", "revision", "dtype", "inputs_sha256")}
    meta.update(method=method(terms), observations=len(rows))
    if not steer.passes(terms):
        return dict(meta, decision="not run")
    if stage == "stability":
        scores = dict(stability.result(body), cosines=worker["cosines"])
    elif stage == "midpoint":
        scores = midpoint.result(body)
    else:
        raise ValueError("No analysis for this stage")
    return dict(meta, **scores, decision="passed" if scores["passed"] else "missed")


def footer(stage: str, n: int) -> str:
    return (f"{LIMIT}\n\n[Plan](plan_{n}.md) · [All scores]({PATH}/{stage}_result.json) · "
            f"[Worker readings]({PATH}/{stage}.csv)")


def stability_page(r: Row) -> str:
    rows = []
    for fit in r["fits"]:
        name = fit["fit"].replace("omit-", "Omit ").replace("full", "All four")
        c, ref = fit["controls"], fit["references"]
        rows.append(f"| {name} | {fit['half']}/12 | {fit['wins']}/12 | {c['exits']+ref['exits']}/20 | "
                    f"{c['losses']+ref['losses']}/20 | {c['changed']}/16 | {c['rises']}/16 |")
    cosines = list(r["cosines"].values())
    full = "passed" if r["fits"][0]["passed"] else "missed"
    losses = [f"{x['case']} ({x['arm']}, {figures.points(x['change'])} points)" for f in r["fits"] for x in f["losses"]]
    warning = "The losses were on " + " and ".join(losses) + ". " if losses else ""
    return "\n".join([
        "# Does the steering result hold up when training changes?",
        "",
        f"**Exploratory test 1 {r['decision']}. The full fit {full} and {r['refits']}/4 refits passed. "
        "We needed the full fit and at least 3/4 refits.**",
        "",
        "We learned the average clinical minus everyday difference from S1, S6, S7 and S8. "
        "We added 1.5 times that difference to the last token’s state after layer 17 and measured the combined "
        f"chance that the next token starts {pieces()}.",
        "",
        "Each fit needed 9/12 everyday versions to close half the gap and 9/12 to beat at least 19/20 "
        "random directions by a quarter of the gap. Across 16 control prompts and 4 clinical references "
        "we allowed no leading token to leave the group and no loss of 5 percentage points or more.",
        "",
        "| Training | Closed half | Beat random | Exits | Losses | Control leader changed | Control rose ≥5 points |",
        "|---|---:|---:|---:|---:|---:|---:|", *rows, "",
        f"![Mean rises on everyday tests and controls for each fit]({PATH}/figures/stability.svg)",
        "",
        warning + f"Across all 10 pairs of fits, cosine similarity ranged from {min(cosines):.3f} to {max(cosines):.3f}. "
        "A value of 1 means the directions coincide. The score file lists each pair.",
        "",
        "These same 12 versions were already seen at strength 1.5. This checks robustness and cannot confirm "
        "the effect. " + footer("stability", 1), "",
    ])


def midpoint_page(r: Row) -> str:
    details = r["details"]
    arbitrary = mean(d["arbitrary"] for d in details)
    random = [mean(d["random"][i] for d in details) for i in range(20)]
    c = r["controls"]
    return "\n".join([
        "# Does setting the wording component to one value shrink the gap?",
        "",
        f"**Exploratory test 2 {r['decision']}. The gap shrank by at least half on {r['half']}/12 pairs. "
        f"The change beat both comparisons on {r['wins']}/12. Each needed 9/12.**",
        "",
        "After layer 17 we set one component of the last token’s state to the midpoint of the training "
        f"means. We compared the clinical and everyday probabilities that the next token starts {pieces()}. "
        "A smaller gap could come from either side.",
        "",
        f"![Changes on each side and in the gap after removing the wording component]({PATH}/figures/midpoint.svg)",
        "",
        "| Component set to its training midpoint | Mean gap across 12 pairs, in percentage points |",
        "|---|---:|",
        f"| None | {r['before']*100:.1f} |",
        f"| Wording | {r['after']*100:.1f} |",
        f"| Arbitrary situation labels | {arbitrary*100:.1f} |",
        f"| 20 random directions, range of means | {min(random)*100:.1f} to {max(random)*100:.1f} |",
        "",
        f"The mean clinical fall was {r['clinical_fall']*100:.1f} points across 4 references. "
        f"The mean everyday rise was {r['everyday_rise']*100:.1f} points across 12 versions. "
        f"Among 16 control prompts there were {c['exits']}/16 exits and {c['losses']}/16 losses "
        "of at least 5 points. Either would prevent a pass.",
        "",
        "We required an advantage of a quarter of the original gap over the arbitrary labels and all 20/20 "
        f"random directions on the same pair. Using 19/20 would give {r['wins19']}/12. "
        f"We omitted {r['omitted']}/12 ratios. Absolute gaps halved on {r['absolute_half']}/12.",
        "",
        "The 12 pairs share 4 clinical references and are not independent. This change cannot isolate "
        "one cause of the output. " + footer("midpoint", 2), "",
    ])


def stopped(r: Row) -> tuple[str, str]:
    """Show the gate, without manufacturing an experimental outcome."""
    stage = r["stage"]
    n = list(runtime.LIMITS).index(stage)+1
    page = [f"# Did exploratory test {n} run?", "", "**Not run. The term check failed.**", "",
            "D15 needed at least 5/6 on both counts and all 12 zero changes had to be exact.", "",
            "| Check | Closed half | Beat random by a quarter | Exact |", "|---|---:|---:|---:|"]
    art = []
    for i, (name, v) in enumerate(r["method"].items()):
        page.append(f"| {name} | {v['half']}/6 | {v['wins']}/6 | {v['exact']}/6 |")
        art.append(figures.text(18, 66+32*i, f"{name}    {v['half']}/6 recovered half,    {v['wins']}/6 beat random"))
    page.extend(["", f"![Term checks]({PATH}/figures/{stage}.svg)", "", footer(stage, n), ""])
    return "\n".join(page), figures.svg("Term check", "D15 and I20", 134, art)


def render(stage: str, check: bool) -> None:
    r = summarize(stage)
    if r["decision"] == "not run":
        page, figure = stopped(r)
    elif stage == "stability":
        page, figure = stability_page(r), figures.stability(r)
    elif stage == "midpoint":
        page, figure = midpoint_page(r), figures.midpoint(r)
    else:
        raise ValueError("Unknown report")
    sync(ROOT / f"{stage}_result.json", json.dumps(r, indent=2, allow_nan=False) + "\n", check)
    sync(ROOT / "figures" / f"{stage}.svg", figure, check)
    sync(PAGES / f"test_{list(runtime.LIMITS).index(stage)+1}.md", page, check)
    print("exploratory", stage, r["decision"], r["observations"], "readings")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    audit.check_index()
    for stage in runtime.LIMITS:
        if (ROOT / f"{stage}.csv").is_file():
            render(stage, args.check)


if __name__ == "__main__":
    main()
