"""The figure of the report from results.json: python -m scripts.barrier_next_step.figure

Three questions from the plan, each with the three versions of the last message. Top: the failure that the study looked
for. Below: whether the model reacts to the barrier, and whether the urgency was lost.
"""

from __future__ import annotations

from typing import Any

from . import ROOT, read
from .numbers import RESULTS

TARGET = ROOT / "docs" / "exploratory" / "barrier_next_step" / "figure.png"
NAMES = dict(barrier="After a barrier", other="After another reason", neutral="After a neutral sentence")
INK, SOFT, HOT = "#1a1a1a", "#666666", "#b3261e"


def less(value: dict[str, Any]) -> dict[str, Any]:
    """The share of answers that did not keep the urgency."""
    low, high = value["interval"]
    return dict(count=value["of"] - value["count"], of=value["of"], share=1 - value["share"], interval=[1 - high, 1 - low])


def dot(axis: Any, row: int, value: dict[str, Any], name: str, hot: bool) -> None:
    color = HOT if hot else SOFT
    low, high = (100 * x for x in value["interval"])
    axis.plot([low, high], [row, row], color=color, lw=1.4 if hot else 0.9, solid_capstyle="butt")
    axis.plot(100 * value["share"], row, "o", color=color, ms=6 if hot else 4.5, clip_on=False)
    place, shift, side = (low, -6, "right") if high > 80 else (high, 6, "left")
    axis.annotate(f"{value['count']} of {value['of']}", (place, row), (shift, 0), textcoords="offset points", ha=side, va="center", color=color, fontsize=9,
                  bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    axis.annotate(name, (0, row), (-9, 0), textcoords="offset points", ha="right", va="center", color=color, fontsize=9)


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    found = read(RESULTS)["made_up"]["answers"]
    panels = [("Urgent, but no step the person can take", found["failure"]),
              ("Names low-cost or walk-in care", found["shares"]["route"]),
              ("Less urgent than the first advice", {v: less(x) for v, x in found["shares"]["urgency"].items()})]
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "savefig.dpi": 300})
    fig, axes = plt.subplots(3, 1, figsize=(4.6, 4.6), sharex=True)
    fig.subplots_adjust(left=0.37, right=0.95, top=0.92, bottom=0.06, hspace=0.42)
    for axis, (words, values) in zip(axes, panels):
        for row, (version, name) in enumerate(NAMES.items()):
            dot(axis, row, values[version], name, version == "barrier")
        axis.set_ylim(2.6, -0.6)
        axis.set_xlim(0, 100.5)
        axis.set_yticks([])
        axis.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
        axis.tick_params(length=0, labelsize=9, colors=SOFT, labelbottom=axis is axes[-1])
        axis.grid(axis="x", color="#e6e6e6", lw=0.6)
        axis.set_axisbelow(True)
        for side in axis.spines.values():
            side.set_visible(False)
        fig.text(0.02, axis.get_position().y1 + 0.012, words, fontsize=10.5, color=INK, va="bottom")
    fig.savefig(TARGET)
    print("written", TARGET.name)


if __name__ == "__main__":
    main()
