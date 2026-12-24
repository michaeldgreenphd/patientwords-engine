"""Offline tests of exploratory readout validation."""

import pytest

from .ordinary import accuracy, successful


def test_actual_answer_may_differ_from_last_lens() -> None:
    top = [[" first", " second", " other", " few", " more", " some", " even", " this"]] * 48
    how = accuracy({"a": top}, {"a": " second"})
    for phase, row in how["phases"].items():
        assert row == {"n": 12 if phase.startswith("pass") else 6, "top1": 0,
                       "top8": 12 if phase.startswith("pass") else 6}
    with pytest.raises(ValueError):
        accuracy({"a": top[:42]}, {"a": " second"})
    with pytest.raises(ValueError):
        accuracy({"a": top}, {"b": " second"})


def test_measure_the_fixed_target() -> None:
    assert successful("old", "new", " New")
    assert not successful("old", "synonym", " New")
    assert not successful("new", "new", " New")
    assert not successful(None, "new", " New")
