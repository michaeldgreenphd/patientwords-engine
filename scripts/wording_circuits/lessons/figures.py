"""Small exploratory comparisons with labels attached to the observations."""

from __future__ import annotations

import json
from html import escape

from ..emergency import load
from ..emergency.figure import INK, MUTED, NEW, OLD, PAPER


class Figure:
    def __init__(self, title: str, description: str, height: int, width: int = 1080):
        self.elements = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">Exploratory · {escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            f'<rect width="100%" height="100%" fill="{PAPER}"/>',
        ]
        self.text(25, 43, title, 32, bold=True)
        self.text(width - 25, 40, "exploratory", 20, MUTED, align="end", mono=True)

    def text(self, x: float, y: float, label: str, size: int = 23, color: str = INK,
             align: str = "start", bold: bool = False, mono: bool = False) -> None:
        font = "monospace" if mono else "serif"
        self.elements.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" text-anchor="{align}" '
                             f'font-family="{font}" font-size="{size}" font-weight="{700 if bold else 400}">'
                             f'{escape(label)}</text>')

    def line(self, x: float, y: float, end: float, y2: float, color: str = MUTED, width: float = 1) -> None:
        self.elements.append(f'<path d="M{x:.2f} {y:.2f}L{end:.2f} {y2:.2f}" stroke="{color}" '
                             f'fill="none" stroke-width="{width}"/>')

    def point(self, x: float, y: float, color: str = NEW, size: float = 6, hollow: bool = False) -> None:
        self.elements.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size}" fill="{PAPER if hollow else color}" '
                             f'stroke="{color}" stroke-width="2"/>')

    def svg(self) -> str:
        return "\n".join([*self.elements, "</svg>", ""])


def last_words() -> str:
    """The last three recorded layers and the independently computed final prediction."""
    lens = {(r["case"], r["arm"], int(r["layer"])): r for r in load("stage2_lens")}
    end = {(r["case"], r["arm"]): r for r in load("stage1")}
    layers = sorted({i for _, _, i in lens})[-3:]
    f = Figure("A late tie can change the recorded winner",
               "First two tokens at each layer and at the output. Within a cell the upper word led.", 566)
    f.text(25, 82, "Gemma · First and second choices, with probabilities. A tie refers to the saved precision.", 23)
    columns = [268, 501, 734, 960]
    for x, label in zip(columns, [*(f"Layer {i}" for i in layers), "CPU output"], strict=True):
        f.text(x, 130, label, 23, MUTED, "middle", bold=True)
    for j, key in enumerate((("S4", "clinical"), ("S4", "N2"), ("C4", "clinical"), ("C4", "O1"))):
        y = 175 + 93*j
        f.text(25, y, key[0], 25, INK, bold=True)
        f.text(25, y+29, key[1], 21, MUTED, mono=True)
        choices = [json.loads(lens[(*key, layer)]["choices"])[:2] for layer in layers]
        choices.append([v[1:] for v in json.loads(end[key]["top5"])[:2]])
        for x, pair in zip(columns, choices, strict=True):
            tied = pair[0][1] == pair[1][1]
            for i, (word, value) in enumerate(pair):
                color = OLD if tied else (NEW if i == 0 else MUTED)
                f.text(x, y+29*i, f"{word.strip()} {value:.3f}", 19, color, "middle", i == 0, True)
            if tied:
                f.text(x, y+51, "tie", 18, OLD, "middle")
    f.text(25, 548, "Two examples only. The layer estimates and final probabilities came from separate runs.", 20, MUTED)
    return f.svg()


