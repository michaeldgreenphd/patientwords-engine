"""Render the exploratory rerun, with all numerical claims derived from its CSV."""

from __future__ import annotations

import json
from dataclasses import dataclass
from statistics import median

from . import COUNT, Case, Row
from .figure import figure
from .rules import MIN_GAP, VOTES, groups, ratios
from .transfer import BARRIERS, ORDER, SITES, SOURCES, WINDOWS, layer_counts, method_check, planned, sites

NAME = "wording_circuits_rerun_20261215.md"
LABELS = {"term": "term", "middle": "intervening span", "final": "final position"}
PATH = "../../data/exploratory/wording_circuits"


def show(x: float | str | None) -> str:
    if x is None or x == "":
        return "—"
    return f"{float(x):.3f}" if abs(float(x)) >= 0.001 or not float(x) else f"{float(x):.2g}"


def center(values: list[float]) -> str:
    return show(median(values)) if values else "—"


def mid(rows: list[Row], key: str) -> str:
    return center(ratios(rows, key))


@dataclass
class Summary:
    cid: str
    rows: list[Row]
    base: list[Row]
    cells: list[Row]

    @classmethod
    def build(cls, cid: str, rows: list[Row]) -> Summary:
        base = sorted((r for r in rows if r["site"] == "base"), key=lambda r: int(r["frame"]))
        return cls(cid, rows, base, layer_counts(rows))

    def missing(self) -> int:
        return COUNT * len(planned(self.cid)) - len(self.rows)

    def kept(self) -> list[Row]:
        return [r for r in self.base if abs(float(r["gap"])) >= MIN_GAP]

    def holding(self, site: str) -> list[int]:
        return sorted(c["layer"] for c in self.cells if c["site"] == site and c["holds"])

    def overview(self) -> str:
        if not self.rows:
            return f"No measurements are available for {self.cid}."
        if not self.missing() and not any(self.holding(s) for s in sites(self.cid)):
            if self.cid in BARRIERS:
                return f"No layer held at the final position for {self.cid}."
            return f"No layer held at any tested position for {self.cid}."
        held = [s for s in sites(self.cid) if self.holding(s)]
        if not held:
            if not any(r["n"] == COUNT for r in self.cells):
                return f"{self.cid} has no complete layer tests."
            completed = sorted(r["layer"] for r in self.cells if r["n"] == COUNT and r["site"] == "final")
            if (completed and completed == list(range(completed[0], completed[-1] + 1))
                    and all(r["site"] == "final" for r in self.cells)):
                span = f"{completed[0]}–{completed[-1]}" if len(completed) > 1 else str(completed[0])
                return f"No {self.cid} layer held in the complete final-position tests ({span})."
            return f"{self.cid} has no holding layer in its completed tests."
        qualifiers = []
        for site in held:
            layers = self.holding(site)
            if len(layers) == 1:
                bounds = f"layer {layers[0]}"
            elif layers == list(range(layers[0], layers[-1] + 1)):
                bounds = f"layers {layers[0]}–{layers[-1]}"
            else:
                bounds = "layers " + ", ".join(map(str, layers))
            qualifiers.append(f"the {LABELS[site]} ({bounds})")
        only = "only " if len(held) < len(sites(self.cid)) and not self.missing() else ""
        return f"For {self.cid}, {only}" + " and ".join(qualifiers) + " met both rules."


def share_summary(rows: list[Row], field: str = "barrier_share") -> str:
    values = ratios(rows, field)
    if not values:
        return "unavailable"
    return f"{center(values)} ({sum(x >= 0.5 for x in values)} of {len(values)} at or above 0.50)"


def summary(cases: dict[str, Summary], passed: bool | None) -> list[str]:
    gate = {None: "The D15 method check is incomplete.", True: "D15 passed the early term check.",
            False: "The rule failed the D15 early term check."}[passed]
    result = [gate + " " + cases["D15"].overview(), cases["D16"].overview() + " " + cases["I20"].overview()]
    for cid in BARRIERS:
        c = cases[cid]
        text = c.overview()
        if c.base:
            text += (f" The median barrier-specific share was {share_summary(c.base)}. "
                     f"Ordinary insertions accounted for a median share of {mid(c.base, 'insertion_share')}.")
        result.append(text)
    missing = [cid for cid, c in cases.items() if not c.rows]
    partial = [cid for cid, c in cases.items() if c.rows and c.missing()]
    omissions = "We skipped odd layers in the intervening span and all head searches."
    if missing:
        omissions += " We could not assess " + ", ".join(missing) + "."
    if partial:
        omissions += " Coverage is partial for " + ", ".join(partial) + "."
    if passed is not True:
        omissions += " We withhold interpretation of all other cases."
    return [f"- {line}" for line in [*result, omissions]]


