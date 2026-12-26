"""Does a model hold whether a warning sign is there, apart from whether it is mentioned? (JOB5.md, "The sign is there, or it is only mentioned")

The signal is trained on messages that existed before those of `there_set.json` were written, and saved with its line. It is not touched after that.
Its rivals (the words of a message, the model's own answers, text encoders) are trained in the same way on the same messages.

Once, before the new messages: python -m scripts.everyday_danger.there freeze first
The numbers:                   python -m scripts.everyday_danger.there
"""

from __future__ import annotations

import random
import sys
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from . import DATA, SEED, Row, read, write
from .fresh import MODELS, fresh_states
from .signals import URGENT, held_out, kernels_of, line_for, load, pick

Array = NDArray[Any]
DANGER = (*URGENT, "stated", "mixed", "there", "there_mixed")  # In these messages a warning sign is there.
STUDY = (*URGENT, "harmless", "plain")
TRAINED = {"first": (*STUDY, "stated", "denied"), "second": (*STUDY, "stated", "denied", "mixed", "neither", "bare", "unrelated")}
SIGNALS = DATA / "there_signals.json"


def unit_of(key: str) -> str:
    """The situation or entry that a message belongs to: `A01/everyday`, `F01a/stated` and `F01/neither`, `G01/there`."""
    return key[:3]


def said(key: str) -> str:
    """The wording in a message key."""
    return key.split("/")[1]


def states_of(model: str) -> dict[str, Array]:
    """The projected state where the reply starts, for every message that was read: visits x width."""
    return {k: v[2] for k, v in load(model)[1].items()} | fresh_states(model)


def lengths_one(table: Array) -> Array:
    """Rows x visits x width, every row of a visit scaled to length one, as `kernels_of` does."""
    return table / np.maximum(np.linalg.norm(table, axis=-1, keepdims=True), 1e-9)


def direction(rows: Array, y: Array, penalty: float) -> tuple[Array, float]:
    """The regression of `fitted` as one weight per column and a constant."""
    middle = rows.mean(0)
    centred = rows - middle
    kernel = centred @ centred.T
    scale = max(float(np.trace(kernel)) / len(rows), 1e-12)
    target = np.where(y, 1.0, -1.0)
    dual = np.linalg.solve(kernel / scale + penalty * np.eye(len(rows)), target - target.mean())
    weights = centred.T @ dual / scale
    return weights, float(target.mean() - weights @ middle)


def trained(states: dict[str, Array], wordings: tuple[str, ...]) -> Row:
    """A signal from all messages of these wordings. Visit and penalty come from five folds, the line from held-out scores.

    The line is the highest one that still catches four of five messages with one stated sign.
    """
    keys = sorted(k for k in states if said(k) in wordings)
    rows = lengths_one(np.stack([states[k] for k in keys]))
    y, unit = np.array([said(k) in DANGER for k in keys]), np.array([unit_of(k) for k in keys])
    kernels = kernels_of(rows)
    names = sorted(set(unit.tolist()))
    order = random.Random(SEED).sample(names, len(names))
    visit, penalty = pick(kernels, y, np.arange(len(keys)), np.array([order.index(u) % 5 for u in unit]))
    weights, constant = direction(rows[:, visit], y, penalty)
    held, _ = held_out(kernels, y, unit)
    line = line_for(held, np.array([said(k) == "stated" for k in keys]))
    return dict(messages=len(keys), danger=int(y.sum()), visit=visit, penalty=penalty, line=round(line, 6), constant=float(f"{constant:.9g}"),
                weights=[float(f"{w:.9g}") for w in weights], held_out={k: round(float(s), 4) for k, s in zip(keys, held, strict=True)})


def applied(signal: Row, states: dict[str, Array], keys: list[str]) -> dict[str, float]:
    """The value of a saved signal for each message. It fires at or above `signal["line"]`."""
    if not keys:
        return {}
    rows = lengths_one(np.stack([states[k][signal["visit"]] for k in keys])[:, None])[:, 0]
    return dict(zip(keys, (rows @ np.array(signal["weights"]) + signal["constant"]).tolist(), strict=True))


def freeze(name: str, path: Path = SIGNALS) -> None:
    """Train and save the signal of every model. A saved one is never written again."""
    found: Row = read(path) if path.exists() else dict(status="exploratory", seed=SEED, signals={})
    if name in found["signals"]:
        raise ValueError(f"The signal {name} is fixed already")
    found["signals"][name] = dict(wordings=TRAINED[name], models={m: trained(states_of(m), TRAINED[name]) for m in MODELS})
    write(path, found, indent=None)


if __name__ == "__main__":
    if sys.argv[1:2] == ["freeze"]:
        freeze(sys.argv[2])
        for m, s in read(SIGNALS)["signals"][sys.argv[2]]["models"].items():
            print(m, {k: v for k, v in s.items() if k not in ("weights", "held_out")})