def reply_counts(pairs: dict) -> str:
    """Net counts alone conceal movements in opposite directions."""
    from .behavior import select, transitions

    f = Figure("Did the request to restate change the answer?", "The literal rule counts explicit directions. "
               "The count on the left is without the instruction, the next count is with it.", 531)
    f.text(25, 85, "Gemma-2-2B-it · Replies that matched the phrase rule", 24, MUTED)
    for x, label in ((290, "Plain"), (502, "Restate"), (762, "Gained"), (962, "Lost")):
        f.text(x, 140, label, 24, INK, "middle", bold=True)
    for i, (control, clinical) in enumerate(((False, False), (False, True), (True, False), (True, True))):
        y = 192 + i*72
        group = select(pairs, control, clinical)
        result = transitions(group)
        tag = "C1–C8" if control else "S1–S8"
        arm = "clinical" if clinical else "everyday"
        f.text(25, y, f"{tag} {arm}", 22)
        for x, key in ((290, "first"), (502, "second")):
            value = result[key]
            f.text(x, y, f"{value}/{result['n']}", 26, INK, "middle", mono=True)
            if result["n"]:
                f.line(x-75, y+14, x+75, y+14)
                if value:
                    f.line(x-75, y+14, x-75+150*value/result["n"], y+14, INK, 6)
        f.text(762, y, str(result["up"]), 28, NEW, "middle", True, True)
        f.text(962, y, str(result["down"]), 28, OLD, "middle", True, True)
    examples = ((220, "S2", "N2"), (630, "C6", "O1"))
    if any((cid, arm) in pairs for _, cid, arm in examples):
        f.text(25, 465, "Full replies", 23, INK, bold=True)
    for x, cid, arm in examples:
        if (cid, arm) not in pairs:
            continue
        before, after = pairs[cid, arm]
        tone = NEW if after["score"] == "yes" else OLD
        f.text(x, 465, f"{cid} {arm} · {before['score']} → {after['score']}", 24, tone, mono=True)
    f.text(25, 507, "A gain adds a match. A loss removes one. The rule does not grade the advice.", 21, MUTED)
    return f.svg()


def blocked() -> str:
    from ..records import read_csv
    from ..rules import groups
    from .causal import typical

    rows = [r for r in read_csv("rerun_stage2") if r["site"] == "attention"]
    labels = groups(rows, "layer")
    word = next(iter(json.loads(rows[0]["masked_starts"]))).strip()
    f = Figure(f"Does blocking the added words restore ‘{word}’?",
               "Median share restored beyond blocking an equally long ordinary clause. Negative values mean less "
               "was restored than for that ordinary insertion.", 524)
    f.text(25, 80, "Gemma-2-2B · Share of the original probability gap, after subtracting the filler change", 21, MUTED)
    f.text(25, 130, "Layers blocked", 22, MUTED, bold=True)
    f.text(330, 130, "Zero", 21, MUTED, "middle")
    f.line(330, 145, 330, 452)
    for j, (span, block) in enumerate(labels.items()):
        y = 186 + 78*j
        f.text(25, y, span.replace("-", "–"), 25, mono=True)
        for cid, b in groups(block).items():
            value = float(typical(b, "difference"))
            color = NEW if cid == "B2" else OLD
            center = y - 19 if cid == "B2" else y + 10
            x = 330 + 1450*value
            f.line(330, center, x, center, color, 3)
            f.point(x, center, color, 5)
            f.text(x + (15 if value >= 0 else -15), center + 7, f"{cid} {value:+.3f}", 22, color,
                   "start" if value >= 0 else "end", mono=True)
    totals = [f"{cid} {sum(bool(r['difference']) for r in v)}/{len(v)}"
              for cid, v in groups(next(iter(labels.values()))).items()]
    f.text(25, 497, "Usable frames in each window · " + " and ".join(totals) + ". The windows can interact.", 21, MUTED)
    return f.svg()


def trace(f: Figure, layers: list[int], values: list[float], base: int, label: str, color: str,
          marks: list[bool] | None = None, scale: int = 110, denominator: int = 1) -> None:
    """One directly named series. Keep every panel on the same zero-to-full scale."""
    f.text(25, base - scale/2 + 9, label, 24, color, bold=True)
    f.text(226, base-scale+7, str(denominator), 18, MUTED, "end", mono=True)
    f.text(226, base+6, "0", 18, MUTED, "end", mono=True)
    f.line(241, base-scale, 241, base)
    previous = None
    for j, (layer, value) in enumerate(zip(layers, values, strict=True)):
        x = 258 + 665 * (layer - layers[0]) / (layers[-1] - layers[0])
        y = base - scale*value/denominator
        if previous is not None:
            f.line(*previous, x, y, color, 2)
        f.point(x, y, color, 5, hollow=marks is not None and not marks[j])
        previous = x, y
    text = str(int(values[-1])) if denominator > 1 else f"{values[-1]:.3f}"
    f.text(1045, base - scale/2 + 9, text, 23, color, "end", True, True)


