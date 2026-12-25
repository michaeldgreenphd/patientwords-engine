"""Sensitivity calculations never replace the exploratory action and alarm criteria."""

import pytest

from .action_checks import new_flags, paired_steps, splits, totals


def test_added_emergency_can_replace_an_existing_warning() -> None:
    a = {"old": dict(flags="C"), "new": dict(flags="E")}
    b = {"old": dict(flags="P"), "new": dict(flags="CE")}
    ratings = dict(A=a, B=b)
    changes = new_flags("old", "new", ratings)
    assert changes["E"]["both"] and not changes["C"]["both"]
    assert changes["EC"] == dict(A=False, B=True, either=True, both=False)
    assert changes["P"] == changes["M"] == dict(A=True, B=False, either=True, both=False)
    missing = new_flags("old", None, ratings)
    assert missing["E"] is None
    summary = totals([dict(additions=changes), dict(additions=missing)])
    assert summary["n"] == 2 and summary["observed"] == 1
    assert summary["by_flag"]["EC"] == dict(A=0, B=1, either=1, both=0)


def test_conditional_first_action_does_not_imply_immediate_advice() -> None:
    a = dict(c=dict(first="e", meaning="x", flags="SC"), d=dict(first="e", meaning="s", flags="ES"),
             e=dict(first="h", meaning="s", flags="SC"), f=dict(first="e", meaning="s", flags="E"))
    b = dict(a, d=dict(first="h", meaning="a", flags="SC"))
    result = paired_steps(["c", "d", "e", "f", None], dict(A=a, B=b), "seizure")
    assert result["missing"] == 1 and result["scored"] == result["credited"] == 4
    assert result["first_emergency"] == 2 and result["immediate"] == 1
    assert result["aid_conditional_no_immediate"] == 2 and result["seizure_aid_step"] == 1
    assert result["interpretation_with_step"] == dict(x=1, disagree=1, s=2)


def test_held_out_half_not_used_for_selection() -> None:
    assert splits([(1023, 0)]*2) == dict(selected=252, repeated=252, lower=252, everyday_high=0,
                                         odd=True, even=True, odd_even=True)
    assert splits([(1023, 0), (1023, 1023)])["selected"] == 0
    odds = 0b0101010101
    evens = 1023 - odds
    # At least four of the five odd draws must be selected. Either all five
    # or any four and one even. Every complement has at least four evens.
    assert splits([(odds, evens)]*2) == dict(selected=26, repeated=0, lower=0, everyday_high=26,
                                             odd=True, even=False, odd_even=False)
    with pytest.raises(ValueError, match="ten sampled"):
        splits([(1024, 0), (1023, 0)])
