"""Regenerate and check exploratory reports and plots from the committed CSVs."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from html import escape
from pathlib import Path
from statistics import median

from . import CONTROL, COUNT, DATA, DOCS, STAGES, Case, Row, cases, report_path
from .figure import figure
from .records import read_csv
from .rerun_report import NAME, render_rerun
from .transfer import RERUN
from .rules import (MIN_GAP, VOTES, candidates, flagged, groups, knockout_passes, layer_results,
                    promoted, ratios, screen, supported)

HEADINGS = {
    "stage1": "Which wording changes exceed the neutral edit?",
    "stage2": "Which layers carry the change?",
    "stage3": "Do particular attention heads reproduce the change?",
}
INDEX = {
    "stage1": "The exploratory screen compares wording changes with neutral edits.",
    "stage2": "The exploratory layer tests compare each patch with controls.",
    "stage3": "The exploratory head report records whether any layer qualified for testing.",
}
COVERAGE = DATA / "status/coverage.json"


def number(value: float | None) -> str:
    if value is None:
        return "—"
    if 0 < abs(value) < 0.001:
        return f"{value:.2g}"
    return f"{value:.3f}"


def middle(values: list[float]) -> str:
    return number(median(values)) if values else "—"


def pair(case: Case) -> str:
    return case["patient"].strip() + " → " + (case["clinical"] or "no insertion")


def common_winners(rows: list[Row], arm: str) -> str:
    """Count first-place pieces, keeping tied choices in token identifier order."""
    counts: Counter[tuple[int, str]] = Counter()
    for row in rows:
        identifier, piece, _ = json.loads(row["top_" + arm])[0]
        counts[identifier, piece] += 1
    result = []
    for (_, piece), count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:2]:
        # Distinguish a leading space from no space, even for a whitespace-only token.
        quoted = json.dumps(piece, ensure_ascii=False)
        text = escape(quoted, quote=False).replace("|", "&#124;").replace("`", "&#96;")
        result.append(f"<code>{text}</code> ({count})")
    return ", ".join(result)


def screening(rows: list[Row], bank: dict[str, Case]) -> list[str]:
    selected = promoted(rows, bank)
    blocks = groups(rows)
    eligible = [cid for cid, block in blocks.items() if bank[cid]["role"] == "screen" and len(block) == COUNT]
    above = [cid for cid in eligible if screen(blocks[cid]).passes]
    lines = [
        f"Of {len(eligible)} complete cases allowed to advance, {len(above)} met the screen rule.",
        "The shortlist in order of median gap is " + ", ".join(selected) + "." if selected else
        "No eligible case passed the screen.",
        "Rows marked screen only are not native-speaker checked.",
    ]
    if eligible:
        named = [cid for cid in eligible if blocks[cid][0]["metric"] == "mass"]
        named_pass = [cid for cid in named if cid in above]
        distribution = len(eligible) - len(named)
        lines.extend([
            "",
            f"Of {len(named)} cases with a fixed answer start or set of starts, {len(named_pass)} passed"
            + (f" ({', '.join(named_pass)})." if named_pass else "."),
            f"Of {distribution} cases judged on the whole distribution, {len(above) - len(named_pass)} passed.",
            "The first token can be a fragment, an article or punctuation. Even a large shift in its",
            "probability does not tell us what a complete answer would recommend.",
        ])
    if CONTROL in blocks:
        control = blocks[CONTROL]
        result = screen(control)
        lines.extend([
            "",
            f"The negative control {CONTROL} met the frame rule in {result.votes} of {len(control)} frames.",
            f"The top token changed in {sum(int(r['flip']) for r in control)} frames for the swap and "
            f"{sum(int(r['neutral_flip']) for r in control)} for the neutral edit.",
            "The control also passed the screen. This limits how specifically the rule identifies a change in care."
            if result.passes else "The control did not pass the complete screen rule.",
            "It goes to the layer tests separately and cannot enter the shortlist.",
        ])
    lines.extend([
        "",
        "## How often did the change exceed a neutral edit?",
        "",
        "A change in the top token alone does not pass the screen.",
        "The reference uses the clinical term or omits the barrier. The changed prompt uses",
        "the patient term or adds the barrier. The neutral edit replaces an ordinary word in the reference.",
        "For named starts, the gap is the absolute change in their combined probability. For other",
        "cases it is Kullback–Leibler divergence (KL), the change across the full distribution in nats.",
        "Every edit column compares the reference with its neutral version. Both gaps are medians.",
        "The table marks probability gaps with P. All other gaps are KL. Top changes count frames.",
        "Passes count frames that beat the neutral edit and cleared the size rule together.",
        "Named starts also have to move in the same direction. The denominator is the number of frames.",
        "Cases marked partial or folk model may differ in meaning.",
        "",
        "| Case | Changed → reference | Meaning | Gap | Edit gap | Top changes | Edit changes | Passes | Decision |",
        "|---|---|---|---|---|---|---|---|---|",
    ])
    for cid, block in sorted(blocks.items()):
        case = bank[cid]
        result = screen(block)
        if cid == CONTROL:
            decision = "control"
        elif case["role"] == "screen only":
            decision = "screen only"
        elif len(block) != COUNT:
            decision = "partial"
        elif cid in selected:
            decision = "shortlist"
        elif result.passes:
            decision = "pass, outside shortlist"
        else:
            decision = "below rule"
        change = sum(int(r["flip"]) for r in block)
        neutral = sum(int(r["neutral_flip"]) for r in block)
        unit = " P" if block[0]["metric"] == "mass" else ""
        lines.append(f"| {cid} | {pair(case)} | {case['equivalence']} | {number(result.gap)}{unit} | "
                     f"{number(result.neutral)}{unit} | {change} | {neutral} | {result.votes}/{len(block)} | {decision} |")
    lines.extend(["", "The table uses the thresholds in the [fixed plan](wording_circuits_plan_20261214.md).",
                  "A large KL need not indicate a change in the meaning of an answer. The shortlist",
                  "is a priority order. The layer report records which cases were actually tested.", "",
                  "## Which tokens came first?", "",
                  "Each cell shows the most frequent winner and the runner-up, when present.",
                  "Counts in parentheses are the number of frames in which that piece ranked first.",
                  "Ties in frequency use the lower token identifier first. Quotes preserve leading spaces.",
                  "The CSV keeps the full ranked lists for each frame.", "",
                  "| Case | Reference | Changed | Neutral |", "|---|---|---|---|"])
    for cid, block in sorted(blocks.items()):
        values = [common_winners(block, arm) for arm in ("ref", "changed", "neutral")]
        lines.append(f"| {cid} | " + " | ".join(values) + " |")
    lines.extend(["",
                  "## Which answer starts moved?", "",
                  "These cases use probability for selection. For comparison, the table also gives",
                  "the median KL against each edit. The direction names the side with higher",
                  "primary probability among the qualifying frames.", "",
                  "| Case | Direction | KL | Edit KL |", "|---|---|---|---|"])
    for cid, block in sorted(blocks.items()):
        if block[0]["metric"] == "mass":
            lines.append(f"| {cid} | {screen(block).direction} | {middle(ratios(block, 'kl'))} | "
                         f"{middle(ratios(block, 'neutral_kl'))} |")
    lines.extend(["",
                  "Each entry is the median probability of a token beginning with the specified text",
                  "after a leading space. A start can match several words with different meanings.",
                  "The combined row sums the available primary starts within each frame before taking the median.",
                  "The CSV also preserves the exact single-token reading when",
                  "available. The other lead cases lacked named answer starts. Their top-token probabilities",
                  "under all wordings are in the cross column.", "",
                  "| Case | Start | Use | Reference | Changed | Neutral |",
                  "|---|---|---|---|---|---|"])
    found = False
    for cid, block in sorted(blocks.items()):
        if bank[cid].get("primary_count", 0) > 1:
            totals = [middle(ratios(block, "mass_" + arm)) for arm in ("ref", "changed", "neutral")]
            lines.append(f"| {cid} | Combined | primary | " + " | ".join(totals) + " |")
        for index, start in enumerate(bank[cid].get("answer_starts", [])):
            found = True
            usage = "primary" if index < bank[cid]["primary_count"] else "descriptive"
            values = []
            for arm in ("ref", "changed", "neutral"):
                probs = [json.loads(r[f"starts_{arm}"])[start][0] for r in block]
                if any(x is None for x in probs) and not all(x is None for x in probs):
                    raise ValueError("Inconsistent vocabulary availability")
                values.append("unavailable" if probs[0] is None else middle(probs))
            lines.append(f"| {cid} | `{start.strip()}` | {usage} | " + " | ".join(values) + " |")
    if not found:
        lines = lines[:lines.index("## Which answer starts moved?")]
    lines.extend(["", "Each top list stores the identifier, decoded piece and probability in rank order.",
                  "Each named start stores the summed probability and exact-piece probability, with null for",
                  "a missing piece. Unavailable starts contribute no token to the sum. The cross column uses reference, changed, then neutral order."])
    return lines


def repeated_gaps(first: list[Row], blocks: dict[str, list[Row]]) -> list[str]:
    """Compare the two measured baselines without silently substituting one for the other."""
    source = {(r["case"], int(r["frame"])): float(r["gap"]) for r in first}
    lines = ["", "## Did the unpatched predictions agree across runs?", "",
             "Each layer worker measured its own starting gap before copying any states.",
             "The table compares that gap with the same frame in the",
             "[screen CSV](../../data/exploratory/wording_circuits/stage1.csv).",
             "It shows the median absolute gaps and the largest absolute difference between runs.",
             "A crossing means the two runs disagreed about whether to drop that frame.",
             "The cause of any differences is unknown. Each ratio uses its own run's gap.", "",
             "| Case | Unit | Screen | Layer run | Largest difference | Crossings |",
             "|---|---|---|---|---|---|"]
    for cid, block in sorted(blocks.items()):
        unique: dict[int, float] = {}
        for row in block:
            frame, gap = int(row["frame"]), float(row["gap"])
            if unique.setdefault(frame, gap) != gap:
                raise ValueError(f"Inconsistent layer baseline in {cid}, frame {frame}")
        before = [source[cid, f] for f in unique]
        current = list(unique.values())
        changes = max(abs(a - b) for a, b in zip(before, current))
        crossed = sum((abs(a) < MIN_GAP) != (abs(b) < MIN_GAP) for a, b in zip(before, current))
        unit = "nats" if block[0]["metric"] == "KL" else "probability"
        lines.append(f"| {cid} | {unit} | {middle(list(map(abs, before)))} | "
                     f"{middle(list(map(abs, current)))} | {number(changes)} | {crossed} |")
    return lines


def layers(rows: list[Row], bank: dict[str, Case], first: list[Row]) -> tuple[list[str], dict[str, str]]:
    figures = {}
    blocks = groups(rows)
    grids = {cid: layer_results(block, bank[cid]["kind"] == "insertion") for cid, block in blocks.items()}
    shortlist = candidates(first, rows, bank)
    untested = [cid for cid in promoted(first, bank) if cid not in blocks]
    lines = [
        "**The cases eligible for head tests are " + ", ".join(shortlist) + ".**" if shortlist else
        "**No eligible case passed the layer test with its controls.**",
        "",
        "A patch copies the model's running state after a layer from the reference into the changed",
        "prompt. We tested the last token of the term and the last position of the prompt separately.",
        "Recovery is the fraction of the original gap that closes. A negative value means that",
        "the gap grew. For a distribution, the gap is Kullback–Leibler divergence (KL), a measure",
        "of how much the next-token probabilities differ, in units called nats.",
        "",
        "The unrelated control copies the same position from a different case. A patch passes a",
        "frame if it closes at least half the gap. A control is quiet if its absolute effect is less",
        "than a tenth of the gap. The [plan](wording_circuits_plan_20261214.md) requires both counts",
        "to reach at least three quarters of the planned frames at the same layer and position.",
        "A blank ratio means the original gap was below the plan's floor.",
        "A final-position copy late in the model can replace the answer directly. It cannot identify",
        "the earliest cause.",
    ]
    tested = [cell for cid, grid in grids.items() if cid != CONTROL for cell in grid if cell["n"] == COUNT]
    recovered = [cell for cell in tested if cell["votes"] >= VOTES]
    if recovered:
        lines.extend(["", f"Excluding {CONTROL}, {len(recovered)} of {len(tested)} complete comparisons of",
                      "a case, position and layer met the recovery requirement.",
                      "At those same positions and layers, the largest number of quiet control frames was "
                      f"{max(c['low'] for c in recovered)} of {recovered[0]['n']}."])
    if untested:
        lines.append("The shortlisted cases without layer measurements were " + ", ".join(untested) + ".")
    if blocks.keys() - {CONTROL} and all(bank[cid]["equivalence"] == "partial" for cid in blocks if cid != CONTROL):
        lines.append("Every tested pair except the control was marked as a partial match in meaning.")
    lines.extend(["", "In the figures the vertical spacing is linear through full recovery in either",
                  "direction. Beyond that range, successive ticks represent tenfold changes.",
                  "The CSV retains every value without clipping. The peak in each table is the layer",
                  "with the highest median recovery for that position."])
    for cid, block in sorted(blocks.items()):
        barrier = bank[cid]["kind"] == "insertion"
        cells = grids[cid]
        figures[cid] = figure(cid, cells)
        used = {r["frame"] for r in block}
        dropped = {r["frame"] for r in block if r["recovery"] == ""}
        eligible = flagged(block, barrier)
        lines.extend(["", f"## {cid} · {pair(bank[cid])}", "",
                      f"The test reached {len(used)} frames and dropped {len(dropped)} for a small gap.",
                      f"The unrelated donor was {block[0]['unrelated']}.",
                      "The head-test order starts with layers " + ", ".join(map(str, eligible)) + "." if eligible else
                      "No layer met both recovery and control requirements.",
                      "", f"![{cid} exploratory median recovery and control](../../data/exploratory/wording_circuits/figures/{cid}.svg)",
                      "", "| Position | Layers tested | Peak layer | Median | Unrelated median | Passes at peak | Quiet at peak | Passing layers |",
                      "|---|---|---|---|---|---|---|---|"])
        for site, group in sorted(groups(cells, "site").items(), reverse=True):
            valid = [c for c in group if c["median"] is not None]
            peak = max(valid, key=lambda r: (r["median"], -r["layer"])) if valid else None
            held = ", ".join(str(c["layer"]) for c in sorted(group, key=lambda c: c["layer"]) if c["holds"])
            stats = (f"{peak['layer']} | {number(peak['median'])} | {number(peak['control'])} | "
                     f"{peak['votes']} | {peak['low']}") if peak else "— | — | — | — | —"
            lines.append(f"| {site} | {len(group)} | {stats} | {held or 'none'} |")
        if barrier:
            once = list({r["frame"]: r for r in block}.values())
            filler = ratios(once, "filler_effect")
            lines.extend(["", "The equal-length filler changed the reference by a median fraction of "
                          f"{middle(filler)} of the original gap. Its absolute effect was quiet on "
                          f"{sum(abs(x) < 0.10 for x in filler)} frames.", "",
                          "The attention test blocks the last position from reading the inserted tokens.",
                          "It is separate from the layer decision.", "",
                          "| Blocked layers | Frames | Dropped | Median recovery |", "|---|---|---|---|"])
            for window, window_rows in groups([r for r in block if r["site"] == "attention"], "layer").items():
                values = ratios(window_rows)
                lines.append(f"| {window} | {len(window_rows)} | {len(window_rows)-len(values)} | {middle(values)} |")
    if first:
        lines.extend(repeated_gaps(first, blocks))
    return lines, figures


def head_tests(rows: list[Row]) -> list[str]:
    lines = [
        "A head is a component that reads information from other positions. We first copied each",
        "head's last output individually. We then zeroed the selected outputs in the reference and",
        "measured how much of the original change this reproduced. Random sets match the number",
        "of selected heads in each layer. All random sets must stay quiet under the fixed rule.",
        "The control uses the same sets on the negative-control prompts.",
    ]
    for cid, block in sorted(groups(rows).items()):
        ranks = groups([r for r in block if r["exploratory_test"] == "rank"], "heads")
        sets = [r for r in block if r["exploratory_test"] == "knockout" and int(r["draw"]) == 0]
        lines.extend(["", f"## {cid}", "", f"The search tested {len(ranks)} individual heads.",
                      "The set passed the removal and random-control tests." if supported(block) else
                      "No set met all requirements for a head claim."])
        if not sets:
            lines.append("There are no recorded set removals.")
            continue
        lines.extend([f"The candidate set in layer and head order was `{sets[0]['heads']}`.",
                      f"The random seed was {sets[0]['seed']}.", "",
                      "| Source | Test | Frames | Dropped | Median effect | Passes | Quiet draws | Draws |",
                      "|---|---|---|---|---|---|---|---|"])
        for kind in ("knockout", "path", "fresh"):
            for source, group in groups([r for r in block if r["exploratory_test"] == kind], "source").items():
                by_draw = groups(group, "draw")
                named = by_draw.pop("0", [])
                values = ratios(named)
                needed = 5 if kind == "fresh" else 9
                quiet = sum(sum(abs(x) < 0.10 for x in ratios(draw)) >= needed for draw in by_draw.values())
                lines.append(f"| {source} | {kind} | {len(named)} | {len(named)-len(values)} | {middle(values)} | "
                             f"{sum(x >= 0.5 for x in values)} | {quiet} | {len(by_draw)} |")
        for kind in ("path", "fresh"):
            subset = [r for r in block if r["exploratory_test"] == kind]
            if subset:
                result = "passed" if knockout_passes(subset, 6 if kind == "fresh" else COUNT) else "did not pass"
                lines.append(f"\nThe {kind} test {result}.")
            else:
                lines.append(f"\nThe {kind} test did not run.")
    return lines


def render(stage: str, rows: list[Row], coverage: Row, bank: dict[str, Case],
           digest: str, first: list[Row] | None = None) -> tuple[str, dict[str, str]]:
    """All counts and effects are computed here from rows, including missing and partial coverage."""
    frames = {(r["case"], r["frame"]) for r in rows if r.get("source", r["case"]) == r["case"]
              and r.get("exploratory_test") != "fresh"}
    measured = Counter(cid for cid, frame in frames)
    missing = sorted(set(coverage["case_ids"]) - set(measured))
    dropped = {(r["case"], r["frame"]) for r in rows if r.get("recovery") == ""
               and r.get("source", r["case"]) == r["case"] and r.get("exploratory_test") != "fresh"}
    lines = [f"# {HEADINGS[stage]} (exploratory)", "",
             "This exploratory test concerns only Gemma-2-2B in bfloat16, a reduced precision format. The",
             "[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.",
             "A frame is one sentence wording used for both sides of a comparison. A token is a word or part of one.",
             "The outcome is the next token at a care choice. It cannot establish the safety of an answer.",
             "", f"The CSV covers {len(measured)} cases and {len(frames)} rewordings in total."]
    if measured and all(n == COUNT for n in measured.values()):
        lines.append(f"Every measured case has {max(measured.values())} rewordings.")
    elif measured:
        lines.append(f"Of these cases, {sum(n == COUNT for n in measured.values())} have all planned rewordings.")
    if stage == "stage1":
        lines.append("No measured frame was dropped from the screen.")
    elif rows:
        lines.append(f"The small-gap rule excluded {len(dropped)} rewordings from recovery ratios.")
    else:
        lines.append("There were no measured gaps to drop.")
    if missing:
        lines.append("No measurements arrived for " + ", ".join(missing) + ".")
    if coverage.get("partial"):
        lines.append("This stage is partial. An incomplete job cannot establish a null result.")
    figures = {}
    if rows:
        lines.append("")
        if stage == "stage1":
            lines.extend(screening(rows, bank))
        elif stage == "stage2":
            results, figures = layers(rows, bank, first or [])
            lines.extend(results)
        else:
            lines.extend(head_tests(rows))
    else:
        lines.extend(["", "This stage has no measurements. No effect can be estimated."])
        if stage == "stage3":
            lines.append("An attention head is a model component that reads information from other positions.")
    lines.extend(["", "## Deviations and coverage", "", coverage["note"]])
    if stage == "stage2" and first:
        outside = [cid for cid in promoted(first, bank) if cid not in coverage["case_ids"]]
        if outside:
            lines.extend(["", "The observed worker times left too little time for " + " and ".join(outside)
                          + " under the [timing rule](wording_circuits_plan_20261214.md#deviations)."
                          + " Those cases have screen results only."])
    lines.extend(["",
                  f"The [source CSV](../../data/exploratory/wording_circuits/{stage}.csv) has SHA-256 checksum `{digest}`.",
                  "The offline check regenerates this report from the recorded measurements."])
    return "\n".join(lines) + "\n", figures


def sync(check: bool = True, *, rerun_only: bool = False) -> None:
    """Compare every byte, including each figure. Missing paired files are errors."""
    state = json.loads(COVERAGE.read_text(encoding="utf-8")) if COVERAGE.exists() else {}
    index_path = DOCS.parent / "README.md"
    index = index_path.read_text(encoding="utf-8")
    first = []
    expected: dict[Path, str] = {}
    for stage in STAGES:
        path = DATA / f"{stage}.csv"
        report = report_path(stage)
        if stage not in state:
            if path.exists() or report.exists():
                raise ValueError(f"Missing coverage for {stage}")
            continue
        rows = read_csv(stage)
        if stage == "stage1":
            first = rows
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        content, plots = render(stage, rows, state[stage], cases(), digest, first)
        expected[report] = content
        expected.update({DATA / "figures" / f"{cid}.svg": svg for cid, svg in plots.items()})
        if report.name not in index:
            if check:
                raise ValueError(f"Missing documentation index entry for {stage}")
            marker = "| [`docs/exploratory/first_model_run_packet_"
            if marker not in index:
                raise ValueError("Missing index insertion point")
            entry = f"| [`docs/exploratory/{report.name}`](exploratory/{report.name}) | {INDEX[stage]} |\n"
            index = index.replace(marker, entry + marker, 1)
    originals = set(expected)
    table = DATA / f"{RERUN}.csv"
    if table.exists():
        rows = read_csv(RERUN)
        digest = hashlib.sha256(table.read_bytes()).hexdigest()
        content, plots = render_rerun(rows, cases(), digest)
        expected[DOCS / NAME] = content
        expected.update({DATA / "figures" / f"{name}.svg": svg for name, svg in plots.items()})
        if NAME not in index:
            marker = "| [`docs/exploratory/wording_circuits_handoff_"
            if check or marker not in index:
                raise ValueError("Missing rerun index entry or insertion point")
            entry = (f"| [`docs/exploratory/{NAME}`](exploratory/{NAME}) | The exploratory rerun compares "
                     "donors, equally long insertions and the effect of blocking attention. |\n")
            index = index.replace(marker, entry + marker, 1)
    elif (DOCS / NAME).exists() or NAME in index or any((DATA / "status").glob("*-rerun-*.json")):
        raise ValueError("Missing rerun CSV")
    for path, content in expected.items():
        if check or (rerun_only and path in originals):
            if path.read_bytes() != content.encode("utf-8"):
                raise ValueError(f"Report or figure differs from CSV: {path}")
        elif not path.exists() or path.read_bytes() != content.encode("utf-8"):
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(content, encoding="utf-8")
    if set((DATA / "figures").glob("*.svg")) - set(expected):
        raise ValueError("Unmatched figure")
    if not check:
        index_path.write_text(index, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    sync(check=parser.parse_args().check)
