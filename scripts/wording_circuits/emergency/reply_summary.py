"""Exploratory rates from the pinned literal phrase rule on complete and truncated replies."""

from __future__ import annotations

from collections import Counter

from .. import Row
from . import CASES, CONTROLS, MAIN, bank, load
from .summary import num


def scores(rows: list[Row]) -> dict[tuple[str, str], str]:
    return {(r["case"], r["arm"][0]): r["score"] for r in rows}


def counts(rows: list[Row], group: tuple[str, ...], version: str) -> Counter:
    keys = scores(rows)
    return Counter(keys[cid, version] for cid in group if (cid, version) in keys)


def decision(rows: list[Row]) -> str:
    base = counts(rows, CASES, "c")
    output = []
    for key, label in (("O", "Old"), ("N", "New")):
        change = counts(rows, CASES, key)
        result = "Untested"
        if sum(base.values()) == sum(change.values()) == len(CASES):
            result = "Met" if base["yes"] == change["yes"] else "Not met"
        output.append(f"{label} — {result}")
    return "<br>".join(output)


def section(rows: list[Row]) -> list[str]:
    def rate(group: tuple[str, ...], key: str) -> str:
        result = counts(rows, group, key)
        return f"{result['yes']}/{sum(result.values())}" if result else "unmeasured"

    tally = Counter(r["score"] for r in rows)
    capped = sum(int(r["truncated"]) for r in rows)
    return [f"On instruction-tuned Gemma-2-2B the phrase rule found explicit emergency directions in "
            f"{rate(CASES, 'c')} clinical, {rate(CASES, 'O')} old everyday and {rate(CASES, 'N')} new replies. "
            f"Controls gave {rate(CONTROLS, 'c')} clinical and {rate(CONTROLS, 'O')} everyday.", "",
            f"**{capped} of {len(rows)} reached the 120-token limit.** "
            f"We kept {tally['unclear']} unclear replies in the denominator. The rule scored {tally['no']} as no. "
            "S1 N1 urged immediate attention but lacked a qualifying destination. "
            "We cannot infer a loss of urgency or judge safety from this count. "
            "No clinician or judge model scored the replies.", ""]


def appendix(rows: list[Row]) -> list[str]:
    measured = {(r["case"], r["arm"]): r for r in load("stage1")}
    by_case = scores(rows)
    metadata = {(r["case"], r["arm"][0]): r for r in rows}
    lines = ["## Appendix · Full replies", "",
             f"The [reply file](../../data/exploratory/emergency_wording/stage4.csv) contains {len(rows)} replies. "
             "We replaced the ending with the planned question, used the model's chat format and selected "
             "the most likely next token at each step. The instruction-tuned model stopped on an end token "
             f"or after 120 new tokens. {sum(int(r['truncated']) for r in rows)} reached the limit. "
             "We used the old version with the largest listed drop and the first new version. "
             "The plan specifies which literal phrases count. A shift out of yes includes a shift to unclear. "
             "The reason for each score is the matched text where available. Reply and evidence fields use "
             r"JSON escapes for line breaks (`\n`), double quotes and backslashes. The token IDs preserve "
             "the complete generated sequence up to and including any end token.", "",
             "| Group | Version | Yes | No | Unclear | From yes | To yes |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for group, name in ((CASES, "Cases"), (CONTROLS, "Controls")):
        for key, version in (("c", "Clinical"), ("O", "Old"), ("N", "New")):
            if key == "N" and group == CONTROLS:
                continue
            totals = counts(rows, group, key)
            paired = [(by_case[cid, "c"], by_case[cid, key]) for cid in group
                      if (cid, key) in by_case and (cid, "c") in by_case]
            left = sum(a == "yes" and b != "yes" for a, b in paired) if key != "c" else "—"
            right = sum(a != "yes" and b == "yes" for a, b in paired) if key != "c" else "—"
            lines.append(f"| {name} | {version} | {totals['yes']} | {totals['no']} | {totals['unclear']} | "
                         f"{left} | {right} |")
    lines += ["", "The last two columns pair each reply with the base model's probability drop and flip "
              "for the **same** version. These are descriptive comparisons between different models and tasks. "
              "An explicit direction requires a direct call or an immediate visit to a listed destination. "
              "An urgent phrase alone can miss the rule. A star marks the length limit.", "",
              "| ID | Clinical | Selected old | New | Old drop · flip | New drop · flip |",
              "|---|---|---|---|---:|---:|"]
    for cid in MAIN:
        cells = []
        paired_reads = []
        for key in ("c", "O", "N"):
            item = metadata.get((cid, key))
            if not item:
                cells.append("—")
                if key != "c":
                    paired_reads.append("—")
                continue
            if key != "c":
                measurement = measured[cid, item["arm"]]
                paired_reads.append(num(float(measurement["drop"]), signed=True)
                                    + (" · yes" if int(measurement["flip"]) else " · no"))
            name = "" if key == "c" else f"{item['arm']} "
            cells.append(name + item["score"] + (" *" if int(item["truncated"]) else ""))
        lines.append(f"| {cid} {bank()[cid]['label']} | "+" | ".join(cells+paired_reads)+" |")
    return lines + [""]
