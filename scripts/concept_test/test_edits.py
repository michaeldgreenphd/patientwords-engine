"""Exploratory full-distribution and intervention wiring tests with synthetic data."""

from __future__ import annotations

import contextlib
import math
from types import SimpleNamespace
from typing import Any

import pytest

from . import Row
from . import edits
from .geometry import vocabulary
from .runtime import noise


def test_split_answers_excluded_and_protected() -> None:
    toks = {" one": [1], " two": [2, 3], " three": [4], " extra": [5], " a": [6], " b": [7], " c": [8]}
    fake = SimpleNamespace(name="fake", tokenizer=lambda w, **_: dict(input_ids=toks[w]),
                           piece=lambda i: next(w for w in toks if toks[w] == [i]))
    words = dict(condition_and_text_name={"f": [" a", "a"]}, fallback_tokens={}, condition_control=" b",
                 ordinary_control=" c", always_protect=[" extra"])
    result = vocabulary(fake, dict(family="f", care=[" one", " two"], other=[" three"]), words)
    assert result["care"] == {" one": 1}
    assert result["split"] == {" two": [2, 3]}
    assert result["protect"] == [1, 2, 3, 4, 5]


def test_full_distribution() -> None:
    torch = pytest.importorskip("torch")
    lp = torch.tensor([0.1, 0.15, 0.2, 0.55], dtype=torch.float64).log()
    s = edits.summary(SimpleNamespace(piece=str), lp, {"care": {"a": 0, "b": 2}, "other": {"c": 1}})
    assert s["first"]["id"] == 3 and not s["care_first"]
    assert s["care"] == pytest.approx(.3) and s["other"] == pytest.approx(.15)
    assert s["margin"] == pytest.approx(math.log(2))


def test_all_panels_and_copy_direction(monkeypatch: pytest.MonkeyPatch) -> None:
    torch = pytest.importorskip("torch")
    state = noise(3, "x", 0, 2 * 3 * 5, 12).float().reshape(3, 2, 5, 12)
    ids = [torch.full((1, 5), i, dtype=torch.long) for i in range(3)]
    scores = state[:, -1].sum(dim=1).log_softmax(-1)
    runs = {s: dict(span=[1, 2], states=state[i], text="sample", logp=scores[i], ids=ids[i])
            for i, s in enumerate(edits.SIDES)}

    class Stub:
        piece = staticmethod(str)

        @staticmethod
        def ids(text: str) -> Any:
            return ids[1]

        @staticmethod
        def logp(tokens: Any) -> Any:
            return scores[1]

        @contextlib.contextmanager
        def edits(self, changes: dict) -> Any:
            self.changes, self.calls = changes, []
            yield self.calls

        def net(self, input_ids: Any, **_: Any) -> Any:
            x = state[input_ids[:, 0], -1]
            for layer, change in self.changes.items():
                x = change(x)
                self.calls.append(layer)
            return SimpleNamespace(logits=x.sum(dim=1, keepdim=True))

    vocab = {"care": {"a": 0}, "other": {"b": 1}, "name": "abc"}
    eye = torch.eye(12, dtype=torch.float64)
    monkeypatch.setattr(edits, "vocabulary", lambda *_: vocab)
    monkeypatch.setattr(edits, "prepare", lambda *_: runs)
    monkeypatch.setattr(edits, "profile", lambda *_: [])
    monkeypatch.setattr(edits, "frame", lambda *_: (eye[:3], eye[3:5].T))
    row: Row = edits.measure(Stub(), None, {"id": "toy"}, dict(layers=[1], strength=1.))
    assert len(row["panels"]) == 8
    for p in row["panels"]:
        assert len(p["arms"]) == 24
        donor = 0 if p["operation"] == "write" else 1
        target = state[1 - donor, -1].clone()
        pos = [1, 2] if p["site"] == "term" else [4]
        target[pos] = state[donor, -1, pos]
        expected = target.sum(0).log_softmax(0)
        assert p["arms"]["whole"]["margin"] == pytest.approx(float(expected[0] - expected[1]))
