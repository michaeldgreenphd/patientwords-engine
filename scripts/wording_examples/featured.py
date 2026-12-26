"""Pick the learned features that a card may name, and prepare them for two blind readers.

    python -m scripts.wording_examples.featured pick     -> feature_wanted.json, feature_picks.json
    python -m scripts.wording_examples.featured cards FOLDER   -> one file for the readers, without example names

Two kinds are picked per example and wording, by rule and before any label is read:

term   sparse autoencoder features at the last piece of the term that are active for this
       wording and at no term position of the other one (from the internal run)
push   transcoder features with the largest push on the answer in the attribution graph
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

import numpy as np

from . import DATA, RAW, Row, read, write
from .examples import load

SIDES = ("medical", "everyday")
PER_TERM, PER_GRAPH = 6, 6
MIDDLE = range(6, 21)
SETS = dict(term="{}-gemmascope-res-16k", push="{}-gemmascope-transcoder-16k")
SEED = 20261223


def active(name: str, side: str) -> set[tuple[int, int]]:
    """Every (layer, feature) that is active at any word of the sentence, not only the ones in the graph."""
    with np.load(RAW / f"graph-{name}-{side}-active.npz") as z:
        return {(int(a), int(c)) for a, _, c in z["features"]}


def pushes(name: str, graphs: Row) -> list[Row]:
    out = []
    for side in SIDES:
        if side not in graphs:
            continue
        other = SIDES[1 - SIDES.index(side)]
        there = active(name, other) if other in graphs else set()
        rows = sorted(graphs[side]["features"], key=lambda r: -abs(r[5]))[:PER_GRAPH]
        for layer, at, number, value, direct, total in rows:
            out.append(dict(kind="push", side=side, layer=layer + 1, feature=number, piece=graphs[side]["pieces"][at], position=at, activation=value,
                            direct=direct, total=total, toward="care word" if total > 0 else "other word", only_here=(layer, number) not in there))
    return out


def terms(found: Row) -> list[Row]:
    """Features that only one wording switches on, in the middle layers that the grid also uses.

    Activations grow with depth, so they are ranked by their share of the strongest activation at the same place and layer."""
    out = []
    for side in SIDES:
        rows = [(share, value, layer + 1, number) for layer, picks in enumerate(found["only"][side]) if layer + 1 in MIDDLE for number, value, share in picks]
        out += [dict(kind="term", side=side, layer=layer, feature=number, activation=value, share_of_strongest=share, only_here=True)
                for share, value, layer, number in sorted(rows, reverse=True)[:PER_TERM]]
    return out


def pick() -> None:
    data = read(DATA / "results.json")
    picks: Row = {}
    wanted: dict[str, set[int]] = {}
    for e in load():
        name = e["id"]
        rows = (pushes(name, data["graphs"][name]) if data["graphs"].get(name) else []) + (
            terms(data["inside"][name]["features"]["term"]) if data["inside"].get(name) and data["inside"][name].get("features") else [])
        for r in rows:
            r["set"] = SETS[r["kind"]].format(r["layer"] - 1)
            wanted.setdefault(r["set"], set()).add(r["feature"])
        picks[name] = rows
    write(DATA / "feature_picks.json", dict(status="exploratory", rule=__doc__.strip().splitlines()[0], picks=picks))
    write(DATA / "feature_wanted.json", {k: sorted(v) for k, v in sorted(wanted.items())})
    print(sum(map(len, picks.values())), "picks,", sum(map(len, wanted.values())), "distinct features")


def cards(folder: Path) -> None:
    """Every feature once, in random order, with its public description and texts and with no word on where it was found."""
    known = read(DATA / "feature_labels.json")["features"]
    names = sorted(known)
    random.Random(SEED).shuffle(names)
    folder.mkdir(parents=True, exist_ok=True)
    write(DATA / "reading" / "features-key.json", dict(status="exploratory", seed=SEED, key=dict(enumerate(names, 1))))
    write(folder / "features.json", [dict(n=i, descriptions=known[k]["descriptions"], texts=[t["text"] for t in known[k]["texts"]]) for i, k in enumerate(names, 1)])
    print(len(names), "features for the readers")


if __name__ == "__main__":
    if sys.argv[1] == "pick":
        pick()
    else:
        cards(Path(sys.argv[2]))
