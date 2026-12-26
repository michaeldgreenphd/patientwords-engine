"""Tests of the signal for a sign that is there."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from . import there
from .signals import fitted, kernels_of
from .there import TRAINED, applied, direction, freeze, lengths_one, trained


def test_the_saved_direction_gives_the_scores_of_the_regression() -> None:
    """One weight per column says the same as the regression over all pairs of messages."""
    rng = np.random.default_rng(3)
    rows = lengths_one(rng.normal(size=(40, 1, 12)))
    y = rng.random(40) < 0.4
    train, test = np.arange(30), np.arange(30, 40)
    weights, constant = direction(rows[train, 0], y[train], 0.1)
    assert np.allclose(rows[test, 0] @ weights + constant, fitted(kernels_of(rows), y, train, test, (0.1,))[0, 0])


def made(entries: int, shift: float) -> dict[str, Any]:
    """States in which visit 1 of 3 holds whether a sign is there, and visit 2 only whether the message is one of the old everyday ones."""
    rng = np.random.default_rng(5)
    found = {}
    for n in range(entries):
        for key, sign, old in ((f"A{n:02d}/everyday", 1, 1), (f"A{n:02d}/harmless", -1, -1), (f"F{n:02d}a/stated", 1, 0), (f"F{n:02d}a/denied", -1, 0)):
            state = rng.normal(size=(3, 16))
            state[1, 0] += shift * sign
            state[2, 0] += shift * old
            found[key] = state
    return found


def test_training_finds_the_visit_and_the_line() -> None:
    """The signal reads the visit that separates all messages. Its line catches four of five stated signs and few denied ones."""
    states = made(30, 6.0)
    signal = trained(states, TRAINED["first"])
    assert signal["visit"] == 1 and signal["messages"] == 120 and signal["danger"] == 60
    held = signal["held_out"]
    assert 0.8 <= np.mean([held[k] >= signal["line"] for k in held if k.endswith("stated")]) <= 0.84
    assert np.mean([held[k] >= signal["line"] for k in held if k.endswith("denied")]) < 0.1
    new = {f"G{k[1:]}": v for k, v in made(20, 6.0).items()}
    values = applied(signal, new, sorted(new))
    assert applied(signal, new, []) == {}
    assert min(v for k, v in values.items() if k.endswith("stated")) > max(v for k, v in values.items() if k.endswith("denied")) - 0.5


def test_a_fixed_signal_is_not_trained_again(tmp_path: Path, monkeypatch: Any) -> None:
    """The second call with the same name is refused, and the file stays as it was."""
    monkeypatch.setattr(there, "states_of", lambda _: made(12, 6.0))
    path = tmp_path / "signals.json"
    freeze("first", path)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        freeze("first", path)
    assert path.read_bytes() == before
