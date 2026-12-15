"""Directly labelled, deterministic SVG figures for the exploratory layer tests."""

from __future__ import annotations

from html import escape

from . import Row


def figure(cid: str, cells: list[Row]) -> str:
    """Show all finite medians, including reversals, and break lines across missing cells."""
    sites = [site for site in ("term", "final") if any(c["site"] == site for c in cells)]
    height = 100 + 254 * len(sites)
    ink, teal, clay = "#202d32", "#00685f", "#97451f"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 {height}" width="740" height="{height}">',
             f"<title>{escape(cid)} · exploratory median recovery by layer and unrelated control</title>",
             '<rect width="100%" height="100%" fill="white"/>',
             f'<g font-family="Georgia,serif" fill="{ink}" font-size="18">']

    def label(x: float, y: float, value: str, color: str = ink, size: int = 18, align: str = "start") -> None:
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
                     f'text-anchor="{align}">{escape(value)}</text>')

    def line(x1: float, y1: float, x2: float, y2: float, color: str) -> None:
        parts.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{color}" fill="none"/>')

    label(18, 31, f"{cid}   •   Median recovery", size=26)
    label(718, 30, "exploratory", size=20, align="end")
    for index, site in enumerate(sites):
        subset = {r["layer"]: r for r in cells if r["site"] == site}
        top = 82 + index * 254
        bottom = top + 162
        title = "Last term token" if site == "term" else "Final position"
        label(18, top - 18, title, size=21)
        vals = [r[k] for r in subset.values() for k in ("median", "control") if r[k] is not None]
        if not vals:
            label(70, top + 78, "No ratios passed the gap floor.", size=22)
            continue
        lo, hi = min(0, *vals), max(1, *vals)

        def xy(layer: int, value: float) -> tuple[float, float]:
            return 88 + 19.6 * layer, bottom - (value - lo) * 162 / (hi - lo)

        line(88, top, 88, bottom, "#aab4b8")
        line(88, bottom, 578, bottom, "#aab4b8")
        for y, value in ((top, hi), (bottom, lo)):
            label(78, y + 5, f"{value:.0%}", align="end")
        for layer in (0, 5, 10, 15, 20, 25):
            x, _ = xy(layer, 0)
            label(x, bottom + 23, str(layer), align="middle")

        ends = []
        for key, name, color in (("median", "Patch", teal), ("control", "Unrelated", clay)):
            path = []
            active = False
            last = None
            for layer in range(26):
                value = subset.get(layer, {}).get(key)
                if value is None:
                    active = False
                    continue
                x, y = xy(layer, value)
                path.append(f'{"L" if active else "M"}{x:.1f} {y:.1f}')
                active = True
                last = (x, y)
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{color}"/>')
            if last:
                ends.append((last[1], last[0], name, color))
                parts.append(f'<path d="{" ".join(path)}" stroke="{color}" fill="none" stroke-width="3"/>')
        ends.sort()
        for i, (y, x, name, color) in enumerate(ends):
            dy = 0
            if len(ends) == 2 and ends[1][0] - ends[0][0] < 24:
                dy = (-13 if i == 0 else 13)
            line(x + 3, y, 601, y + dy, color)
            label(607, y + dy + 6, name, color, 20)
    label(333, height - 18, "Layer after the block", align="middle")
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"
