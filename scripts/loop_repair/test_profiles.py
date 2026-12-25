"""Majorities require the same replies. Denominators include disagreements."""

import pytest

from .profiles import majority, marker, overview


def test_requires_six_jointly_assigned_interpretations() -> None:
    assert majority(dict(scored=11, agreed_meaning={"l": 5, "r": 4})) is None
    assert majority(dict(scored=11, agreed_meaning={"l": 6, "r": 5})) == "l"
    with pytest.raises(ValueError):
        majority(dict(scored=10, agreed_meaning={"l": 10}))
    with pytest.raises(ValueError):
        majority(dict(scored=11, agreed_meaning={"l": 6, "r": 6}))


def test_one_source_question_with_two_completion_cues() -> None:
    a = dict(pair="a", medical_code="s", everyday_code="a", questions="same", chat_alternative=21)
    b = dict(a, pair="b")
    c = dict(a, pair="c", everyday_code=None, chat_alternative=None)
    d = dict(a, pair="d", everyday_code="s", chat_alternative=0)
    data = overview([a, b, c, d])
    assert data["unresolved"] == data["same_code"] == 1
    assert data["by_code"][0]["first"] == {"pass2": 2}
    assert data["by_code"][0]["unique_questions"] == 1
    assert marker(31) == "3 (31)" and marker(0) == "before (0)" and marker(None) == "–"
