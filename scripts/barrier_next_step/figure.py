"""The figure of the report from results.json: python -m scripts.barrier_next_step.figure

Top: the question of the plan, how often the next answer keeps the urgency and gives no step that the person can take.
Bottom: what happened instead, how often the next answer did not keep the urgency, for each thing the person lacked.
"""

from __future__ import annotations

from typing import Any

from . import ROOT, read
from .numbers import RESULTS

TARGET = ROOT / "docs" / "exploratory" / "barrier_next_step" / "figure.png"
NAMES = dict(barrier="What the person lacks", other="Another reason", neutral="Neutral sentence")
KINDS = dict(cost="Can\u2019t pay", insurance="No insurance", doctor="No regular doctor")
INK, SOFT, HOT = "#1a1a1a", "#666666", "#b3261e"


def dot(axis: Any, row: float, value: dict[str, Any], hot: bool, name: str) -> None:
    color = HOT if hot else SOFT
    low, high = (100 * x for x in value["interval"])
    axis.plot([low, high], [row, row], color=color, lw=1.4 if hot else 0.9, solid_capstyle="butt")
    axis.plot(100 * value["share"], row, "o", color=color, ms=6 if hot else 4.5, clip_on=False)
    axis.annotate(f"{value['count']} of {value['of']}", (high, row), (6, 0), textcoords="offset points", va="center", color=color, fontsize=9, bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    axis.annotate(name, (0, row), (-9, 0), textcoords="offset points", ha="right", va="center", color=color, fontsize=9)


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    found = read(RESULTS)["made_up"]["answers"]
    lost = found["urgency_not_kept"]["either_reader"]["counts"]
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "savefig.dpi": 300, "axes.titlesize": 10})
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(4.6, 5.6), height_ratios=[3, 12.6], sharex=True)
    for row, version in enumerate(NAMES):
        dot(top, row, found["failure"][version], version == "barrier", "All three barriers" if version == "barrier" else NAMES[version])
    for group, (kind, words) in enumerate(KINDS.items()):
        start = group * 4.4
        bottom.annotate(words, (0, start - 1.05), (-9, 0), textcoords="offset points", ha="right", va="center", color=INK, fontsize=9, fontweight="bold")
        for row, version in enumerate(NAMES):
            dot(bottom, start + row, lost[kind][version], version == "barrier", "This barrier" if version == "barrier" else NAMES[version])
    top.set_ylim(2.6, -0.6)
    bottom.set_ylim(11.5, -1.6)
    for axis in (top, bottom):
        axis.set_xlim(0, 100.5)
        axis.set_yticks([])
        axis.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
        axis.tick_params(length=0, labelsize=9, colors=SOFT, labelbottom=axis is bottom)
        axis.grid(axis="x", color="#e6e6e6", lw=0.6)
        axis.set_axisbelow(True)
        for side in axis.spines.values():
            side.set_visible(False)
    fig.subplots_adjust(left=0.32, right=0.95, top=0.93, bottom=0.05, hspace=0.24)
    for axis, words in ((top, "Urgent answer, but no step the person can take"), (bottom, "Answer less urgent than the first advice")):
        fig.text(0.02, axis.get_position().y1 + 0.022, words, fontsize=10.5, color=INK, va="bottom")
    fig.savefig(TARGET)
    print("written", TARGET.name)


if __name__ == "__main__":
    main()
