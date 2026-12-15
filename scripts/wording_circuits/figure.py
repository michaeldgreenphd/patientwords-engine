"""Directly labelled, deterministic SVG figures for the exploratory layer tests."""

from __future__ import annotations

from html import escape
from math import ceil, copysign, log10

from . import Row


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


def figure(cid: str, cells: list[Row]) -> str:
    """Show all finite medians, including reversals, and break lines across missing cells."""
    sites = [site for site in ("term", "final") if any(c["site"] == site for c in cells)]
    height = 104 + 300 * len(sites)
    ink, teal, clay = "#1e3037", "#006859", "#a14221"
    axis = "#95a4a5"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {height}" width="840" height="{height}">',
             f"<title>{escape(cid)} · exploratory median recovery by layer and unrelated control</title>",
             "<desc>Negative recovery widens the original gap. Outside the range from minus to plus "
             "one hundred percent, the vertical scale is logarithmic.</desc>",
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
        title = "Last token of the term" if site == "term" else "Final position"
        label(20, top - 24, title, size=21)
        vals = [r[k] for r in subset.values() for k in ("median", "control") if r[k] is not None]
        if not vals:
            label(110, top + 85, "No ratios passed the gap floor.", size=22)
            continue
        marks = ticks(vals)
        lo, hi = scale(marks[0]), scale(marks[-1])

        def xy(layer: int, value: float) -> tuple[float, float]:
            return 113 + 21 * layer, bottom - (scale(value) - lo) * (bottom - top) / (hi - lo)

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
        for key, name, color in (("median", "Patch", teal), ("control", "Unrelated", clay)):
            path = []
            active = False
            last = None
            dots = []
            for layer in range(26):
                value = subset.get(layer, {}).get(key)
                if value is None:
                    active = False
                    continue
                x, y = xy(layer, value)
                path.append(f'{"L" if active else "M"}{x:.1f} {y:.1f}')
                active = True
                last = (x, y)
                dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.9" fill="{color}">'
                            f'<title>{name} · layer {layer} · {value:.0%}</title></circle>')
            if last:
                ends.append((last[1], last[0], name, color))
                dash = ' stroke-dasharray="7 4"' if key == "control" else ""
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
    label(20, height - 30, "Negative values mean the patch widened the gap.", size=18)
    label(20, height - 8, "Beyond ±100%, every tick marks a tenfold change.", size=18)
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"
