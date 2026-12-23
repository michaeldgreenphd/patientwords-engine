"""Regression tests for the fixed exploratory endpoint and all denominators."""

from __future__ import annotations

import pytest

from .effects import decision, outcome


@pytest.mark.parametrize("gap", [1., 4., 0., -1.])
def test_gate_equalities_and_ineligible_gaps(gap: float) -> None:
    x = dict(change=0.5 * gap, care_first=True)
    y = dict(change=.25 * gap)
    arms = {"condition": x, "unrelated": y, **{f"random-{i:02d}": y.copy() for i in range(1, 21)}}
    assert decision(gap, arms)["passed"] == (gap > 0)
    arms["random-20"]["change"] += 1e-7
    assert not decision(gap, arms)["passed"]
    arms["random-20"] = y.copy()
    y["change"] += 1e-7
    assert not decision(gap, arms)["passed"]
    y["change"] -= 1e-7
    x["care_first"] = False
    assert not decision(gap, arms)["passed"]
    del arms["random-20"]
    with pytest.raises(KeyError):
        decision(gap, arms)


def test_erase_sign_and_unclipped_share() -> None:
    start = dict(margin=4, first=dict(id=2))
    end = dict(margin=-2, first=dict(id=3, word="B", p=.75), care_first=False, care=.1, other=.75)
    assert outcome(end, start, -1, 3)["share"] == 2
    assert outcome(end, start, 1, 3)["share"] == -2
    assert outcome(end, start, -1, 0)["share"] is None
    assert outcome(end, start, 1, -3)["moved"]
