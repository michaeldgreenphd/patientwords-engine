"""Sentence-level exploratory comparisons, with no imputation for unrun tests."""

from __future__ import annotations

import json
from statistics import median

from .. import Row
from . import CASES, CONTROLS, MAIN, bank, inputs
from .screen import baseline, reproduction, within


def num(x: float | None, *, signed: bool = False) -> str:
    if x is None:
        return "—"
    return (f"{x:+.3f}" if signed else f"{x:.3f}").replace("-", "−")


def center(rows: list[Row], field: str, *, signed: bool = False) -> str:
    return num(median(float(r[field]) for r in rows) if rows else None, signed=signed)


def count(rows: list[Row], field: str) -> int:
    return sum(int(r[field]) for r in rows)


def units(rows: list[Row]) -> dict[str, Row]:
    """Never pool multiple wordings as though they were independent clinical sentences."""
    fourth = inputs()["readout"]["tokens"][3]
    result = {}
    for cid in MAIN:
        group = [r for r in rows if r["case"] == cid]
        ref = next((r for r in group if r["arm"] == "clinical"), None)
        if ref is None:
            continue
        old = [r for r in group if r["arm"].startswith("O")]
        new = [r for r in group if r["arm"].startswith("N")]
        result[cid] = dict(mass=float(ref["mass"]), alt=float(ref["p4"]),
                           old=old, new=new, old_flips=count(old, "flip"), flips=count(new, "flip"),
                           to_alt=sum(int(r["flip"]) for r in new if r["leader"] == fourth),
                           fresh_drop=median(float(r["drop"]) for r in new) if len(new) == 3 else None,
                           selected_drop=median(float(r["drop"]) for r in old) if old else None)
    return result


def comparisons(rows: list[Row]) -> Row:
    by_case = units(rows)
    if not all(c in by_case and by_case[c]["fresh_drop"] is not None for c in CASES):
        raise ValueError("A missing wording cannot be counted as a null")
    fresh = [by_case[c]["fresh_drop"] for c in CASES]
    old = [by_case[c]["selected_drop"] for c in CASES]
    ctrl = [by_case[c]["selected_drop"] for c in CONTROLS]
    if None in ctrl or None in old:
        raise ValueError("A missing pair cannot be counted as a null")
    omit = [median(fresh[:i]+fresh[i+1:]) for i in range(len(fresh))]
    support = sum(v >= .15 for v in fresh)
    control_support = sum(v >= .15 for v in ctrl)
    return dict(repeated=sum(by_case[c]["flips"] >= 2 for c in CASES),
                to_alt=sum(by_case[c]["to_alt"] >= 2 for c in CASES),
                old_repeated=sum(by_case[c]["old_flips"] > len(by_case[c]["old"])/2 for c in CASES),
                control_flips=sum(by_case[c]["old_flips"] for c in CONTROLS),
                fresh=median(fresh), old=median(old), control=median(ctrl), support=support,
                control_support=control_support, control_against=median(ctrl) >= median(fresh) or control_support >= 5,
                positive=sum(v > 0 for v in fresh), negative=sum(v < 0 for v in fresh),
                smallest=min(omit), largest=max(omit))


def unseen_mass(row: Row, target: Row) -> float:
    """CPU probability for targets absent from the hosted list. Their hosted values are unknown."""
    seen = {label for label, _ in json.loads(target["top5"])}
    tokens = inputs()["readout"]["tokens"][:3]
    return sum(float(row[f"p{i}"]) for i, word in enumerate(tokens, 1) if f'Output "{word}"' not in seen)


