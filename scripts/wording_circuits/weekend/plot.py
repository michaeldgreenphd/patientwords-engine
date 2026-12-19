"""Directly labelled exploratory counts on the same scale for the two groups."""

from __future__ import annotations

from html import escape

from .. import Row
from ..followups import LAYER
from ..followups.figures import GRAY, INK, RUST, TEAL
from . import design, dose

W, H = 1230, 468
BOTTOM = 367


def text(x: float, y: float, value: str, color: str = INK, size: int = 21,
         anchor: str = "start", *, digits: bool = False) -> str:
    font = "monospace" if digits else "Georgia, serif"
    return (f'<text x="{x:g}" y="{y:g}" fill="{color}" font-family="{font}" '
            f'font-size="{size}" text-anchor="{anchor}">{escape(value)}</text>')


def segment(x: float, y: float, u: float, v: float, color: str = "#98a6ad") -> str:
    return f'<path d="M{x:g} {y:g} L{u:g} {v:g}" stroke="{color}" stroke-width="1.4" fill="none"/>'


def label_positions(a: float, b: float) -> list[float]:
    """Keep both names readable even when the last counts agree."""
    if abs(a - b) >= 34:
        return [a, b]
    middle = max(118, min(BOTTOM - 9, (a + b) / 2))
    delta = 18 if a <= b else -18
    return [middle - delta, middle + delta]


def chart(result: Row) -> str:
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
             'role="img" aria-labelledby="title desc">',
             '<title id="title">Exploratory · First advice matches by push strength</title>',
             '<desc id="desc">Greedy layer 17 counts for everyday wording and controls. Solid dots mark the fitted '
             'direction. Open circles mark the random comparison. The table gives the exact counts.</desc>',
             f'<rect width="{W}" height="{H}" fill="white"/>']
    data = {(r["variant"], r["strength"]): r["by_group"] for r in result["curve"] if r["layer"] == LAYER}
    for index, group in enumerate(dose.GROUPS):
        x0 = 61 + 611 * index
        heading = ("Held-out everyday wording · 12", "Control questions · 16")[index]
        parts.extend([text(x0 - 30, 41, heading, size=29), text(x0 - 30, 78, "Matches", GRAY, 22)])
        xs = [x0 + 14 + (s - 0.5) * 144 for s in design.STRENGTHS]
        parts.extend([segment(x0, 95, x0, BOTTOM), segment(x0, BOTTOM, xs[-1] + 6, BOTTOM)])
        for tick in range(0, 17, 4):
            y = BOTTOM - 17 * tick
            parts.extend([segment(x0 - 5, y, x0, y), text(x0 - 10, y + 7, str(tick), GRAY, 19, "end", digits=True)])
        for x, s in zip(xs, design.STRENGTHS, strict=True):
            parts.extend([segment(x, BOTTOM, x, BOTTOM + 6), text(x, BOTTOM + 32, f"{s:g}", GRAY, 20,
                                                                  "middle", digits=True)])
        parts.append(text(x0 + 190, 444, "Push strength", GRAY, 22, "middle"))
        curves = [[BOTTOM - 17 * data[v, s][group]["matches"] for s in design.STRENGTHS] for v in dose.VARIANTS]
        ends = label_positions(curves[0][-1], curves[1][-1])
        for i, name in enumerate(("Fitted", "Random")):
            color = (TEAL, RUST)[i]
            coords = " ".join(f"{x:g},{y:g}" for x, y in zip(xs, curves[i], strict=True))
            dash = ' stroke-dasharray="8 6"' if i else ""
            parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3.2"{dash}/>')
            last = curves[i][-1]
            count = (BOTTOM - last) // 17
            parts.extend([segment(xs[-1] + 10, last, xs[-1] + 27, ends[i], color),
                          text(xs[-1] + 33, ends[i] + 8, f"{name} {count}", color, 23)])
        for i in (1, 0):
            for x, y in zip(xs, curves[i], strict=True):
                style = f'stroke="{RUST}" stroke-width="3" fill="white" r="8"' if i else f'fill="{TEAL}" r="5"'
                parts.append(f'<circle cx="{x:g}" cy="{y:g}" {style}/>')
    return "\n".join(parts + ["</svg>", ""])


def barriers(analysis: Row, names: dict[str, str]) -> str:
    """Put the nine preplanned sampled changes and their paired intervals on one axis."""
    from math import ceil

    from .items import CONDITIONS

    specs = [("clinical", "Clinical", RUST), ("everyday", "Everyday", TEAL),
             ("interaction", "Difference", INK)]
    values = [(clause, title, color, analysis["contrasts"][clause][key])
              for clause in CONDITIONS for key, title, color in specs]
    largest = max((abs(v) for *_, r in values if r["ci"] for v in [r["mean"], *r["ci"]]), default=0)
    step = max(5, ceil(largest * 10 - 1e-10) * 5)
    axis = 665
    width, height = 1170, 589
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
             f'width="{width}" height="{height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Exploratory · Gemma sampled match rates with each barrier versus its filler</title>',
             '<desc id="desc">Estimates in percentage points. Bars show 95% intervals from resampling situations. '
             'The third row for each barrier subtracts the clinical change from the everyday change.</desc>',
             f'<rect width="{width}" height="{height}" fill="white"/>',
             text(23, 41, "Change in early matches with each barrier", size=30),
             text(width - 25, 41, "Percentage points · 95% intervals", GRAY, 23, "end"),
             text(23, 88, "Barrier", GRAY), text(252, 88, "Wording", GRAY),
             text(1112, 88, "Change", GRAY, 21, "end"),
             segment(axis - 274, 102, axis + 274, 102), segment(axis, 102, axis, 501)]
    for tick in range(-2, 3):
        x = axis + tick * 137
        parts.extend([segment(x, 97, x, 102),
                      text(x, 88, f"{step * tick:+d}" if tick else "0", GRAY, 19, "middle", digits=True)])
    for index, (clause, title, color, record) in enumerate(values):
        y = 132 + 42 * index + 12 * (index // 3)
        if index % 3 == 0:
            parts.append(text(23, y + 8, names[clause], size=24))
        parts.append(text(252, y + 8, title, color, 22))
        if not record["ci"]:
            parts.append(text(1112, y + 8, "Missing", GRAY, 20, "end"))
            continue
        t, lo, hi = [axis + x * 100 / step * 137 for x in (record["mean"], *record["ci"])]
        value = 100 * record["mean"]
        parts.extend([f'<path d="M{lo:g} {y} H{hi:g}" stroke="{color}" stroke-width="3.5" stroke-linecap="round"/>',
                      f'<circle cx="{t:g}" cy="{y}" fill="{color}" r="7"/>',
                      text(1112, y + 8, f"{value:+.1f}" if abs(value) >= 0.05 else "0.0",
                           color, 22, "end", digits=True)])
    caption = "Each wording compares the barrier with its own filler. Negative values mean fewer matches."
    parts.extend([text(23, 538, caption, GRAY, 21),
                  text(23, 570, "The difference is the everyday change minus the clinical change.", GRAY, 21)])
    return "\n".join(parts + ["</svg>", ""])