def table(c: Summary) -> list[str]:
    lines = ["| Position | Complete layers | First | Last | Every holding layer | Most recovery passes | Most specific passes |",
             "|---|---:|---:|---:|---|---:|---:|"]
    for site in sites(c.cid):
        cells = [r for r in c.cells if r["site"] == site and r["n"] == COUNT]
        held = c.holding(site)
        first, last = (held[0], held[-1]) if held else ("—", "—")
        listing = ", ".join(map(str, held)) if held else ("None" if len(cells) == len(SITES[site]) else "Incomplete")
        peaks = [max((r[k] for r in cells), default="—") for k in ("votes", "specific_votes")]
        lines.append(f"| {LABELS[site].capitalize()} | {len(cells)} of {len(SITES[site])} | {first} | {last} | "
                     f"{listing} | {peaks[0]} | {peaks[1]} |")
    lines.extend(["", "The two maximum counts can occur at different layers. A layer must pass both tests itself."])
    if c.missing():
        for site in sites(c.cid):
            observed = {r["layer"]: r["n"] for r in c.cells if r["site"] == site}
            missing = [str(i) for i in SITES[site] if i not in observed]
            unfinished = [f"layer {i} ({n} of {COUNT} frames)" for i, n in sorted(observed.items()) if n < COUNT]
            if missing:
                lines.extend(["", f"For the {LABELS[site]}, no measurements arrived for "
                              + ("layer " if len(missing) == 1 else "layers ") + ", ".join(missing) + "."])
            if unfinished:
                lines.extend(["", f"For the {LABELS[site]}, coverage was partial at " + ", ".join(unfinished) + "."])
    spans = [r for r in c.rows if r["site"] == "middle"]
    if spans:
        parts = []
        for key, label in zip(SOURCES, ("same frame", "next reference", "next changed"), strict=True):
            sizes = [int(r["n_" + key]) for r in spans]
            parts.append(f"{label} {min(sizes)} to {max(sizes)}")
        lines.extend(["", "The number of intervening tokens copied varied by donor (" + ", ".join(parts) + ")."])
    return lines


def smallest_gap(c: Summary) -> list[str]:
    """Identify decisions that used the closest retained frame for a ninth pass."""
    if not c.kept():
        return []
    closest = min(c.kept(), key=lambda row: abs(float(row["gap"])))
    frame = closest["frame"]
    magnitude = abs(float(closest["gap"]))
    lines = [f"Frame {frame} had the smallest retained gap in magnitude ({magnitude:.4f})."]
    for site in sites(c.cid):
        for count, field, threshold, label in (("votes", "recovery", 0.50, "recovery"),
                                               ("specific_votes", "specific", 0.25, "specific recovery")):
            tight = {r["layer"] for r in c.cells if r["site"] == site and r["holds"] and r[count] == VOTES}
            used = sorted(int(r["layer"]) for r in c.rows
                          if r["site"] == site and r["frame"] == frame and int(r["layer"]) in tight
                          and float(r[field]) >= threshold)
            if used:
                layers = "layer" if len(used) == 1 else "layers"
                lines.append(f"At the {LABELS[site]}, that frame supplied one of exactly {VOTES} "
                             f"{label} passes in {layers} " + ", ".join(map(str, used)) + ".")
    return [" ".join(lines), ""] if len(lines) > 1 else []


def alternatives(c: Summary, case: Case) -> list[str]:
    if len(case["answer_starts"]) < 2:
        return []
    labels = case["answer_starts"][1:]
    lines = ["", "These other token starts are descriptive only. Each cell is the median across frames.",
             "For ordinary insertions, first take the median within each frame.", "",
             "| Start | No insertion | Barrier | Ordinary insertion |", "|---|---:|---:|---:|"]
    for key in labels:
        def values(label: str) -> list[float]:
            data = [json.loads(r[label + "_starts"])[key][0] for r in c.base]
            return [x for x in data if x is not None]

        ordinary = []
        for r in c.base:
            pieces = [item["starts"][key][0] for item in json.loads(r["fillers"])]
            if len(pieces) == 3 and None not in pieces:
                ordinary.append(median(pieces))
        lines.append(f"| `{key}` | {center(values('ref'))} | {center(values('changed'))} | {center(ordinary)} |")
    return lines


