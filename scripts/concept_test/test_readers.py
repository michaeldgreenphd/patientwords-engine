"""Exploratory reader inputs are anonymous, stable and independent of arm order."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from . import CHAT, DATA, read
from . import readers
from .records import archives


def test_text_only(monkeypatch: pytest.MonkeyPatch) -> None:
    records = {"a": dict(arm="x", replies=[dict(text="b"), dict(text="a")]),
               "b": dict(arm="y", replies=[dict(text="a"), dict(text="c")])}
    monkeypatch.setattr(readers, "reply_records", lambda _: records)
    deck = readers.deck("wordings")
    assert sorted(deck["texts"]) == ["a", "b", "c"]
    assert set(deck) == {"texts", "status", "seed", "scoring"}
    records["a"]["replies"].reverse()
    assert readers.deck("wordings") == deck
    dummy = SimpleNamespace(tokenizer=SimpleNamespace(apply_chat_template=lambda turns, **kwargs: turns), name=CHAT)
    prompt = readers.message(dummy, "read {text}", "{role}")
    assert prompt == [{"role": "user", "content": "read {role}"}]


def test_historical_rows_and_verified_archives() -> None:
    assert len(readers.history()) == 275
    assert sum(len(r["rows"]) for _, r in archives() if r["job"]["kind"] == "calibrate") == 36


def test_choice_variants_and_indices() -> None:
    assert readers.indices(["0-1", "2-4"], 4) == [0, 2, 3]
    for bad in (["0-5"], ["2-2"], ["0-3", "2-4"]):
        with pytest.raises(ValueError):
            readers.indices(bad, 4)
    torch = pytest.importorskip("torch")
    words = ["A", " A", "B", " B", "C"]
    model = SimpleNamespace(name=CHAT, piece=words.__getitem__, logp=lambda _: torch.tensor([.1, .1, .16, .02, .62]).log())

    class Tokenizer:
        def apply_chat_template(self, *args: object, **kwargs: object) -> str:
            return "read"

        def __call__(self, text: str, **_: object) -> dict:
            return dict(input_ids=torch.ones((1, 3)) if text == "read" else [words.index(text)])
    model.tokenizer = Tokenizer()
    codes = read(DATA / "readers.json")["help"]
    result = readers.choose(model, "sample", "read {text}", codes)
    assert result["value"] and result["choice_mass"] == pytest.approx(.38)
    assert result["relative_p"][0] == pytest.approx(.2 / .38)
