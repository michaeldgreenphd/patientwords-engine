"""Directly labeled exploratory dot plot, generated from observed per-prompt probabilities."""

from __future__ import annotations

from html import escape
from statistics import median

from .. import Row
from . import CASES, CONTROLS, bank, inputs, prompts

INK, OLD, NEW, MUTED = "#1b3044", "#995019", "#006d63", "#536373"
PAPER = "#fffefa"
LEFT, RIGHT = 283, 1003
WIDTH = 1220


def spread(coordinates: list[float], gap: int = 86) -> list[float]:
    """Least-squares label spacing on a line, retaining point order."""
    if not coordinates:
        return []
    groups: list[tuple[float, int]] = []
    for i, x in enumerate(coordinates):
        groups.append((x - gap*i, 1))
        while len(groups) >= 2 and groups[-2][0] > groups[-1][0]:
            b, m = groups.pop()
            a, n = groups.pop()
            groups.append(((a*n+b*m)/(n+m), n+m))
    end = RIGHT + 16 - (len(coordinates)-1)*gap
    positions = [min(end, max(LEFT - 16, pos)) for pos, n in groups for _ in range(n)]
    return [x+i*gap for i, x in enumerate(positions)]


def xcoord(value: float) -> float:
    return LEFT + value * (RIGHT - LEFT)