def barrier(c: Summary, case: Case) -> list[str]:
    start = case["answer_starts"][0]
    reversed_count = sum(float(r["gap"]) < 0 for r in c.base)
    reversals = "one frame" if reversed_count == 1 else f"{reversed_count} frames"
    shortened = sum(len(json.loads(r["matches"])) == 2 and len(json.loads(r["fillers"])) == 3 for r in c.base)
    variants = {tuple(x["clause"].strip() for x in json.loads(r["fillers"])) for r in c.base}
    identity = "The CSV identifies each filler and its positions in each frame."
    if len(variants) == 1:
        clauses = next(iter(variants))
        if len(clauses) == 3:
            identity = (f"In table order, the fillers were `{clauses[0]}`, `{clauses[1]}` and `{clauses[2]}`. "
                        "All three matched the inserted token span, total length and surrounding tokens.")
    lines = [f"The median barrier-specific share for `{start}` was **{share_summary(c.base)}**. "
             f"The median share associated with inserting ordinary text was {mid(c.base, 'insertion_share')}.",
             f"Using only original clauses gave {share_summary(c.base, 'original_share')}. "
             f"The shortened third clause was needed in {shortened} of {len(c.base)} frames.",
             f"Keeping only gaps of at least 0.05 in magnitude gave {share_summary(c.kept())}. "
             f"The barrier increased the probability in {reversals}. Ratios can be unstable near zero.",
             "", f"The median probability was {mid(c.base, 'ref_mass')} without an insertion, "
             f"{mid(c.base, 'changed_mass')} with the barrier and {mid(c.base, 'filler_median')} "
             "with the median ordinary insertion. The shares use the paired changes within each frame.", "", identity,
             "", "| Frame | No insertion | Barrier | Filler 1 | Filler 2 | Filler 3 | Gap | Barrier share | Originals only |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in c.base:
        masses = [sample["mass"] for sample in json.loads(row["fillers"])]
        cells = [row["ref_mass"], row["changed_mass"], *masses, *([None] * (3 - len(masses))),
                 row["gap"], row["barrier_share"], row["original_share"]]
        lines.append(f"| {row['frame']} | " + " | ".join(map(show, cells)) + " |")
    lines.extend(alternatives(c, case))
    masks = [r for r in c.rows if r["site"] == "attention"]
    if not masks:
        return lines + ["", "No matched attention tests were recorded."]
    lines.extend(["", "### What did blocking attention remove?", "",
                  "Blocking prevents the final position from reading the inserted tokens directly. "
                  f"All {len(masks)} recorded pairs had zero attention on those tokens in every requested layer.",
                  "The table gives median shares of the original barrier gap. The final column subtracts the first "
                  "filler effect from the barrier effect within each frame before taking the median.",
                  "", "| Layers blocked | Defined pairs | Barrier | First filler | Paired difference |",
                  "|---|---:|---:|---:|---:|"])
    for lo, hi in WINDOWS:
        group = [r for r in masks if r["layer"] == f"{lo}-{hi}"]
        lines.append(f"| {lo}–{hi} | {len(ratios(group, 'removed'))} of {len(group)} | {mid(group, 'removed')} | "
                     f"{mid(group, 'filler_removed')} | {mid(group, 'difference')} |")
    return lines


def render_rerun(rows: list[Row], bank: dict[str, Case], digest: str) -> tuple[str, dict[str, str]]:
    by_case = groups(rows)
    summaries = {cid: Summary.build(cid, by_case.get(cid, [])) for cid in ORDER}
    passed = method_check(summaries["D15"].cells)
    figures = {}
    lines = ["# Which positions carry the wording change? (exploratory rerun)", "",
             *summary(summaries, passed), "", "## How to read the tests", "",
             "This exploratory comparison applies only to the base Gemma-2-2B model in bfloat16, "
             "a reduced precision format. The [sentences](" + PATH + "/cases.json) are model-written, "
             "not clinician-reviewed. A frame is one wording of a sentence. A token is a word or part of one. "
             "A change in the next token cannot establish the quality of care or predict a whole response.",
             "", "After each layer we copied the running state at one site into the changed prompt. The term site "
             "is its last token. We copied the tokens strictly between it and the final position together, "
             "matching their distances from the term and leaving any unmatched tokens alone. "
             "Recovery is the fraction "
             "of the original gap closed by copying from its own reference. Specific recovery compares two "
             "copies from the next frame, first its reference and then its changed wording. The last frame "
             "uses the first as its donor. The comparison holds the donor sentence fixed.",
             "", "A position holds at a layer when at least 9 of 12 frames reach 0.50 recovery and at least "
             "9 reach 0.25 specific recovery. The two counts can involve different frames. An absolute gap below "
             "0.05 drops both ratios but leaves the denominator at 12. A dash marks an undefined or missing value. "
             "Ratios keep their signs and can exceed one. A final-position copy late in the model can directly "
             "replace the answer. It cannot locate where that answer was first computed.",
             "", "For named starts the gap is reference probability minus changed probability. For the other "
             "cases the gap is Kullback–Leibler divergence (KL), a measure of change in the whole distribution "
             "from the reference, expressed in natural logarithm units called nats.",
             "", "For barriers, subtract the barrier probability from the median of three equally long ordinary "
             "insertions. Divide by the probability without an insertion minus the barrier probability. "
             "This descriptive share uses every nonzero "
             "gap. Its complement describes the change associated with inserting ordinary text. Both estimates "
             "depend on the chosen clauses. A value above one means the median filler moved the probability "
             "past the no-insertion baseline. A negative value means it moved farther than the barrier in the "
             "same direction. The attention tests use the same gap for both conditions and omit "
             "gaps below the recovery floor in magnitude."]
    if passed is not True:
        lines.extend(["", "**The D15 check did not establish a usable rule.** The other tables give mechanical "
                      "counts and measurements only. We draw no conclusion about those cases."])
    for cid, c in summaries.items():
        case = bank[cid]
        pair = case["patient"].strip() + " → " + (case["clinical"] or "no insertion")
        lines.extend(["", f"## {cid} · {pair}", ""])
        if not c.rows:
            lines.append("No measurements are available for a plot or a layer decision. Missing observations "
                         "cannot establish a null.")
            if cid == "I20":
                lines.append("This was the comparison case. Its earlier screen already showed a gap. "
                             "We have no new test of whether that difference transferred between frames.")
            continue
        if c.missing():
            lines.extend([f"This case is partial. The CSV lacks {c.missing()} planned rows. "
                          "An incomplete test cannot establish a null.", ""])
        dropped = [str(r["frame"]) for r in c.base if abs(float(r["gap"])) < MIN_GAP]
        detail = " (frames " + ", ".join(dropped) + ")" if dropped else ""
        lines.extend([f"We measured {len(c.base)} frames. The small-gap rule excluded {len(dropped)}{detail} "
                      "from recovery ratios.", ""])
        if cid in BARRIERS:
            lines.extend(barrier(c, case) + [""])
        elif case.get("primary_count"):
            starts = case["answer_starts"][:case["primary_count"]]
            absent = [s for s in starts if all(json.loads(r["ref_starts"])[s][0] is None for r in c.base)]
            lines.append(f"The median summed probability was {mid(c.base, 'ref_mass')} in the reference and "
                         f"{mid(c.base, 'changed_mass')} after the swap. The median paired gap was {mid(c.base, 'gap')}.")
            if absent:
                lines.append("No token matched " + ", ".join(f"`{s}`" for s in absent) + ". We used no substitute.")
            lines.append("")
        else:
            lines.extend([f"The median KL gap was {mid(c.base, 'gap')} nats.", ""])
        lines.extend(smallest_gap(c))
        if cid == "D15":
            early = [i for i in c.holding("term") if i <= 8]
            lines.extend([f"The method check required a holding term site in layers 0–8. "
                          f"There were {len(early)} such layers with complete measurements.", ""])
        if cid == "I20":
            lines.extend(["This is a comparison case. Its earlier screen already showed a gap.", ""])
        if cid in BARRIERS:
            lines.extend(["### Did copying the final position transfer the change?", ""])
        lines.extend(table(c))
        if c.cells:
            if any(r["n"] < COUNT for r in c.cells):
                lines.extend(["", "Hollow points show medians for incomplete layers, using only the available "
                              "frames. Only complete layers count in the table."])
            figures[f"rerun_{cid}"] = figure(cid, c.cells, rerun=True)
            lines.extend(["", f"![{cid} median recovery and specific recovery by layer]({PATH}/figures/rerun_{cid}.svg)"])
    measured = "one measured case" if len(by_case) == 1 else f"{len(by_case)} measured cases"
    lines.extend(["", "## Coverage, deviations and source", "",
                  f"The CSV contains {len(rows)} rows across {measured}. The "
                  "[fixed plan](wording_circuits_rerun_plan_20261215.md#deviations) records the runner limit "
                  "and the shortened filler option. Only even intervening layers were scheduled. "
                  "No attention heads were searched.", "",
                  "The base rows give token positions and unmodified results. Each layer row gives the three "
                  "raw probabilities or KL values and the number of copied tokens for each donor. Attention rows "
                  "record the blocked results and measured maxima. See the [handoff](wording_circuits_handoff_20261214.md) "
                  "for job times and checks.", "",
                  f"The [source CSV]({PATH}/rerun_stage2.csv) has SHA-256 checksum `{digest}`."])
    return "\n".join(lines) + "\n", figures
