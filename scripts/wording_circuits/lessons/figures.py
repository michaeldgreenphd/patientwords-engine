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
