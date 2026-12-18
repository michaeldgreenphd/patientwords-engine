"""Directly labelled exploratory figures, generated from the archived probabilities."""

from __future__ import annotations

from html import escape
from statistics import median

from .. import Row

INK = "#192836"
GRAY = "#435868"
TEAL = "#006b67"
RUST = "#9d4723"


def text(x: float, y: float, words: str, color: str = INK, size: int = 18, anchor: str = "start") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(words)}</text>')


def line(x: float, y: float, end: float, color: str = "#a7b6bb", width: int = 2) -> str:
    return f'<path d="M{x:.1f},{y:.1f} H{end:.1f}" stroke="{color}" stroke-width="{width}"/>'


def dot(x: float, y: float, color: str) -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}"/>'


def svg(title: str, alt: str, height: int, body: list[str]) -> str:
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {height}" width="820" height="{height}" '
        'role="img" aria-labelledby="title desc">',
        f'<title id="title">Exploratory · {escape(title)}</title>',
        f'<desc id="desc">{escape(alt)}</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<g font-family="Georgia, DejaVu Serif, serif">',
        text(18, 29, title, size=22), *body,
        text(803, height - 10, "Exploratory  ·  Gemma 2 2B  ·  bfloat16", GRAY, 14, "end"),
        '</g>', '</svg>', ''])


def points(x: float) -> str:
    return f"{x*100:+.1f}".replace("-", "−")


def stability(result: Row) -> str:
    fits = result["fits"]
    values = [f[k] for f in fits for k in ("test_mean", "control_mean")]
    lo, hi = min(0, *values), max(0, *values)

    def x(v: float) -> float:
        return 260 + 295 * (v - lo) / max(0.01, hi-lo)

    body = [text(800, 60, "Difference", GRAY, 17, "end")]
    for i, r in enumerate(fits):
        y = 84 + i*35
        name = r["fit"].replace("omit-", "Omit ").replace("full", "All four")
        a, b = x(r["control_mean"]), x(r["test_mean"])
        left, right = sorted([(a, "Controls " + points(r["control_mean"]), RUST),
                              (b, "Test " + points(r["test_mean"]), TEAL)])
        body.extend([text(18, y+6, name), line(a, y, b), dot(a, y, RUST), dot(b, y, TEAL),
                     text(left[0]-12, y+6, left[1], left[2], 17, "end"),
                     text(right[0]+12, y+6, right[1], right[2], 17),
                     text(800, y+6, points(r["contrast"]), INK, 18, "end")])
    alt = "Each fit compares the rise on 12 everyday test versions with the rise on 8 everyday controls."
    return svg("Mean rise in group probability, in percentage points", alt, 262,
               [text(18, 57, "Everyday prompts    ·    8 controls and 12 test versions", GRAY, 17), *body])


def midpoint(result: Row) -> str:
    everyday = result["everyday_mean"]
    clinical = everyday + result["before"]
    pairs = [("Clinical (4)", clinical, clinical - result["clinical_fall"]),
             ("Everyday (12)", everyday, everyday + result["everyday_rise"]),
             ("Gap (12 pairs)", result["before"], result["after"])]
    bounds = [v for _, a, b in pairs for v in (a, b)]
    lo, hi = min(0, *bounds), max(1, *bounds)
    body = []
    for i, (name, a, b) in enumerate(pairs):
        y = 70 + i * 48
        before, after = (330 + 340*(v-lo)/(hi-lo) for v in (a, b))
        left, right = sorted([(before, f"Before {a*100:.1f}", GRAY), (after, f"After {b*100:.1f}", TEAL)])
        body.extend([text(18, y+6, name), line(before, y, after),
                     dot(before, y, GRAY), dot(after, y, TEAL),
                     text(left[0]-12, y+6, left[1], left[2], 18, "end"),
                     text(right[0]+12, y+6, right[1], right[2])])
    return svg("Resetting the wording component  ·  mean points out of 100",
               "The clinical and everyday readings are averaged separately. Their difference is the gap.",
               211, body)


def rebuild(r: Row) -> str:
    """Show the median and full range of each scored quantity, as a share of the original."""
    a, b = r["step_a"], r["step_b"]
    rows = [
        ("Matching copy", "≥50%", [d["recovery"] for d in a["details"]], a["recovered"]),
        ("Other donor pair", "≥25%", [d["specific"] for d in a["details"]], a["specific"]),
    ]
    if b:
        rows.extend([
            ("State difference kept", "≥50%", [d["retained"] for d in b["details"]], b["kept"]),
            ("Change in output gap", "≤25%", [abs((d["after"]-d["before"])/d["before"])
                                         for d in b["details"] if d["before"]], b["close"]),
        ])
    values = [v for _, _, nums, _ in rows for v in nums if v is not None]
    lo, hi = min(0, *values), max(1, *values)

    def x(v: float) -> float:
        return 420 + 230*(v-lo)/(hi-lo)

    def pct(v: float) -> str:
        return f"{v*100:.1f}%".replace("-", "−")

    body = [text(302, 63, "Rule", GRAY, 17, "end"), text(535, 63, "Lowest to highest", GRAY, 17, "middle"),
            text(802, 63, "Median", GRAY, 17, "end")]
    for i, (label, rule, nums, count) in enumerate(rows):
        y = 91 + 37*i
        valid = [n for n in nums if n is not None]
        body.extend([text(18, y+6, label), text(302, y+6, rule, GRAY, 17, "end")])
        if valid:
            left, right, med = min(valid), max(valid), median(valid)
            color = TEAL if count >= 9 else RUST
            body.extend([line(x(left), y, x(right), color), dot(x(med), y, color),
                         text(x(left)-10, y+6, pct(left), GRAY, 16, "end"),
                         text(x(right)+10, y+6, pct(right), GRAY, 16),
                         text(802, y+6, pct(med), color, 18, "end")])
        else:
            body.append(text(535, y+6, "No usable ratios", GRAY, 17, "middle"))
    return svg("What rebuilding preserved  ·  12 test pairs",
               "Lines show ranges. Dots show medians. Each rule needs at least nine of twelve pairs.",
               97 + 37*len(rows), body)
