"""Directly labelled, deterministic SVG figures for the exploratory layer tests."""

from __future__ import annotations

from html import escape
from math import ceil, copysign, log10

from . import COUNT, Row


def scale(value: float) -> float:
    """Keep fractions linear through complete recovery and compress only the distant tails."""
    if abs(value) <= 1:
        return value
    return copysign(1 + 0.65 * log10(abs(value)), value)


def ticks(values: list[float]) -> list[float]:
    """Cover all medians. Outside the central interval, label every factor of ten."""
    negative = ceil(log10(max(1, -min(values))))
    positive = ceil(log10(max(1, max(values))))
    return ([-10**i for i in range(negative, 0, -1)]
            + [-1, -0.5, 0, 0.5, 1] + [10**i for i in range(1, positive + 1)])


def rerun_ticks(values: list[float]) -> list[float]:
    """Use one linear range for a case, with room for reversals and overshoots."""
    lo, hi = min([-0.25, *values]), max([1.25, *values])
    step = 0.25 if hi - lo <= 1.5 else 0.5
    return [i * step for i in range(-ceil(-lo / step), ceil(hi / step) + 1)]


def figure(cid: str, cells: list[Row], *, rerun: bool = False) -> str:
    """Show all finite medians, including reversals, and break lines across missing cells."""
    order = ("term", "middle", "final") if rerun else ("term", "final")
    sites = [site for site in order if any(c["site"] == site for c in cells)]
    comparison = "specific recovery" if rerun else "unrelated control"
    series = (("median", "Same frame" if rerun else "Patch", "#006859"),
              ("specific", "Specific", "#a14221") if rerun else ("control", "Unrelated", "#a14221"))
    values = [c[k] for c in cells for k, _, _ in series if c[k] is not None]
    linear = rerun and all(abs(x) <= 2 for x in values)
    axis_values = rerun_ticks(values) if linear else []
    transform = float if linear else scale
    note = ("All panels use the same linear scale." if linear else
            "Outside the range from minus to plus one hundred percent, the vertical scale is logarithmic.")
    partial = rerun and any(c.get("n", COUNT) < COUNT for c in cells)
    height = 104 + 300 * len(sites) + (24 if partial else 0)
    ink = "#1e3037"
    axis = "#95a4a5"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {height}" width="840" height="{height}">',
             f"<title>{escape(cid)} · exploratory median recovery by layer and {comparison}</title>",
             f"<desc>Negative recovery widens the original gap. {note}</desc>",
             '<rect width="100%" height="100%" fill="white"/>',
             f'<g font-family="Georgia,serif" fill="{ink}" font-size="18">']

    def label(x: float, y: float, value: str, color: str = ink, size: int = 18, align: str = "start") -> None:
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
                     f'text-anchor="{align}">{escape(value)}</text>')

    def line(x1: float, y1: float, x2: float, y2: float, color: str) -> None:
        parts.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{color}" fill="none"/>')

    label(20, 31, f"{cid}   ·   Median recovery by layer", size=27)
    label(818, 31, "exploratory", size=20, align="end")
    for index, site in enumerate(sites):
        subset = {r["layer"]: r for r in cells if r["site"] == site}
        top = 88 + index * 300
        bottom = top + 213
        title = {"term": "Last token of the term", "final": "Final position",
                 "middle": "Between the term and the final position · even layers only"}[site]
        label(20, top - 24, title, size=21)
        vals = [r[k] for r in subset.values() for k, _, _ in series if r[k] is not None]
        if not vals:
            label(110, top + 85, "No ratios passed the gap floor.", size=22)
            continue
        marks = axis_values or ticks(vals)
        lo, hi = transform(marks[0]), transform(marks[-1])

        def xy(layer: int, value: float) -> tuple[float, float]:
            return 113 + 21 * layer, bottom - (transform(value) - lo) * (bottom - top) / (hi - lo)

        line(106, top, 106, bottom, axis)
        for value in marks:
            _, y = xy(0, value)
            line(100, y, 106, y, axis)
            label(93, y + 5, f"{value:,.0%}", align="end")
        for layer in (0, 5, 10, 15, 20, 25):
            x, _ = xy(layer, 0)
            line(x, bottom + 4, x, bottom + 9, axis)
            label(x, bottom + 29, str(layer), align="middle")
        label(660, bottom + 29, "Layer", size=18)

        ends = []
        for key, name, color in series:
            path = []
            active = False
            last = None
            dots = []
            for layer in range(0, 26, 2 if site == "middle" else 1):
                value = subset.get(layer, {}).get(key)
                if value is None:
                    active = False
                    continue
                x, y = xy(layer, value)
                n = subset[layer].get("n", COUNT)
                if rerun and n < COUNT:
                    active = False
                    dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="white" stroke="{color}" '
                                f'stroke-width="2.4"><title>{name} · layer {layer} · {value:.0%} · '
                                f'{n} of {COUNT} frames</title></circle>')
                    if last is None:
                        last = (x, y)
                    continue
                path.append(f'{"L" if active else "M"}{x:.1f} {y:.1f}')
                active = True
                last = (x, y)
                dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.9" fill="{color}">'
                            f'<title>{name} · layer {layer} · {value:.0%}</title></circle>')
            if last:
                ends.append((last[1], last[0], name, color))
                dash = ' stroke-dasharray="7 4"' if key != "median" else ""
                parts.append(f'<path d="{" ".join(path)}" stroke="{color}" fill="none" '
                             f'stroke-width="3" stroke-linejoin="round"{dash}/>')
                parts.extend(dots)
        ends.sort()
        for i, (y, x, name, color) in enumerate(ends):
            dy = 0
            if len(ends) == 2 and ends[1][0] - ends[0][0] < 25:
                dy = -14 if i == 0 else 14
            line(x + 4, y, 663, y + dy, color)
            label(670, y + dy + 6, name, color, 21)
    note = ("A negative specific value favors the donor with the changed wording." if rerun
            else "Negative values mean the patch widened the gap.")
    if partial:
        label(20, height - 54, f"Hollow points have fewer than {COUNT} frames and cannot establish a holding layer.")
    label(20, height - 30, note, size=18)
    footer = ("Counts across frames determine which layers hold. The lines show medians." if linear
              else "Beyond ±100%, every tick marks a tenfold change.")
    label(20, height - 8, footer, size=18)
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"
