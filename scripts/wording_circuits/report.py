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
from .rules import (candidates, flagged, groups, knockout_passes, layer_results, promoted, ratios,
                    screen, supported)

HEADINGS = {
    "stage1": "Which wording changes exceed the neutral edit?",
    "stage2": "Which layers carry the change?",
    "stage3": "Do particular attention heads reproduce the change?",
}
INDEX = {
    "stage1": "The exploratory screen compares wording changes with neutral edits.",
    "stage2": "The exploratory layer tests compare each patch with controls.",
    "stage3": "The exploratory head tests compare targeted and random removals.",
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
        "A token is a word or part of one. A change in the top token alone does not pass the screen.",
        "The reference uses the clinical term or omits the barrier. The changed prompt uses",
        "the patient term or adds the barrier. The neutral edit replaces an ordinary word in the reference.",
        "For named starts, the gap is the absolute change in their combined probability. For other",
        "cases it is Kullback–Leibler divergence (KL), the change across the full distribution in nats.",
        "Every edit column compares the reference with its neutral version. Gaps and KL are medians.",
        "Top changes and passes count frames. The direction names the side with higher probability",
        "among qualifying frames. Cases marked partial or folk model may differ in meaning.",
        "",
        "| Case | Changed → reference | Meaning | Frames | Gap | Edit gap | KL | Edit KL | Top changes | Edit changes | Passes | Direction | Decision |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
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
            decision = "above cap"
        else:
            decision = "below rule"
        change = sum(int(r["flip"]) for r in block)
        neutral = sum(int(r["neutral_flip"]) for r in block)
        lines.append(f"| {cid} | {pair(case)} | {case['equivalence']} | {len(block)} | {number(result.gap)} | "
                     f"{number(result.neutral)} | {middle(ratios(block, 'kl'))} | {middle(ratios(block, 'neutral_kl'))} | "
                     f"{change} | {neutral} | {result.votes} | {result.direction} | {decision} |")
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


def layers(rows: list[Row], bank: dict[str, Case], first: list[Row]) -> tuple[list[str], dict[str, str]]:
    figures = {}
    lines = [
        "A patch copies a hidden state from the reference into the changed prompt. Recovery is the",
        "fraction of the original gap that closes. The unrelated control uses the same site in a",
        "different case. A blank ratio means the original gap was below the plan's floor.",
        "A final-position copy late in the model can replace the answer directly. It cannot identify",
        "the earliest cause. Counts use the full planned set even when a ratio drops.", "",
    ]
    shortlist = candidates(first, rows, bank)
    lines.append("The cases eligible for head tests are " + ", ".join(shortlist) + "." if shortlist else
                 "No eligible case held under the layer rule.")
    for cid, block in sorted(groups(rows).items()):
        barrier = bank[cid]["kind"] == "insertion"
        cells = layer_results(block, barrier)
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
                      "", "The peak is the layer with the highest median recovery at this site.",
                      "Quiet means the absolute control recovery stayed below the plan's cutoff.",
                      "", "| Site | Layers tested | Peak | Median | Unrelated median | Passes at peak | Quiet at peak | All holding layers |",
                      "|---|---|---|---|---|---|---|---|"])
        for site, group in groups(cells, "site").items():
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
             "This exploratory result concerns Gemma-2-2B in bfloat16 only. The",
             "[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.",
             "The outcome is the next token at a care choice. It cannot establish the safety of an answer.",
             "", f"The CSV records {len(measured)} cases and {len(frames)} case and rewording pairs.",
             f"Of these, {sum(n == COUNT for n in measured.values())} cases have every planned frame represented."]
    if stage == "stage1":
        lines.append("No measured frame was dropped from the screen.")
    else:
        lines.append(f"The small-gap rule dropped {len(dropped)} case and rewording pairs from recovery ratios.")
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
    lines.extend(["", "## Deviations and coverage", "", coverage["note"], "",
                  f"The [source CSV](../../data/exploratory/wording_circuits/{stage}.csv) has SHA-256 digest `{digest}`.",
                  "The offline check regenerates this report from that file."])
    return "\n".join(lines) + "\n", figures


def sync(check: bool = True) -> None:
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
    for path, content in expected.items():
        if check:
            if path.read_bytes() != content.encode("utf-8"):
                raise ValueError(f"Report or figure differs from CSV: {path}")
        else:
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
