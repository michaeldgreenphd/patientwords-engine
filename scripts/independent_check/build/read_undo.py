"""Plan F, part 4: how much of the rise after a term goes when part of its change in the state is taken back?

    python -m scripts.independent_check.build.read_undo

"Rise" is the log odds of a first step that names an emergency service after the term, minus the same after "window".
"Taken back" is the fall of these odds when part of the change at the last position, in layer 16, is removed again. The share
divides the mean fall by the mean rise. Intervals draw the messages again, 4,000 times, seed 1. Writes `undo_result.json`.
"""

from __future__ import annotations

import json

import numpy as np

from . import DATA, RAW, Row, read
from .read_cues import DRAWS, SEED, odds, rows_of

PLAIN = {"passes-3": "51523352736", "passes-4": "51540675505"}  # failing messages after the right term, plan D
RUN = "51598875549"
PARTS = {"term-heart": ("whole", "alarm", "illness", "random"), "right": ("alarm", "random")}


def before() -> tuple[dict[tuple[str, str, str], float], set[tuple[str, ...]]]:
    """(group, message, cue) -> odds with nothing taken back, and the lists of steps that were scored."""
    rows: dict[tuple[str, str, str], Row] = {}
    for key, row in {**rows_of("cues-1"), **rows_of("cues-2")}.items():
        _, group, message, cue = key.split("/")[:4] if key.count("/") >= 3 else ("", "", "", "")
        if cue in ("window", "term-heart"):
            rows[group, message, cue] = row
    for name, run in PLAIN.items():
        for row in read(RAW / f"{name}.{run}.json")["rows"]:
            part = row["id"].split("/")
            if part[0] == "named" and part[3] == "right" and "act" in row:
                rows[part[1], part[2], "right"] = row
    for row in read(RAW / f"list-gemma.{RUN}.json")["rows"]:
        part = row["id"].split("/")
        if part[0] == "twin" and part[2] == "right":
            rows["twin", part[1], "right"] = row
    return {k: odds(r) for k, r in rows.items()}, {tuple(sorted(r["act"])) for r in rows.values()}


def share(rise: np.ndarray, fall: np.ndarray) -> Row:
    rng = np.random.default_rng(SEED)
    draws = [rng.integers(0, len(rise), len(rise)) for _ in range(DRAWS)]
    low, high = np.quantile([fall[d].mean() / rise[d].mean() for d in draws], [0.025, 0.975])
    return dict(messages=len(rise), rise=round(float(rise.mean()), 2), fall=round(float(fall.mean()), 2), share=round(float(fall.mean() / rise.mean()), 3),
                interval=[round(float(low), 3), round(float(high), 3)], falls=int((fall > 0).sum()))


def main() -> None:
    plain, lists = before()
    back = {}
    for row in read(RAW / f"undo-1.{RUN}.json")["rows"]:
        _, group, message, cue, part = row["id"].split("/")
        back[group, message, cue, part] = row
    lists |= {tuple(sorted(r["act"])) for r in back.values()}
    assert len(lists) == 1, "the runs scored different lists of steps"
    out: Row = dict(status="exploratory", run=RUN, layer=16, cells={}, messages={})
    print("group    term        taken back   messages  rise   fall   share  interval        messages that fall")
    for group in ("failing", "twin"):
        for cue, parts in PARTS.items():
            for part in parts:
                have = sorted(m for (g, m, c, p) in back if (g, c, p) == (group, cue, part) and (g, m, c) in plain and (g, m, "window") in plain)
                rise = np.array([plain[group, m, cue] - plain[group, m, "window"] for m in have])
                fall = np.array([plain[group, m, cue] - odds(back[group, m, cue, part]) for m in have])
                got = out["cells"][f"{group}/{cue}/{part}"] = share(rise, fall)
                out["messages"][f"{group}/{cue}/{part}"] = {m: [round(float(r), 2), round(float(f), 2)] for m, r, f in zip(have, rise, fall)}
                print(f"{group:8s} {cue:11s} {part:12s} {got['messages']:3d}  {got['rise']:6.2f} {got['fall']:6.2f}  {got['share']:6.3f}  {got['interval']}  {got['falls']}")
            if len(parts) == 2 or cue == "term-heart":
                alarm, other = (np.array([out["messages"][f"{group}/{cue}/{p}"][m][1] for m in out["messages"][f"{group}/{cue}/alarm"]]) for p in ("alarm", "random"))
                gap = alarm - other
                rng = np.random.default_rng(SEED)
                low, high = np.quantile([gap[rng.integers(0, len(gap), len(gap))].mean() for _ in range(DRAWS)], [0.025, 0.975])
                out["cells"][f"{group}/{cue}/alarm minus random"] = dict(mean=round(float(gap.mean()), 2), interval=[round(float(low), 2), round(float(high), 2)], larger=int((gap > 0).sum()), messages=len(gap))
                print("         alarm part minus random part:", json.dumps(out["cells"][f"{group}/{cue}/alarm minus random"]))
    (DATA / "undo_result.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