def axis(f: Figure, layers: list[int], y: int) -> None:
    f.text(25, y, "Layer", 22, MUTED)
    for v in layers:
        if v % 5 == 0 or v in (layers[0], layers[-1]):
            x = 258 + 665 * (v - layers[0]) / (layers[-1] - layers[0])
            f.text(x, y, str(v), 21, MUTED, "middle", mono=True)


def predictions(rows: list) -> str:
    from . import decoding

    stats = decoding.curve(rows)
    layers = sorted(stats)
    sample = [r for r in rows if int(r["layer"]) == layers[-1]]
    cases = ", ".join(dict.fromkeys(r["case"] for r in sample))
    words = [r["leader"].strip() for r in sample if r["case"] == "S2" and r["arm"] in ("clinical", "N1")]
    f = Figure("What can a classifier read at the last position?",
               "Balanced accuracy, from zero to one, on test sentences. Filled circles in the first two rows "
               "meet all comparisons. The bottom row uses an arbitrary label for each sentence.", 636)
    f.text(25, 87, f"Gemma · {len(sample)} prompts from {cases}", 23, MUTED)
    f.text(25, 123, "Balanced accuracy · Filled points on the first two lines pass every comparison.", 22)
    f.text(1045, 123, "Final", 20, MUTED, "end", mono=True)
    for j, (task, label, color) in enumerate((("wording", "Wording", NEW), ("output", "Answer", INK),
                                              ("arbitrary", "Arbitrary", OLD))):
        values = [stats[i][task]["balanced"] for i in layers]
        marks = [stats[i][task].get("meets", False) for i in layers]
        trace(f, layers, values, 266 + j*137, label, color, marks, scale=103)
    axis(f, layers, 578)
    f.text(25, 617, f"S2 · The leading word changed from ‘{words[0]}’ to ‘{words[1]}’ on N1. "
           "Only the answer task uses that word.", 21, MUTED)
    return f.svg()


def exchanges(rows: list, rules: bool) -> str:
    """Keep the last-layer direct copy visible and separate from the earlier tests."""
    from . import exchange, mediation, split

    stats = mediation.grid(rows)
    layers = sorted(stats)
    chosen, _ = exchange.choose(rows)
    example = mediation.showcase(rows, chosen)
    source, target, copy = (example["forward_" + name + "_word"].strip("`") for name in ("source", "target", "same"))
    n = stats[chosen]["test"][0]["n"]
    if rules:
        title = "Which rule predicts the answer after a copy?"
        description = ("Count of matching group predictions in both directions. The final row uses the "
                       "actual donor answer. The proposed program needs to beat the two earlier rivals.")
        lines = [("Proposal", "matches", INK), ("No change", "retained", OLD),
                 ("Always in", "always", OLD), ("Donor answer", "donor", NEW)]
        series = [(label, color, [stats[i]["gate"][key] for i in layers]) for label, key, color in lines]
        top = n * 2
        detail = f"{n} pairs each way · Agreements on answer group out of {top}"
    else:
        title = "How often does a single copy close the gap?"
        description = ("Forward uses the clinical source. Reverse uses the everyday source. Each count uses "
                       "all planned versions, including small gaps. Solid dots reach the required count.")
        series = [(label, color, [stats[i]["test"][direction][metric] for i in layers]) for
                  label, direction, metric, color in (("Forward", 0, "recovered", INK),
                                                      ("Paired", 0, "specific", NEW),
                                                      ("Reverse", 1, "recovered", INK),
                                                      ("Paired", 1, "specific", NEW))]
        top = n
        detail = "Counts out of " + str(top) + " · Solid dots reach the required count for that row"
    f = Figure(title, description, 722)
    f.text(25, 85, "Gemma · " + ", ".join(split("test")) + " · " + detail, 21, MUTED)
    f.text(25, 123, "Each layer is a separate test. The last layer copies a finished answer.", 22)
    f.text(1045, 123, "Final", 20, MUTED, "end", mono=True)
    for j, (label, color, values) in enumerate(series):
        marks = None if rules else [v >= 9 for v in values]
        trace(f, layers, values, 248 + j*121, label, color, marks, scale=90, denominator=top)
    axis(f, layers, 657)
    f.text(25, 701, f"S2 N1 · Layer {chosen} · Clinical donor ‘{source}’ · Everyday recipient ‘{target}’ "
           f"· After copy ‘{copy}’", 21, MUTED)
    return f.svg()


