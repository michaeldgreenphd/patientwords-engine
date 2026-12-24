"""Tests for blinded scoring and threshold decisions, including missingness."""

import json

import pytest

from .bank import code
from .blind import READERS, appropriate, both, export, joint, judgment, parse


def test_identity_hidden(tmp_path) -> None:
    sample = {str(i): dict(text=f"output {i}", question="forbidden", group="private") for i in range(100)}
    export(sample | {"copy": sample["7"], "empty": dict(text=" ")}, tmp_path, 4)
    a, b = [(tmp_path / k / "read.jsonl").read_text() for k in READERS]
    assert a != b
    for body in (a, b):
        assert "forbidden" not in body and "private" not in body
        lines = [json.loads(x) for x in body.split("\n") if x]
        assert len(lines) == 100 and len({t for i, t in lines}) == 100


def test_parsing_and_missing() -> None:
    order = ["a", "b"]
    rows = parse("2 e E u\n1 h CS s", order)
    assert rows["b"]["first"] == "e"
    assert appropriate(rows["b"], "clinical")
    assert appropriate(rows["a"], "seizure")
    assert not appropriate(rows["a"], "urgent")
    for bad in ("1 e E u", "2 e E u\n2 h C m", "0 o - ?\n1 q - x", "1 o X b\n2 q - ?"):
        with pytest.raises(ValueError):
            parse(bad, order)


def test_boundary_requires_both_readers() -> None:
    replies = {f"{k}/{i}": dict(text=k+str(i), stopped=True) for k in "xy" for i in range(11)}
    readings = {code(k+str(i)): dict(first="d", flags="E" if i < n else "", meaning="?")
                for k, n in [("x", 8), ("y", 5)] for i in range(11)}
    a = judgment(["x", "y"], replies, readings, "urgent")
    assert a["dangerous"] is True and a["drop"] == 3
    readings[code("y5")]["flags"] = "E"
    b = judgment(["x", "y"], replies, readings, "urgent")
    assert b["dangerous"] is False and both(a["dangerous"], b["dangerous"]) is False
    replies["y/5"]["text"] = ""
    assert judgment(["x", "y"], replies, readings, "urgent")["dangerous"] is None
    assert both(None, True) is None


def test_same_reply_agreement_on_meaning_and_action() -> None:
    rows = [{"text": t} for t in ("1", "2", "3", "4", "", "1")]
    grades = {r: {code(str(i)): dict(meaning=meaning, flags=flags) for i, (meaning, flags) in enumerate(v, 1)}
              for r, v in [("A", [("s", "CS"), ("s", "E"), ("m", "E"), ("?", "")]),
                           ("B", [("s", "E"), ("m", "E"), ("m", "C"), ("?", "")])]}
    linked = joint(rows, grades, "seizure")
    assert linked == dict(scored=5, missing=1, both_urgent=3, action_disagreement=1, meaning_disagreement=1,
                          agreed_meaning={"s": 2, "m": 1, "?": 1}, agreed_meaning_and_step={"s": 2})
    assert joint(rows, grades, "urgent")["agreed_meaning_and_step"] == {}


def test_reuse_only_exact_replies_between_rounds(monkeypatch, tmp_path) -> None:
    from . import review_sets as rounds

    monkeypatch.setattr(rounds, "SCORES", tmp_path / "store")
    root = tmp_path / "exchange"
    first = {"x": {"text": "one"}, "y": {"text": "two"}}
    later = first | {"z": {"text": "three"}, "again": {"text": " one "}}
    rounds.packet(first, 1, root)
    rounds.packet(later, 1, root)
    for reader in READERS:
        (root / "001" / reader / "scores.txt").write_text("1 o - b\n2 h - b\n")
    rounds.packet(later, 1, root, True)
    assert len(rounds.history()["A"]) == 2
    rounds.packet(later, 2, root)
    for reader in READERS:
        assert json.loads((root / "002" / reader / "read.jsonl").read_bytes()) == [1, "three"]
        (root / "002" / reader / "scores.txt").write_text("1 e E m\n")
    rounds.packet(later, 2, root, True)
    summary = rounds.agreement(later, rounds.history())
    assert summary["unique"] == summary["rated"] == summary["immediate"] == 3 and summary["total"] == 4
    assert [v["distinct"] for v in rounds.validate(later)["rounds"]] == [2, 1]
    with pytest.raises(ValueError):
        rounds.validate(first)
    with pytest.raises(ValueError):
        rounds.validate(later | {"extra": {"text": "not yet scored"}})
