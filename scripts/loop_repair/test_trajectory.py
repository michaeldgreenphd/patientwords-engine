"""A missing word or one transient appearance cannot establish a lasting lead."""

import pytest

from .trajectory import course, first_twice, leader, observed


def test_unseen_ties_and_gaps() -> None:
    assert first_twice([False, True, False]) is None
    assert first_twice([False, True, True, False]) == 1
    assert leader(0, 0) is None and leader(None, 0.1) is None
    rows = []
    for i in range(48):
        word = 0 if 7 <= i <= 12 else 1 if 11 < i < 20 or i >= 42 else 2
        rows.append(observed(i, [word, *range(10, 17)], [0.25]*1 + [0.05]*7, [{0}, {1}]))
    result = course(rows)
    assert result["first"] == [7, 13] == result["first_lead"]
    assert result["sustained"] == 42 and result["end"] == "alternative"
    assert result["changes"] == [{"from_visit": 12, "to_visit": 13, "winner": "alternative", "adjacent": True}]
    with pytest.raises(ValueError):
        course(rows[1:])
    with pytest.raises(ValueError):
        course(rows, full=True)


def test_word_list_unavailable_is_not_lost() -> None:
    row = observed(0, list(range(8)), [0.1]*8, [{3}, set()])
    assert row["mass"] == [0.1, None] and row["lead"] is None
    assert not row["seen"][1]
    with pytest.raises(ValueError):
        observed(0, list(range(8)), [0.1]*8, [{3}, {3}])


def test_displayed_lead_can_disappear_in_unreported_mass() -> None:
    top, words = list(range(8)), [{0}, {1}]
    sparse = observed(0, top, [0.2, 0.1] + [0.04]*6, words)
    assert sparse["lead"] == "intended" and sparse["bound_lead"] is None
    high = observed(0, top, [0.1, 0.55] + [0.03]*6, words)
    assert high["bound_lead"] == "alternative"
    assert high["ranges"][1][0] == pytest.approx(0.5499)
    inconsistent = observed(0, top, [0.15]*8, words)
    assert inconsistent["ranges"] is None and inconsistent["bound_lead"] is None
