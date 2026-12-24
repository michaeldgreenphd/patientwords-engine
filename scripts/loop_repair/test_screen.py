"""Pure tests for the exploratory screen and control matching."""

import gzip
import json

import pytest

from .bank import unpack
from .landed import rows, saved
from .screen import frequency, leading, matching, membership, score


def test_leading() -> None:
    assert leading("    HELLO. World") == "hello"
    assert leading(" \n. anyway") == "."
    assert leading(" ___ now") == "_"
    assert leading("Été aujourd'hui") == "été"
    assert leading(" माली है") == "माली"
    assert leading(" to-do.") == "to-do"
    for unknown in ("", "   ", " undelimited", "<|end|>"):
        assert leading(unknown) is None
    lex = dict(care=[" ab"], other=[" xyz"])
    assert membership("abc", lex) == "unlisted"
    assert membership("abc", lex, ["ab"]) == "care"
    assert membership("a", lex) == "unlisted"
    assert membership(None, lex) is None


def test_conservative_bounds_and_sensitivity() -> None:
    assert frequency([{"x": k} for k in [True, False, None, None]], "x") == dict(
        n=4, changed=1, same=1, missing=2, lower=0.25, upper=0.75)
    assert frequency([], "x")["lower"] is None
    bank = unpack()
    data = {k: dict(r, source="one", provider="hosted") for k, r in saved("core")["rows"].items()}
    scores = score(bank, data)
    assert any(r["changed"] is None for r in scores.values())
    assert any(r["changed"] is True for r in scores.values())
    assert any(r["changed"] is False for r in scores.values())
    with pytest.raises(ValueError, match="Unresolved"):
        matching(scores)


def test_same_family_comes_before_frame_and_length() -> None:
    common = dict(family="A", guide="x", changed=False, cue="a", length=1)
    scores = {"changed": common | dict(changed=True), "foreign": common | dict(family="B"),
              "same": common | dict(length=9, cue="b"), "close": common | dict(length=10),
              "exclude": common | dict(guide=None)}
    matches, supplement = matching(scores)
    assert [m["control"] for m in matches] == ["close"]
    assert supplement == ["foreign"]
    scores["same"]["changed"] = scores["close"]["changed"] = True
    matches, _ = matching(scores)
    assert [m["reused"] for m in matches] == [False, True, True]


def test_line_separators_in_json() -> None:
    s = {"reading": "a\u2028b\u0085c"}
    line = (json.dumps(s, ensure_ascii=False) + "\n").encode()
    assert list(rows(gzip.compress(line*2))) == [s, s]
