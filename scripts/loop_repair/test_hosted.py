"""Check reuse without requiring any remote branch checkout in the offline suite."""

import pytest

from .hosted import combine, same


def datum(first: str) -> list:
    return [[[first, "b"]] * 48, [[0.75, 0.25]] * 48]


def test_first_valid_read_is_retained_when_second_call_fills_other_sites() -> None:
    prior = {"full": {"a": dict(part="core", source="a1", observation={"id": 1})},
             "end": {"b": dict(part="next", source="b1", observation=dict(ids=[3], name="L", values=datum("old")))}}
    plan = {"items": {"b": {}}, "links": [{"key": "a"}, {"key": "b"}]}
    result = dict(ids=[3], run=1, readings=[{"L": datum("term")}, {"L": datum("new"), "J": datum("fitted")}])
    combined = combine(plan, prior, {"b": result})
    assert combined["table"]["b"]["readings"][1]["L"] == datum("old")
    assert combined["table"]["b"]["readings"][1]["J"] == datum("fitted")
    assert result["readings"][1]["L"] == datum("new")
    assert not combined["incidental_checks"]["b"]["same_first"]
    assert same(datum("x"), datum("x"))["identical"] == 48
    with pytest.raises(ValueError):
        combine(plan, prior, {"b": dict(result, ids=[4])})
    with pytest.raises(ValueError):
        combine(plan, prior, {"a": result, "b": result})
