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


def test_hosted_direction_is_conditioned_on_a_real_loss() -> None:
    from .hosted_swaps import changes

    bank = dict(pairs={"x": dict(medical="p", everyday="q", lexicon="l")},
                lexicons={"l": {"care": [" A"], "other": [" B"]}})
    plain = {"p": dict(id="1", text="A."), "q": dict(id="2", text="B.")}
    rows = [dict(pair="x", prompt="q", unedited="2", record=dict(id="3", text="A."), setting="example")]
    result, = changes(bank, plain, rows, None)
    assert result["lost"] and result["restored"] and not result["selected"]
    plain["q"]["text"] = "A."
    assert not changes(bank, plain, rows, "example")[0]["restored"]
    with pytest.raises(ValueError):
        changes(bank, plain, [dict(rows[0], unedited="1")], "wrong")
