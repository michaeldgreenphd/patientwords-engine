"""Write or check the exploratory report and figure from the recorded CSVs."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from math import ceil

from .. import DOCS, Row
from . import CASES, CONTROLS, ROOT, digest, inputs, load, sync
from . import added, attribution, clause_summary, internal_summary, intervene, lens, reply_summary, runtime, sources
from .figure import plot
from .screen import baseline, reproduction, within
from .summary import comparisons, details, num, reproduction_table, sentence_table, units, unseen_mass

REPORT = DOCS / "emergency_wording_20261216.md"
FIGURE = ROOT / "emergency_wording.svg"
REL = "../../data/exploratory/emergency_wording"
PLAN = "emergency_wording_plan_20261216.md"


def verify_job_history() -> None:
    jobs = load("jobs")
    minutes = runtime.spent()
    if minutes > runtime.BUDGET or not jobs:
        raise ValueError("Missing or over-budget job record")
    for row in jobs:
        duration = datetime.fromisoformat(row["finished"].replace("Z", "+00:00")) - datetime.fromisoformat(
            row["started"].replace("Z", "+00:00"))
        if (row["status"] != "exploratory" or not row["job"].isdigit() or not row["run"].isdigit()
                or int(row["requested"]) <= 0 or int(row["used"]) != ceil(duration.total_seconds() / 60)):
            raise ValueError("Incorrect runner charge")
    for path in sorted((ROOT / "status").glob("*-request.json")):
        request = json.loads(path.read_bytes())
        run = request["run"]
        group = [j for j in jobs if j["run"] == run]
        first = next(i for i, j in enumerate(jobs) if j["run"] == run)
        before = sum(int(j["used"]) for j in jobs[:first])
        if (request["minutes_before"] != before or request["status"] != "exploratory"
                or path.name != f"{run}-request.json" or request["study"] != ROOT.name
                or [j["role"] for j in group] != ["plan", "worker", "collect"]
                or [int(j["requested"]) for j in group] != [5, request["timeout"], 15]
                or before + 20 + request["timeout"] > runtime.BUDGET):
            raise ValueError("Request and job history disagree")


def verify_receipts(stage: str, rows: list[Row]) -> None:
    """Bind each measured row to a known worker, run, revision and commit."""
    jobs = {r["run"] for r in load("jobs") if r["role"] == "worker"}
    requests = [json.loads(p.read_bytes()) for p in (ROOT / "status").glob("*-request.json")]
    receipts = [r for r in requests if r["stage"] == stage]
    runs = {r["run"] for r in rows}
    if {r["run"] for r in receipts if r["rows"]} != runs:
        raise ValueError("A nonempty worker is missing from the table or lacks a receipt")
    for run in runs:
        if run not in jobs or not run.isdigit():
            raise ValueError("Unknown measurement run")
        request = json.loads((ROOT / "status" / f"{run}-request.json").read_bytes())
        workers = [json.loads(p.read_bytes()) for p in (ROOT / "status").glob(f"{run}-ew-*.json")]
        group = [r for r in rows if r["run"] == run]
        if (request["stage"] != stage or len(group) != request["rows"] or len(workers) != 1
                or workers[0]["stage"] != stage or workers[0]["pinned"] != workers[0]["revision"]
                or workers[0]["rows"] != len(group) or workers[0]["status"] != "exploratory"
                or any(r["commit"] != request["commit"] for r in group)
                or any(any(r[k] != workers[0][k] for k in ("run", "commit", "model", "revision", "dtype"))
                       for r in group)):
            raise ValueError("Inconsistent run provenance")
        layout = workers[0].get("layout")
        if layout is not None:
            key = [group[0]["case"], "clinical" if stage == "clauses" else group[0]["arm"]]
            if (layout["identical_logits"] is not True or layout["prompt"] != key
                    or layout["bytes"] < 0 or layout["seconds"] < 0):
                raise ValueError("Missing or failed weight layout verification")
        spec = inputs()["readout"]["tokens"]
        if stage in ("screen", "replication", "clauses"):
            ids = [workers[0]["tokens"][word] for word in spec]
            if any(ids != json.loads(row["token_ids"]) for row in group):
                raise ValueError("Recorded identifiers do not match the worker")
        if stage == "screen" and "matches" in workers[0]:
            expected = reproduction(rows, baseline())
            if expected != tuple(workers[0][k] for k in ("matches", "n", "reproduction")):
                raise ValueError("Worker and report disagree on reproduction")


def provenance() -> list[str]:
    lines = ["## Appendix · Files and checksums", "",
             f"The control draw used seed {inputs()['seed']}. The planned placebo seed "
             f"{inputs()['placebo_seed']} was unused after calibration failed. "
             f"The [inputs]({REL}/cases.json) preserve exact text and source IDs. "
             "The first three probability fields follow the order of the emergency tokens in that file. "
             "The fourth tracks the comparison word. Probabilities in the tables are rounded only for display. "
             "The CSVs retain the measured precision and all signs.", "",
             "Run `python -m scripts.wording_circuits.emergency.report --check` from the engine root.", "",
             "| File | SHA-256 |", "|---|---|"]
    for p in [*sorted(ROOT.glob("*.json")), *sorted(ROOT.glob("*.csv"))]:
        lines.append(f"| [{p.name}]({REL}/{p.name}) | `{digest(p)}` |")
    lines.append(f"| [Frozen plan]({PLAN}) | `{digest(DOCS / PLAN)}` |")
    return lines + [""]


def discordance(rows: list[Row]) -> str:
    tested = [r for r in rows if r["case"] in CASES and r["hosted"] != ""]
    missed = [r for r in tested if not int(r["within"])]
    narrow = sum(within(r["visible5"], r["hosted"]) for r in tested)
    targets = baseline()
    partial = {(r["case"], r["arm"]) for r in tested
               if int(targets[r["case"], r["arm"]]["recorded_count"]) < 3}
    affected = sum((r["case"], r["arm"]) in partial for r in missed)
    outside = sum(unseen_mass(r, targets[r["case"], r["arm"]]) > .03 for r in tested)
    return (f"The hosted lists omitted at least one target on {len(partial)} of {len(tested)} prompts, "
            f"including {affected} of the {len(missed)} misses. On {outside} prompts the missing tokens "
            f"accounted for more than 0.03 of the CPU sum. Comparing only each system’s top five would match "
            f"{narrow} of {len(tested)}. This diagnostic cannot change the decision.")


def word_summary(result: Row) -> str:
    fourth = inputs()["readout"]["tokens"][3]
    return (f"The median sentence drop was **{num(result['fresh'], signed=True)}** on new versions, "
            f"{num(result['old'], signed=True)} on old versions selected on outcome and "
            f"{num(result['control'], signed=True)} on controls. The drop reached at least 0.15 in "
            f"{result['support']} of 8 cases and {result['control_support']} of 8 controls. "
            f"The leading token left the group on a majority of the old versions in {result['old_repeated']} cases. "
            f"It switched to `{fourth}` on at least two new versions in {result['to_alt']} of 8 cases. "
            f"It left the group in {result['control_flips']} controls.")


def example(rows: list[Row]) -> str:
    """Give one paired example of how a component probability can move against the sum."""
    pair = {r["arm"]: r for r in rows if r["case"] == "S1"}
    if not {"clinical", "O1"} <= set(pair):
        return ""
    a, b = pair["clinical"], pair["O1"]
    token = inputs()["readout"]["tokens"][2]
    return (f"On S1 O1 the leading token went from `{a['leader']}` to `{b['leader']}`. "
            f"Total emergency mass went from {num(float(a['mass']))} to {num(float(b['mass']))}, "
            f"while `{token}` went from {num(float(a['p3']))} to {num(float(b['p3']))}. "
            "This selected example illustrates why the table reports both measures.")


def leading_agreement(rows: list[Row]) -> list[str]:
    """Show rank disagreement separately. A tie-broken leader never rescues the mass comparison."""
    targets = baseline()
    lines = ["### Did the same token lead?", "",
             "A sentence agrees only if the leader matched on every reference version. "
             "The match test above uses mass alone. A tied first place still has a recorded leader.", ""]
    for group, label in ((CASES, "cases"), (CONTROLS, "controls")):
        known = {key: row for key, row in targets.items() if key[0] in group}
        measured = {(r["case"], r["arm"]): r for r in rows if (r["case"], r["arm"]) in known}
        disagree = []
        for key, row in measured.items():
            hosted = json.loads(known[key]["top5"])[0][0]
            if hosted != f'Output "{row["leader"]}"':
                disagree.append(key)
        complete = {cid for cid in group if all(key in measured for key in known if key[0] == cid)}
        agree = complete.difference(cid for cid, _ in disagree)
        tied = sum(int(row["top_tie"]) for row in measured.values())
        text = (f"For {len(agree)} of {len(complete)} {label}, the CPU and hosted leaders agreed on every "
                f"compared version. They agreed on {len(measured)-len(disagree)} of {len(measured)} prompts. "
                f"The CPU had {tied} {'tie' if tied == 1 else 'ties'} for first place.")
        if disagree:
            labels = []
            for key in disagree:
                first = json.loads(known[key]["top5"])[0][0].removeprefix("Output ")
                labels.append(f"{' '.join(key)} ({first} to `{measured[key]['leader']}`)")
            text += " The changes were " + ", ".join(labels) + "."
        lines += [text, ""]
    return lines


def case_appendix(rows: list[Row], replica: list[Row]) -> list[str]:
    lines = ["## Appendix · Per sentence and prompt", "",
             "Each sentence has one vote. C1 through C8 are controls. O labels mark versions selected on outcome. "
             "N labels mark the frozen new versions. Controls were selected for stability of one target and "
             "a shared top word. Other probabilities may still change. A dash means unavailable or inapplicable. "
             "Median drops use clinical minus everyday probability within each sentence. "
             "The denominators in the flip columns count versions of that sentence.", ""]
    lines.extend(sentence_table(rows))
    lines += [word_summary(comparisons(rows)), "", example(rows), "", discordance(rows), ""]
    lines.extend(reproduction_table(rows))
    lines.extend(leading_agreement(rows))
    lines += ["### Exact next words on Gemma-2-2B", "",
              "The last column shows the five leading tokens, in order. The CSV keeps their spaces, "
              "identifiers and probabilities. Ties use the lower token identifier.", ""] + details(rows)
    if replica:
        q = comparisons(replica)
        lines += ["### Qwen3-4B", "", "This replication used the same bare prompts and a model from a "
                  "different family with its own vocabulary. It did not determine eligibility for internal tests.",
                  "", word_summary(q), "", stability(q), ""] + sentence_table(replica) + details(replica)
    return lines


def stability(result: Row) -> str:
    return (f"New sentence drops were positive on {result['positive']} cases and negative on {result['negative']}. "
            f"Leaving out one sentence at a time gave medians from {num(result['smallest'], signed=True)} "
            f"to {num(result['largest'], signed=True)}.")


def rank_cautions(rows: list[Row]) -> str:
    """Identify all competing place words or ties among the new prompts without dropping them."""
    observations = []
    for r in rows:
        if not r["arm"].startswith("N"):
            continue
        key = f"{r['case']} {r['arm']}"
        if int(r["flagged"]):
            observations.append(f"{key} led with `{r['leader']}`")
        if int(r["top_tie"]):
            top = json.loads(r["top5"])
            tied = " and ".join(f"`{w}`" for _, w, p in top if p == top[0][2])
            observations.append(f"{key} tied {tied} and counted as `{r['leader']}`")
    no_flips = [f"{cid} had a median drop of {num(v['fresh_drop'])} with no new flip"
                for cid, v in units(rows).items() if cid in CASES and not v["flips"]]
    return ". ".join(observations + no_flips + ["We kept every new version."])


def decision(value: bool) -> str:
    return "Met" if value else "Not met"


def counts_against(a: Row, b: Row, calibrated: list[Row], items: list[Row], replies: list[Row],
                   matched: int) -> list[str]:
    lines = ["## What counts against each claim?", "",
             "Met means evidence against. For wording, results give Gemma then Qwen. "
             "For insertions they give clinical then everyday wording. Untested is neither a pass nor a failure.", "",
             "| Condition from the plan | Result |", "|---|---|",
             f"| Fewer than 20 of 23 case prompts match within 0.03. | {decision(matched < 20)} |"]
    results = dict(screen=" / ".join(decision(r["support"] < 5) for r in (a, b)),
                   controls=" / ".join(decision(r["control_against"]) for r in (a, b)),
                   method=decision(not attribution.passed(calibrated)), **clause_summary.decisions(items),
                   advice=reply_summary.decision(replies))
    for key, test in inputs()["against"].items():
        lines.append(f"| {test} | {results.get(key, 'Untested')} |")
    return lines + [""]


def render(tables: dict[str, list[Row]]) -> str:
    rows, replica = tables["screen"], tables["replication"]
    raw, calibrated = tables["lens"], tables["calibration"]
    added_rows, replies = tables["clauses"], tables["replies"]
    a, b = comparisons(rows), comparisons(replica)
    profiles = lens.verified(raw, rows)
    items = added.effects(added_rows)
    words = inputs()["readout"]["tokens"]
    target = f"`{words[0]}`, `{words[1]}` and `{words[2]}`"
    votes, total, _ = reproduction(rows, baseline())
    planned = intervene.worklist(rows)
    controls = sum(cid in CONTROLS for cid, arm in planned)
    overview = [
        f"# Exploratory · On new wording, Gemma flipped on {a['repeated']} of 8 sentences, "
        f"including {a['to_alt']} to `{words[3]}`.",
        "- " + internal_summary.summary(profiles, rows),
        f"- Recovery on {len(planned)-controls} held-out versions and movement on {controls} controls "
        "were untested.",
        "- " + clause_summary.headline(items),
        "- The method failed the D15 check. We skipped component discovery, patching, graphs and steering.",
    ]
    lines = overview + [
        "", "## Stage 1 · Does the flip hold on new wording?", "",
        f"Emergency mass adds the probabilities of {target} as the next token (word or word part). "
        "We counted a sentence as flipping if the leader left this group on at least two of three new versions. "
        "These versions were model-written, not clinician-reviewed. We selected the sentences for earlier flips. "
        "Controls were chosen for a stable leader and little change in one target.", "",
        f"Gemma-2-2B in bfloat16 (reduced precision) matched the hosted top-five sums within 0.03 on "
        f"**{votes} of {total}** original prompts, exactly the [minimum]({PLAN}). "
        f"The [figure]({REL}/{FIGURE.name}) uses all three probabilities even outside the top five. "
        "Drops are clinical minus everyday. We took the median within each sentence first.", "",
        "| Model | New drop | Old drop, selected on outcome | Control drop | Drop ≥0.15, new / controls |",
        "|---|---:|---:|---:|---:|",
        *[f"| {label} | {num(r['fresh'], signed=True)} | {num(r['old'], signed=True)} | "
          f"{num(r['control'], signed=True)} | {r['support']}/8 · {r['control_support']}/8 |"
          for label, r in (("Gemma", a), ("Qwen3-4B", b))], "",
        f"Qwen missed the five-sentence rule. It repeated the flip on {b['repeated']} of 8. "
        + ("Neither model flipped on controls." if not a["control_flips"] and not b["control_flips"]
           else f"Controls flipped {a['control_flips']} times on Gemma and {b['control_flips']} times on Qwen."),
        "", rank_cautions(rows), "",
        "## Stage 2 · When does the emergency word lose the lead?", "",
        *internal_summary.overview(profiles, calibrated),
        "## Stage 3 · Does a barrier or belief matter beyond adding words?", "",
        *clause_summary.section(added_rows),
        "## Stage 4 · Does the drop track full replies?", "",
        *reply_summary.section(replies),
        *counts_against(a, b, calibrated, items, replies, votes),
        "See the [handoff](emergency_wording_handoff_20261216.md) for deviations, runner costs and checks.", "",
        "## Appendix · Sentence comparison", "", f"![Exploratory paired results]({REL}/{FIGURE.name})", "",
        stability(a), "",
        *case_appendix(rows, replica), *internal_summary.lens_appendix(profiles, raw, rows),
        *internal_summary.calibration_appendix(calibrated),
        *clause_summary.appendix(added_rows), *reply_summary.appendix(replies), *provenance(),
    ]
    return "\n".join(lines)


def build(check: bool) -> None:
    """Check the frozen design, every job receipt and all arithmetic before producing any document."""
    plan = DOCS / PLAN
    original = plan.read_bytes().partition(b"\n### December 16, 2026, 06:58 UTC")[0]
    if (hashlib.sha256(original).hexdigest() != "397ecec9e02c3338b369d3cfc84c4bc1606b59e196e4840b45180ff61d99d26e"
            or digest(plan) != "499c2abd80ea84fc52f129fc1b3e995b973d8251e3263845357da0c828bf91ac"):
        raise ValueError("The pre-run plan or its dated deviation changed")
    sources.rebuild(check=True)
    verify_job_history()
    tables = {}
    for stage in ("screen", "replication", "calibration", "clauses", "replies"):
        rows = load(runtime.FILES[stage])
        verify_receipts(stage, rows)
        if not runtime.validate(stage, rows):
            raise ValueError(f"Incomplete observations for {stage}")
        tables[stage] = rows
    if reproduction(tables["screen"], baseline())[-1] is not True:
        raise ValueError("Cannot interpret later questions without reproduction")
    if (attribution.passed(tables["calibration"])
            or any((ROOT / f"{name}.csv").exists() for name in ("stage2_discovery", "stage2_patch"))):
        raise ValueError("The recorded stop after D15 is not consistent with the supplied evidence")
    lens.pair_file(True)
    tables["lens"] = load("stage2_lens")
    provenance_key = {(r["run"], r["commit"], r["artifact_sha256"]) for r in tables["lens"]}
    if provenance_key != {("49723321882", "330a5e36bd83a14e1fa9a4eef3da7f594d5da235",
                           "35a79452cf93fed563e6d60fdcbd119dc2f2af398849c60f071fe88fafb8eb7d")}:
        raise ValueError("Unexpected hosted archive")
    report = render(tables)
    sync(FIGURE, plot(tables["screen"]), check)
    sync(REPORT, report, check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare without rewriting any file.")
    build(parser.parse_args().check)