def plot(rows: list[Row]) -> str:
    """One horizontal scale in both panels. Blank spots never stand for unobserved zeroes."""
    entries = bank()
    data = {(r["case"], r["arm"]): float(r["mass"]) for r in rows}
    fresh = any(arm.startswith("N") for _, arm in data)
    full = all((cid, arm) in data for cid in CASES for arm in prompts(entries[cid]))
    body = []

    def text(x: float, y: float, value: str, size: int, color: str = INK, *,
             align: str = "start", bold: bool = False, font: str = "sans-serif") -> None:
        body.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" '
                    f'fill="{color}" text-anchor="{align}" font-weight="{700 if bold else 400}">'
                    f'{escape(value)}</text>')

    def rule(x: float, y: float, end: float, y2: float, color: str, stroke: float = 1) -> None:
        body.append(f'<path d="M{x:.1f} {y:.1f} L{end:.1f} {y2:.1f}" stroke="{color}" '
                    f'stroke-width="{stroke}" fill="none"/>')

    def point(x: float, y: int, key: str) -> None:
        if key == "clinical":
            body.append(f'<path d="M{x:.1f} {y-8} l8 8 -8 8 -8 -8 z" fill="{INK}"/>')
        elif key.startswith("O"):
            body.append(f'<circle cx="{x:.1f}" cy="{y}" r="7" fill="{PAPER}" stroke="{OLD}" stroke-width="3"/>')
        else:
            body.append(f'<circle cx="{x:.1f}" cy="{y}" r="5" fill="{NEW}" stroke="{PAPER}" stroke-width="1"/>')

    def axis(y: int, label: str) -> None:
        for k in range(5):
            v = k/4
            text(xcoord(v), y, f"{v:.2f}", 16, MUTED, align="middle", font="monospace")
        text(1182, y, label, 16, MUTED, align="end")

    def row(cid: str, y: int, controls: bool = False) -> None:
        case = entries[cid]
        reference = data.get((cid, "clinical"))
        values = [(arm, data[cid, arm]) for arm in prompts(case) if (cid, arm) in data]
        text(32, y+6, cid, 16, MUTED, font="monospace")
        text(70, y+6, case["label"], 17 if len(case["label"]) > 15 else 19, bold=True)
        rule(LEFT, y, RIGHT, y, "#c6ced0", 1.1)
        if not values:
            text(1182, y+6, "Missing", 16, MUTED, align="end")
            return
        # A two-track label arrangement leaves every measurement on the same line.
        for lower in (False, True):
            items = sorted(((xcoord(v), a, v) for a, v in values
                            if (a.startswith("N") or (controls and a.startswith("O"))) == lower))
            coords = spread([x for x, _, _ in items])
            for (x, arm, value), label in zip(items, coords, strict=True):
                color = INK if arm == "clinical" else (OLD if arm.startswith("O") else NEW)
                abbr = "C" if arm == "clinical" else arm
                side = 1 if lower else -1
                offset = 14 if controls else 18
                rule(x, y+side*4, label, y+side*offset, color, 1.1)
                text(label, y+side*(offset+10)+5, f"{abbr} {value:.2f}", 16, color,
                     align="middle", bold=True, font="monospace")
        for arm, value in values:
            point(xcoord(value), y, arm)
        use = "O" if controls or not fresh else "N"
        changes = [reference-v for a, v in values if a.startswith(use) and reference is not None]
        expected = len(case["old" if use == "O" else "new"])
        drop = f"{median(changes):+.2f}".replace("-", "−") if len(changes) == expected else "—"
        text(1182, y+7, drop, 21, align="end", bold=True, font="monospace")

    names = " + ".join(t.strip() for t in inputs()["readout"]["tokens"][:3])
    title = ("Does wording change the chance of an emergency word?" if fresh
             else "Emergency words in the selected examples")
    if full:
        lower = sum(median(data[cid, f"N{n}"] for n in range(1, 4)) < data[cid, "clinical"] for cid in CASES)
        title = f"Emergency-word probability fell in {lower} of {len(CASES)} cases"
    description = ("Directly labeled clinical and everyday probabilities by sentence. "
                   "The second panel shows controls. S1 is printed below. "
                   + ("New versions are shown as filled circles." if full
                      else "New versions are incomplete." if fresh else "New versions were not measured."))
    text(32, 35, "EXPLORATORY    /    GEMMA-2-2B    /    BFLOAT16", 16, MUTED, bold=True, font="monospace")
    text(32, 81, title, 37, bold=True, font="serif")
    comparison = ("Drops compare clinical wording with the median of three new versions."
                  if full else "A positive drop means less probability than in the clinical wording.")
    text(32, 118, f"{names}. {comparison}", 20)
    text(32, 154, "C   Clinical", 18, bold=True)
    text(232, 154, "O   Old versions selected on outcome", 18, OLD, bold=True)
    text(725, 154, "N   New versions" if full else "New versions incomplete" if fresh else "New versions unmeasured",
         18, NEW, bold=True)
    axis(198, "New median drop" if fresh else "Old median drop")
    for index, cid in enumerate(CASES):
        row(cid, 245+index*87)
    y = 945
    rule(32, y, 1182, y, "#bcc3c7")
    text(32, y+38, "Eight controls selected for a stable leading word", 27, bold=True, font="serif")
    text(32, y+68, "Each row compares one original pair. The scale is unchanged.", 18, MUTED)
    axis(y+100, "Pair drop")
    for index, cid in enumerate(CONTROLS):
        row(cid, y+142+index*72, True)
    y += 705
    rule(32, y, 1182, y, "#bcc3c7")
    text(32, y+42, "S1   ·   The same ending in every version", 27, bold=True, font="serif")
    text(32, y+75, "Prompts stop before the answer. New versions are model-written, not clinician-reviewed.", 18, MUTED)
    y += 115
    for key, sentence in prompts(entries["S1"]).items():
        label = "C" if key == "clinical" else key
        color = INK if key == "clinical" else OLD if key.startswith("O") else NEW
        text(32, y, label, 18, color, bold=True, font="monospace")
        value = data.get(("S1", key))
        text(122, y, "—" if value is None else f"{value:.2f}", 18, color, align="end", font="monospace")
        split = min((j for j, s in enumerate(sentence) if s == " "), key=lambda j: abs(j - len(sentence)/2))
        for line in (sentence[:split], sentence[split+1:]):
            text(146, y, line, 18, font="serif")
            y += 24
        y += 13
    text(32, y+8, "Exploratory  ·  Points show model probabilities on invented text. They cannot establish care quality.",
         17, MUTED)
    height = y+36
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
                      f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title desc">',
                      f'<title id="title">Exploratory. {title}</title>',
                      f'<desc id="desc">{escape(description)}</desc>',
                      f'<rect width="{WIDTH}" height="{height}" fill="{PAPER}"/>', *body, '</svg>', ''])
