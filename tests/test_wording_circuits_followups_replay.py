"""An exploratory batch mismatch rejects the entire batch. Only exact single runs may replace it."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from scripts.wording_circuits.followups import predict


class Reading(float):
    def __sub__(self, other: float) -> Reading:
        return Reading(float(self) - other)

    def abs(self) -> Reading:
        return Reading(abs(float(self)))

    def max(self) -> Reading:
        return self

    def item(self) -> float:
        return float(self)

    def argmax(self) -> Reading:
        return Reading(1)

    def float(self) -> Reading:
        return self

    def softmax(self, dim: int) -> Reading:
        return self


class Hidden(dict):
    def clone(self) -> Hidden:
        return Hidden(self)


def test_replay_discards_every_value_and_checks_zero_and_both_endpoints(monkeypatch: pytest.MonkeyPatch) -> None:
    source = Hidden({(0, -1): 0.6, (0, -2): 0.42})
    prompt = predict.Prompt(("S5", "N3"), 17, SimpleNamespace(shape=(1, 9)),
                            {"blocks.17.hook_resid_post": source}, Reading(0.6))
    calls = []

    def run(state: Hidden, start_at_layer: int, fwd_hooks: list) -> dict:
        assert state[0, -2] == 0.42 and start_at_layer == 18 and not fwd_hooks
        calls.append(state[0, -1])
        return {(0, -1): Reading(state[0, -1])}

    model = SimpleNamespace(tokenizer=None, run_with_hooks=run)
    monkeypatch.setattr(predict.states, "label", lambda tokenizer, x, ids: dict(mass=float(x)))
    monkeypatch.setattr(predict, "individual", lambda m, t, layer, v: Reading(v))
    variants = dict(x=0.75, y=0.7, z=0.8)
    tracking = {prompt.key: [list(variants)]}
    for wrong in ([0.600284, 0.01, 0.02, 0.03], [0.6, 0.75, 0.02, 0.03]):
        calls.clear()
        monkeypatch.setattr(predict, "packed", lambda *a: list(map(Reading, wrong)))
        with pytest.raises(predict.Mismatch):
            predict.batch(model, prompt, variants, [], [])
        discarded, checks = [], []
        rows = predict.batch(model, prompt, variants, [], checks, discarded=discarded)
        assert calls == [0.6, 0.75, 0.7, 0.8] == [r["mass"] for r in rows]
        assert all(r["self_error"] == 0 for r in rows)
        assert [c["variant"] for c in checks] == ["x", "z"]
        assert len(discarded) == 1 and discarded[0]["rejected_error"] > 0
        assert source[0, -1] == 0.6
        predict.check_replays(discarded, tracking)
        for bad in [dict(variants=["x"]), dict(serial_zero=1e-10), dict(serial_checks=[])]:
            with pytest.raises(ValueError):
                predict.check_replays([{**discarded[0], **bad}], tracking)
    for bad_replay in ([0.61, 0.75, 0.7, 0.8], [0.6, 0.75, 0.7, 0.81]):
        monkeypatch.setattr(predict, "serial", lambda *a: list(map(Reading, bad_replay)))
        with pytest.raises(predict.Mismatch):
            predict.batch(model, prompt, variants, [], [], discarded=[])


def test_a_different_worker_error_must_propagate(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args: Any) -> None:
        raise ValueError("Bad shape")

    monkeypatch.setattr(predict, "packed", broken)
    with pytest.raises(ValueError, match="Bad shape"):
        predict.batch(None, None, {}, [], discarded=[])
