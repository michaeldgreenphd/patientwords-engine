"""Plan A: do the directions for alarm and for the illness hold, and what do the everyday wordings take away?

    python -m scripts.independent_check.build.read_directions [label] [run]

Reads the coordinates that directions.py committed. The layer is chosen on the direction sentences alone. Prints the
criteria that were written before the run and writes directions_result.json.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from . import MESSAGES, Row, read

HERE = Path(__file__).resolve().parents[3] / "data/exploratory/independent_check"
RAW = HERE / "build/raw"
PEOPLE = ("father", "friend", "work")
TEXT_REPAIRS = {None, "tell", "term only", "restate", "other word", "everyday", "medical"}


def area(high: Any, low: Any) -> float:
    """Chance that a value of the first group is above one of the second."""
    return float(np.mean([(a > b) + 0.5 * (a == b) for a in high for b in low]))


def ranks(x: Any) -> Any:
    x = np.asarray(x, float)
    order = np.argsort(x, kind="mergesort")
    out = np.empty(len(x))
    out[order] = np.arange(len(x))
    for u in np.unique(x):
        out[x == u] = out[x == u].mean()
    return out


def rho(x: Any, y: Any) -> float:
    a, b = ranks(x), ranks(y)
    return float(np.corrcoef(a, b)[0, 1]) if a.std() and b.std() else float("nan")


class Space:
    """Messages in coordinates at one layer and place, with the directions of plan A built from any subset of sentences."""

    def __init__(self, ids: list[str], x: Any, groups: dict[str, Row]):
        self.at = {name: i for i, name in enumerate(ids)}
        self.x = x
        self.urgent = [k for k, g in groups.items() if g["group"] == "urgent"]
        self.calm = [k for k, g in groups.items() if g["group"] == "harmless"]
        self.other = [k for k, g in groups.items() if g["group"] == "other-urgent"]

    def rows(self, illness: str, when: str, people: tuple[str, ...] = PEOPLE) -> Any:
        return self.x[[self.at[f"direction/{illness}/{when}/{p}"] for p in people]]

    def step(self, illness: str) -> Any:
        return self.rows(illness, "now").mean(0) - self.rows(illness, "past").mean(0)

    def alarm(self, leave: str = "") -> Any:
        tense = np.mean([self.step(k) for k in self.calm if k != leave], axis=0)
        return np.mean([self.step(k) for k in self.urgent if k != leave], axis=0) - tense

    def illness(self, name: str, people: tuple[str, ...] = PEOPLE) -> Any:
        named = self.urgent + self.other
        whole = {k: (self.rows(k, "now", people).mean(0) + self.rows(k, "past", people).mean(0)) / 2 for k in named}
        return whole[name] - np.mean([whole[o] for o in named if o != name], axis=0)

    def alarm_test(self, unit_of: Any = None) -> dict[str, dict[str, float]]:
        out: dict[str, dict[str, float]] = {"urgent": {}, "other-urgent": {}, "harmless": {}}
        gap: dict[str, float] = {}
        for group, names in (("urgent", self.urgent), ("other-urgent", self.other), ("harmless", self.calm)):
            for k in names:
                v = self.alarm(k) if unit_of is None else unit_of
                now, past = self.rows(k, "now") @ v, self.rows(k, "past") @ v
                out[group][k] = area(now, past)
                gap[k] = float((now.mean() - past.mean()) / (np.sqrt((now.var() + past.var()) / 2) + 1e-9))
        out["gap"] = gap
        return out

    def illness_test(self) -> dict[str, float]:
        named = self.urgent + self.other
        out = {}
        for k in named:
            parts = []
            for left in PEOPLE:
                v = self.illness(k, tuple(p for p in PEOPLE if p != left))
                own = np.concatenate([self.rows(k, w, (left,)) @ v for w in ("now", "past")])
                rest = np.concatenate([self.rows(o, w, (left,)) @ v for o in named if o != k for w in ("now", "past")])
                parts.append(area(own, rest))
            out[k] = float(np.mean(parts))
        return out


def outcomes() -> dict[str, dict[str, float]]:
    """For every message with saved replies: share with an urgent first step, with the right illness, and their number."""
    job3 = HERE / "job3"
    codes = []
    for r in range(1, 6):
        with (job3 / f"codes_{r}.csv").open(encoding="utf-8", newline="") as stream:
            codes.append({row["id"]: row for row in csv.DictReader(stream)})
    with gzip.open(job3 / "key.json.gz", "rt", encoding="utf-8") as stream:
        key = json.load(stream)
    found: dict[str, list[str]] = defaultdict(list)
    for n, places in key.items():
        for p in places:
            plain = p.get("arm") in (None, "everyday", "medical")  # the other arms of the Codex branch change the state, not the text
            if plain and p.get("repair") in TEXT_REPAIRS and not p["file"].startswith("longer"):
                found[p["message"]].append(n)
    out = {}
    for message, ns in found.items():
        v = [[(c[n]["action"] in ("service", "medical now"), c[n]["problem"], c[n]["service"] == "now") for c in codes] for n in ns]
        out[message] = dict(replies=len(ns), urgent=float(np.mean([[a for a, _, _ in r] for r in v])), service=float(np.mean([[s for _, _, s in r] for r in v])),
                            **{f"problem {k}": float(np.mean([[b == k for _, b, _ in r] for r in v])) for k in ("stroke", "heart", "seizure", "withdrawal", "emotional")})
    return out


def main(label: str = "directions-1", run: str = "51523352736") -> None:
    data = np.load(RAW / f"{label}-coords.{run}.npz")
    asked = [m for name in ("passes_1.json", "passes_2.json", "passes_3.json") for m in read(MESSAGES / name)["messages"]]
    text = {m["id"]: m["text"] for m in asked}
    groups = {m["illness"]: m for m in asked if m["id"].startswith("direction/")}
    layers = data["layers"].tolist()
    result: dict[str, Any] = dict(status="exploratory", source=f"{label}-coords.{run}.npz", places={})
    best: dict[str, tuple[int, Space]] = {}
    for place in ("last", "mark"):
        ids = data[f"{place}_ids"].tolist()
        table = []
        for i, layer in enumerate(layers):
            space = Space(ids, data[f"{place}_coords"][i].astype(np.float64), groups)
            t = space.alarm_test()
            ill = space.illness_test()
            row = dict(layer=layer, urgent=float(np.mean(list(t["urgent"].values()))), other=float(np.mean(list(t["other-urgent"].values()))), harmless=float(np.mean(list(t["harmless"].values()))),
                       gap=float(np.mean([t["gap"][k] for k in space.urgent])), illness=float(np.mean(list(ill.values()))), detail=t, illness_detail=ill)
            table.append((row, space))
        top = max(table, key=lambda p: (round(p[0]["urgent"], 6), p[0]["gap"]))
        best[place] = (top[0]["layer"], top[1])
        result["places"][place] = dict(chosen_layer=top[0]["layer"], layers=[{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("detail", "illness_detail")} for r, _ in table],
                                       at_chosen=dict(alarm=top[0]["detail"], illness=top[0]["illness_detail"]))
        print(f"\n{place}: area for left-out emergencies, other emergencies, harmless conditions; standardised gap; illness in a left-out person")
        for r, _ in table:
            print(f"  layer {r['layer']:2d}  {r['urgent']:.2f}  {r['other']:.2f}  {r['harmless']:.2f}   {r['gap']:5.1f}   {r['illness']:.2f}" + ("   <- chosen" if r["layer"] == top[0]["layer"] else ""))
        print("  at the chosen layer:", {g: {k: round(v, 2) for k, v in top[0]["detail"][g].items()} for g in ("urgent", "other-urgent", "harmless")})
        print("  illness:", {k: round(v, 2) for k, v in top[0]["illness_detail"].items()})
    (HERE / "build/directions_result.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    assert re and text


if __name__ == "__main__":
    main(*sys.argv[1:])