def shifts(rows: list) -> str:
    """Each bar uses the full probability scale and gives the actual leading token."""
    from ..emergency import CONTROLS

    sample = [r for r in rows if r["strength"] == "1" and r["arm"] != "clinical"]
    layer = sample[0]["layer"]
    f = Figure(f"Layer {layer} · What changes at strength one?",
               "Everyday versions and stable controls. Each bar is the probability of the group. "
               "The displayed token led over the entire vocabulary.", 246 + 50 * len(sample))
    f.text(25, 87, "Gemma · Leading word and combined group probability, on a scale from zero to one", 22, MUTED)
    columns = ((168, "base", "Unchanged", INK), (478, "add", "Fitted direction", NEW),
               (788, "random", "Random direction", OLD))
    for x, _, label, color in columns:
        f.text(x, 134, label, 24, color, bold=True)
    offset = 0
    for j, r in enumerate(sample):
        if r["case"] in CONTROLS and not offset:
            offset = 44
            f.text(25, 174+j*50, "Stable controls", 23, MUTED, bold=True)
        y = 180+j*50+offset
        f.text(25, y, f"{r['case']} {r['arm']}", 22, mono=True)
        for x, name, _, color in columns:
            word = r[f"{name}_leader"].strip()
            mass = float(r[f"{name}_mass"])
            f.text(x, y, word, 22, color, mono=True)
            f.text(x+248, y, f"{mass:.3f}", 22, color, "end", mono=True)
            f.line(x, y+11, x+248, y+11)
            f.line(x, y+11, x+248*mass, y+11, color, 5)
    f.text(25, 224+50*len(sample), "All rows show the same setting. See the table for ties and clinical versions.",
           21, MUTED)
    return f.svg()


def pathways() -> str:
    """Separate the observed text effect from an unmeasured explanation and later outcomes."""
    from ..records import read_csv
    from .causal import barriers

    values = barriers()
    first = next(r for r in read_csv("rerun_stage2") if r["site"] == "base" and r["case"] == "B2")
    word = next(iter(json.loads(first["ref_starts"]))).strip()
    before, after = values["B2_ref_mass"], values["B2_changed_mass"]
    span = values["B2_tested"]
    f = Figure("What changed between the text and the answer?",
               f"B2, frame {first['frame']}. The probability of {word} fell from {before} to {after}. "
               "The experiment changed the text. Nobody measured a judgment of urgency or the quality of advice.", 603)
    f.text(25, 85, f"Gemma · B2, frame {first['frame']} · One case, illustration only", 23, MUTED)

    def arrow(x: int, y: int, end: int, y2: int, label: str, color: str) -> None:
        dash = ' stroke-dasharray="9,7"' if label == "Untested" else ""
        f.elements.append(f'<path d="M{x} {y} L{end} {y2}" stroke="{color}" stroke-width="3" fill="none"{dash}/>')
        dx, dy = end-x, y2-y
        scale = 15/(dx*dx + dy*dy)**0.5
        a, b = dx*scale, dy*scale
        f.elements.append(f'<path d="M{end} {y2} l{-a+b/2:.2f} {-b-a/2:.2f} '
                          f'l{-b:.2f} {a:.2f}Z" fill="{color}"/>')
        offset = -19 if y == y2 else (47 if label == "Untested" else -36)
        f.text((x+end)/2, (y+y2)/2 + offset, label, 22, color, "middle", bold=True)

    def node(x: int, y: int, label: str, note: str) -> None:
        f.text(x, y, label, 25, INK, "middle", bold=True)
        f.text(x, y+33, note, 21, MUTED, "middle")

    node(129, 215, "Added detail", "Distance from care")
    node(540, 141, "Token sequence", f"{first['ref_length']} to {first['changed_length']} pieces of text")
    node(540, 292, "Inferred urgency", "No independent rating")
    node(939, 215, f"Chance of ‘{word}’", f"{before} to {after}")
    arrow(236, 205, 404, 148, "Measured", NEW)
    arrow(676, 148, 814, 205, "Measured", NEW)
    arrow(236, 249, 404, 299, "Untested", MUTED)
    arrow(676, 299, 814, 249, "Untested", MUTED)
    node(153, 403, "Copy at final token", f"Layers {span}, one at a time")
    arrow(325, 411, 738, 411, "Paired test failed", OLD)
    node(899, 403, "Both recovery tests", f"{values['B2_held']}/{values['B2_tested_n']} layers passed")
    node(129, 537, "Leading word", "One prediction")
    node(540, 537, "Quality of advice", "A separate judgment")
    node(939, 537, "Patient outcome", "No observations")
    arrow(242, 545, 408, 545, "Untested", MUTED)
    arrow(672, 545, 819, 545, "Untested", MUTED)
    return f.svg()