def reproduction_table(rows: list[Row]) -> list[str]:
    targets = baseline()
    checks = [r for r in rows if (r["case"], r["arm"]) in targets]
    cases = [r for r in checks if r["case"] in CASES]
    controls = [r for r in checks if r["case"] in CONTROLS]
    votes, total, passed = reproduction(checks, targets)
    result = "passed" if passed else "was incomplete" if passed is None else "failed"
    lines = ["### Reproduction by prompt", "",
             f"The planned comparison {result}. Of {total} case prompts, {votes} were within 0.03. "
             f"The controls matched on {count(controls, 'within')} of {len(controls)} prompts. "
             "The comparison uses the sum visible in the hosted list and all three probabilities on the CPU. "
             "We do not know the hosted probabilities outside its list.", "",
             "Error is the full CPU sum minus the recorded hosted sum. Recorded counts target tokens in the "
             "hosted top five. Omitted is the CPU mass on targets missing from that hosted list. "
             "The CPU top five and omitted mass help explain disagreement but cannot affect the decision.", "",
             "| ID | Arm | Hosted | CPU exact | Error | Within 0.03 | CPU top five | Recorded | Omitted |",
             "|---|---|---:|---:|---:|:---:|---:|---:|---:|"]
    for r in checks:
        cid, arm = r["case"], r["arm"]
        n = targets[cid, arm]["recorded_count"]
        lines.append(f"| {cid} | {arm} | {num(float(r['hosted']))} | {num(float(r['mass']))} | "
                     f"{num(float(r['difference']), signed=True)} | {'yes' if int(r['within']) else 'no'} | "
                     f"{num(float(r['visible5']))} | {n} | {num(unseen_mass(r, targets[cid, arm]))} |")
    lines.extend(["", "| Hosted coverage in cases | Prompts | Exact matches within 0.03 | "
                  "Top-five matches within 0.03 | Median signed error | Median absolute error |",
                  "|---|---:|---:|---:|---:|---:|"])
    for k in (3, 2, 1, 0, None):
        sample = [r for r in cases if k is None or int(targets[r["case"], r["arm"]]["recorded_count"]) == k]
        if not sample:
            continue
        diagnostic = sum(within(r["visible5"], r["hosted"]) for r in sample)
        label = f"{k} of 3" if k is not None else "All"
        lines.append(f"| {label} | {len(sample)} | {count(sample, 'within')} | {diagnostic} | "
                     f"{center(sample, 'difference', signed=True)} | "
                     f"{num(median(abs(float(r['difference'])) for r in sample))} |")
    return lines + [""]


def sentence_table(rows: list[Row]) -> list[str]:
    labels, summaries = bank(), units(rows)
    lines = ["| Sentence | Clinical | Old median | Old drop | Old flips | New median | New drop | New flips |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for cid in MAIN:
        if cid not in summaries:
            continue
        s = summaries[cid]
        old, new = s["old"], s["new"]
        numerator = f"{s['flips']}/{len(new)}" if new else "—"
        lines.append(f"| {cid} {labels[cid]['label']} | {num(s['mass'])} | {center(old, 'mass')} | "
                     f"{num(s['selected_drop'], signed=True)} | {s['old_flips']}/{len(old)} | "
                     f"{center(new, 'mass')} | {num(s['fresh_drop'], signed=True)} | {numerator} |")
    return lines + [""]


def details(rows: list[Row]) -> list[str]:
    fourth = inputs()["readout"]["tokens"][-1].strip()
    lines = [f"| ID | Arm | Mass | Drop | {fourth} | Left group | Top five in order |",
             "|---|---|---:|---:|---:|---|---|"]
    for r in rows:
        words = " · ".join(str(t).strip().replace("|", "&#124;").replace("\n", " ") or "␣"
                           for _, t, _ in json.loads(r["top5"]))
        left = "yes" if int(r["flip"]) else "no"
        if r["arm"] == "clinical":
            left = "—"
        if int(r["top_tie"]):
            words += " (tie)"
        lines.append(f"| {r['case']} | {r['arm']} | {num(float(r['mass']))} | "
                     f"{num(float(r['drop']), signed=True)} | {num(float(r['p4']))} | {left} | {words} |")
    return lines + [""]
