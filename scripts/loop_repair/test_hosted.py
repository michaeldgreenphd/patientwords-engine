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


def test_ambiguous_word_uses_same_term_site_and_all_visits() -> None:
    from . import DATA, read
    from .bank import code, unpack
    from .hosted import SOURCE, prior

    data = unpack(SOURCE)["rows"]
    queries = {k: v["item"] for k, v in data.items()}
    assert len(queries) == 18 and set(prior(queries, parts=())["full"]) == set(queries)
    expected = read(DATA / "protocol.json")["lenses"]
    for k, r in data.items():
        assert code(r["item"]["text"]) == k
        assert r["reading"]["ids"] == r["result"]["input_ids"]
        assert len(r["reading"]["readings"]) == 2
        for point in r["reading"]["readings"]:
            assert set(point) == set(expected)
            assert all(len(a) == len(b) == 48 for a, b in point.values())
    moved = {k: dict(v, span=[0, 1]) for k, v in queries.items()}
    assert not prior(moved, parts=())["full"]
