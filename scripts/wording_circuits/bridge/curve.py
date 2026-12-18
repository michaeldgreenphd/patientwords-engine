"""The exploratory size curve shows every pair and the mean, with no smoothing."""

from __future__ import annotations

import math

from .. import Row
from ..followups.figures import GRAY, RUST, TEAL, dot, line, svg, text


def plot(result: Row) -> str:
    fits = result["curve"]
    title = "How much of the original gap closed?"
    means = [f["mean_closed"] for f in fits]
    if any(m is None for m in means):
        return svg(title, "No eligible pairs.", 145, [text(18, 78, "No gaps reached the ratio floor.")])
    values = [[p["closed"] for p in pairs] for pairs in zip(*(f["pairs"] for f in fits), strict=True)
              if pairs[0]["closed"] is not None]
    low = min(0, math.floor(10 * min(map(min, values))) / 10)
    high = max(.6, math.ceil(10 * max(map(max, values))) / 10)
    xs = [84 + 76 * (f["k"] - 1) for f in fits]

    def y(v: float) -> float:
        return 300 - 213 * (v - low) / (high - low)

    def path(series: list[float], color: str, width: int) -> str:
        points = " ".join(f"{a},{y(b):.1f}" for a, b in zip(xs, series, strict=True))
        return f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="{width}"/>'

    body = [text(18, 57, f"The thin lines follow {len(values)} pairs that share four clinical references.", GRAY, 17),
            line(72, y(0), 630), line(72, y(.5), 630, RUST, 1),
            text(641, y(.5)+6, "Half the gap", RUST), text(64, y(0)+6, "0%", GRAY, 16, "end"), text(64, y(.5)+6, "50%", RUST, 16, "end")]
    if low < 0:
        body.append(text(64, y(low)+6, f"−{-100*low:.0f}%", GRAY, 16, "end"))
    if high > .6:
        body.append(text(64, y(high)+6, f"{100*high:.0f}%", GRAY, 16, "end"))
    body.extend(path(series, "#b7c5cb", 2) for series in values)
    body.append(path(means, TEAL, 4))
    for x, fit, mean in zip(xs, fits, means, strict=True):
        body.extend([dot(x, y(mean), TEAL), text(x, 331, str(fit["k"]), anchor="middle")])
    body.append(text(350, 360, "Number of directions", GRAY, 18, "middle"))
    body.append(text(641, y(means[-1])+6, f"Mean {100*means[-1]:.1f}%", TEAL))
    alt = "Mean fraction of the gap closed. " + " ".join(
        f"At size {fit['k']} the mean was {100*v:.1f}%." for fit, v in zip(fits, means, strict=True))
    return svg(title, alt, 396, body)
