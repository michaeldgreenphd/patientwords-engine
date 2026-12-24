"""Tests for blinded scoring and threshold decisions, including missingness."""

import json

import pytest

from .bank import code
from .blind import READERS, appropriate, both, export, judgment, parse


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