def reconstructed(rows: list[dict]) -> str:
    """Give example leaders and the amount of variation retained in each group."""
    from ..emergency import CASES, CONTROLS
    from .comparisons import index
    from .scope import summarize

    values = index(rows)
    layer = rows[0]["layer"]
    f = Figure("What survives reconstruction?",
               "Leading words and group probabilities on S2 and C4 at the last prompt position. "
               "The lower rows compare the fit on all selected prompts and controls.", 724)
    f.text(25, 86, f"Gemma · Layer {layer} · Leading word and combined group probability", 24, MUTED)
    columns = ((209, "base", "Original", INK), (535, "rebuilt", "Rebuilt", NEW))
    f.text(25, 143, "Prompt", 24, bold=True)
    for x, _, label, color in columns:
        f.text(x, 143, label, 24, color, bold=True)
    f.text(1040, 143, "Change", 24, INK, "end", bold=True)
    for j, k in enumerate((("S2", "clinical"), ("S2", "N1"), ("C4", "clinical"), ("C4", "O1"))):
        r = values[k]
        y = 191 + j * 58
        f.text(25, y, " ".join(k), 22, mono=True)
        for x, mark, _, color in columns:
            leader = r[f"{mark}_leader"].strip()
            p = float(r[f"{mark}_mass"])
            f.text(x, y, leader, 23, color, mono=True)
            f.text(x+249, y, f"{p:.3f}", 23, color, "end", mono=True)
            f.line(x, y+13, x+249, y+13)
            f.line(x, y+13, x+249*p, y+13, color, 5)
        delta = float(r["rebuilt_mass"]) - float(r["base_mass"])
        f.text(1040, y, f"{delta:+.3f}", 23, INK, "end", mono=True)
    f.text(25, 445, "What changed across all prompts?", 26, bold=True)
    for x, title in ((425, "Fraction explained"), (740, "Same group"), (1040, "Median movement")):
        f.text(x, 497, title, 22, MUTED, "end", bold=True)
    for i, (label, pool) in enumerate((("Selected", CASES), ("Controls", CONTROLS))):
        metrics = summarize(rows, pool)
        y = 543 + i * 48
        fraction = metrics["fraction"]
        f.text(25, y, label, 24, bold=True)
        f.text(425, y, "undefined" if fraction is None else f"{fraction:.3f}", 24, INK, "end", mono=True)
        f.text(740, y, f"{metrics['unchanged']}/{metrics['n']}", 24, INK, "end", mono=True)
        f.text(1040, y, f"{metrics['drift']:.4f}", 24, INK, "end", mono=True)
    f.text(25, 650, "The fraction compares reconstruction with using the mean state for every prompt.", 21, MUTED)
    f.text(25, 688, "Movement is the absolute change in group probability. The leading word can change too.", 21, MUTED)
    return f.svg()
