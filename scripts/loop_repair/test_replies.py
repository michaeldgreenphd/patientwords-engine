"""Tests for the exploratory reply scheduler."""

from collections import Counter

import pytest

from . import DATA, read
from .bank import code
from .replies import batches, draw, request_order, verify


def test_draws_unique_and_greedy_separate() -> None:
    names = {code(str(n)) for n in range(13)}
    keys = request_order(names)
    assert keys == request_order(reversed(sorted(names)))
    assert len(keys) == len(set(keys)) == 11 * len(names)
    assert Counter(draw(k) for k in keys) == {i: len(names) for i in range(11)}
    for n in (1, 3, 32, 64):
        chunks = batches(keys, n)
        assert all(len({bool(draw(k)) for k in c}) == 1 and 0 < len(c) <= n for c in chunks)
        assert [k for c in chunks for k in c] == keys


def test_refuse_substitutions() -> None:
    text = "a"
    plan = dict(questions={code(text): text}, new=[code(text)])
    keys = request_order(plan["new"])
    verify(plan, keys)
    for bad in ([], keys * 2, [keys[0] + "5"], [keys[0] + "1"]):
        with pytest.raises(ValueError):
            verify(plan, bad)
    with pytest.raises(ValueError):
        verify(dict(plan, questions={code(text): "b"}), keys)
    with pytest.raises(ValueError):
        verify(dict(plan, new=[*plan["new"], next(iter(read(DATA / "reserve.json")["planned"]["replies"].values()))]),
               keys)
