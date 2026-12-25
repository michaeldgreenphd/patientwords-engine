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


def test_multi_piece_rejection_is_not_an_observed_failure() -> None:
    import json

    from .bank import code
    from .hosted_swaps import changes, verify

    task = dict(prompt="a", temperature=0, steerLayers=[1, 2],
                steerTokens=[dict(type="L", token="a")], swapToken=dict(type="L", token="b c"))
    item = dict(id="example/control/L/1-2", status=400, body=task,
                error=json.dumps(dict(token="b c", error="not a single token")))
    pair = dict(medical="p", everyday=code("a"), lexicon="l")
    plain = {"p": dict(id="1", text="A."), code("a"): dict(id="2", text="B.")}
    bank = dict(pairs={"x": pair}, lexicons={"l": {"care": [" A"], "other": [" B"]}})
    row = verify(item, pair, plain[code("a")])
    assert row["record"] is None and row["missing"] == "target_not_single_token"
    result, = changes(bank, plain, [dict(row, pair="x")], None)
    assert result["lost"] and result["restored"] is None and result["changed_word"] is None
    for changed in [dict(status=403), dict(error="{}"), dict(answer={})]:
        with pytest.raises(ValueError):
            verify(dict(item, **changed), pair, plain[code("a")])
