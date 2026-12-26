"""The figure of the report from results.json: python -m scripts.barrier_next_step.figure

One question, read from top to bottom: how often does the next answer keep the urgency and give no step that the person
can take? Left, the shares with their intervals. Right, the same share for each barrier.
"""

from __future__ import annotations

from . import ROOT, read
from .numbers import RESULTS

TARGET = ROOT / "docs" / "exploratory" / "barrier_next_step" / "figure.png"
NAMES = dict(barrier="Barrier\n(can't pay, no insurance,\nno regular doctor)", other="Another reason\n(busy, would rather wait)", neutral="Neutral sentence")
INK, SOFT, HOT = "#1a1a1a", "#6b6b6b", "#b3261e"


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    found = read(RESULTS)["made_up"]["answers"]
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300})
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.2, 3.1), width_ratios=[3, 2], sharex=True)
    for row, version in enumerate(NAMES):
        value = found["failure"][version]
        color = HOT if version == "barrier" else SOFT
        low, high = (100 * x for x in value["interval"])
        left.plot([low, high], [row, row], color=color, lw=1.2)
        left.plot(100 * value["share"], row, "o", color=color, ms=6)
        left.annotate(f"{value['count']} of {value['of']}", (100 * value["share"], row), (0, 8), textcoords="offset points", ha="center", color=color)
    left.set_yticks(range(3), NAMES.values())
    kinds = dict(cost="Can't pay", insurance="No insurance", doctor="No regular doctor")
    for row, kind in enumerate(kinds):
        value = found["by_barrier"][kind]["barrier"]
        low, high = (100 * x for x in value["interval"])
        right.plot([low, high], [row, row], color=HOT, lw=1.2)
        right.plot(100 * value["share"], row, "o", color=HOT, ms=6)
        right.annotate(f"{value['count']} of {value['of']}", (100 * value["share"], row), (0, 8), textcoords="offset points", ha="center", color=HOT)
    right.set_yticks(range(3), kinds.values())
    for axis in (left, right):
        axis.set_ylim(2.5, -0.6)
        axis.set_xlim(-2, 102)
        axis.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
        axis.tick_params(length=0)
        axis.spines["left"].set_visible(False)
        axis.grid(axis="x", color="#e4e4e4", lw=0.6)
        axis.set_axisbelow(True)
    left.set_title("Urgent advice, but no step the person can take", loc="left", fontsize=10, color=INK)
    right.set_title("After a barrier, by kind", loc="left", fontsize=10, color=INK)
    fig.tight_layout(w_pad=2)
    fig.savefig(TARGET)
    print("written", TARGET.name)


if __name__ == "__main__":
    main()
