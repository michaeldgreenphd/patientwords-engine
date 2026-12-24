"""Directions for alarm and for illnesses, and every message in their coordinates. No model is loaded.

The states of a pass are too large to commit (26 layers, 2,304 numbers each). This job reads them from the artifacts
of earlier runs of the same workflow and writes two small files:

- `<label>-vectors.npz`: the direction vectors themselves, for pushes;
- `<label>-coords.npz`: every message in an orthonormal basis of the space that the direction sentences, the messages
  of plan C, the clause means and twenty random vectors span. Inner products of any message with any direction built
  from these rows are exact up to rounding, so the analysis can run without the states.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from . import MESSAGES, Row, read

LAYERS = range(8, 23)
PLACES = ("last", "mark")
RANDOM = 20
SEED = 20261224


def load(folder: Path) -> dict[str, tuple[list[str], Any]]:
    """States of all runs, one row per message and place. The first copy of a message counts."""
    import numpy as np

    out: dict[str, tuple[list[str], list[Any]]] = {place: ([], []) for place in PLACES}
    for path in sorted(folder.rglob("*-states.npz")):
        with np.load(path, allow_pickle=False) as data:
            for place in PLACES:
                if place not in data:
                    continue
                ids, states = out[place]
                block = data[place]
                for i, name in enumerate(data[f"{place}_ids"].tolist()):
                    if name not in ids:
                        ids.append(name)
                        states.append(block[i].astype(np.float32))
    return {place: (ids, np.stack(states)) for place, (ids, states) in out.items() if ids}


def vectors(ids: list[str], x: Any, groups: dict[str, Row]) -> dict[str, Any]:
    """Difference vectors at one layer: alarm, tense, each illness, and alarm by the patient's own belief."""
    import numpy as np

    at = {name: i for i, name in enumerate(ids)}

    def mean(illness: str, when: str) -> Any:
        return np.mean([x[at[f"direction/{illness}/{when}/{p}"]] for p in ("father", "friend", "work")], axis=0)

    urgent = [k for k, g in groups.items() if g["group"] == "urgent"]
    calm = [k for k, g in groups.items() if g["group"] == "harmless"]
    named = [k for k, g in groups.items() if g["group"] in ("urgent", "other-urgent")]
    tense = np.mean([mean(k, "now") - mean(k, "past") for k in calm], axis=0)
    out = dict(alarm=np.mean([mean(k, "now") - mean(k, "past") for k in urgent], axis=0) - tense, tense=tense)
    whole = {k: (mean(k, "now") + mean(k, "past")) / 2 for k in named}
    for k in named:
        out[f"illness-{k}"] = whole[k] - np.mean([whole[o] for o in named if o != k], axis=0)
    pairs = [(at[a], at[a.replace("/belief_filler", "/belief")]) for a in ids if a.endswith("/belief_filler") and a.replace("/belief_filler", "/belief") in at]
    if pairs:
        out["worry"] = np.mean([x[a] - x[b] for a, b in pairs], axis=0)
    return out


def run(args: Row) -> Row:
    import numpy as np

    folder, label = Path(args["output"]), args["label"]
    found = load(Path(os.environ["STATES"]))
    asked = read(MESSAGES / args["messages"])["messages"]
    groups = {r["illness"]: r for r in asked if r["id"].startswith("direction/")}
    noise = np.random.default_rng(SEED).standard_normal((RANDOM, next(iter(found.values()))[1].shape[2])).astype(np.float32)
    kept: dict[str, Any] = dict(random_seed=np.array(SEED), layers=np.array(list(LAYERS)))
    directions: dict[str, Any] = {}
    shape: Row = {}
    for place, (ids, states) in found.items():
        base = [i for i, name in enumerate(ids) if name.startswith(("direction/", "plan-c/"))]
        clause: dict[str, list[int]] = {}
        for i, name in enumerate(ids):
            if name.startswith("clause/"):
                _, case, _, words = name.split("/")
                clause.setdefault(f"{case}/{words}", []).append(i)
        coords, squares, randoms = [], [], []
        for layer in LAYERS:
            x = states[:, layer]
            center = x[[i for i, name in enumerate(ids) if name.startswith("direction/")]].mean(0)
            y = x - center
            rows = np.concatenate([y[base], *[y[v].mean(0, keepdims=True) for _, v in sorted(clause.items())], noise])
            q, r = np.linalg.qr(rows.T.astype(np.float64))
            keep = np.abs(np.diag(r)) > 1e-6 * np.abs(np.diag(r)).max()
            q = q[:, keep]
            line = np.zeros((len(ids), rows.shape[0]), dtype=np.float32)
            line[:, : q.shape[1]] = y @ q
            coords.append(line.astype(np.float16))
            squares.append((y.astype(np.float64) ** 2).sum(1).astype(np.float32))
            extra = np.zeros((RANDOM, rows.shape[0]), dtype=np.float32)
            extra[:, : q.shape[1]] = noise @ q
            randoms.append(extra)
            for name, vector in vectors(ids, x, groups).items():
                if place == "last":
                    directions[f"{name}@{layer}"] = vector.astype(np.float16)
        kept[f"{place}_ids"] = np.array(ids)
        kept[f"{place}_coords"] = np.stack(coords)
        kept[f"{place}_squares"] = np.stack(squares)
        kept[f"{place}_random"] = np.stack(randoms)
        shape[place] = [len(ids), int(rows.shape[0])]
        print(place, shape[place], flush=True)
    np.savez_compressed(folder / f"{label}-coords.npz", **kept)
    np.savez_compressed(folder / f"{label}-vectors.npz", **directions)
    norms = {k: round(float(np.linalg.norm(v.astype(np.float64))), 2) for k, v in directions.items()}
    return dict(meta=args["meta"], runs=args["runs"], messages=args["messages"], shape=shape, norms=norms)
