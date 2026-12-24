"""Separation of sending pass, receiving pass and already completed output."""

import pytest

from .boundary import analyze, closing, equivalent
from .effects import ARMS


def arm(k: str, layer: int, turns: str, pos: str, change: float) -> dict:
    row = dict(component=k, layer=layer, passes=turns, position=pos, direction="reverse", group="a",
               pair="q", endpoint="listed", setting=f"{k}.{layer}.{turns}.{pos}.reverse")
    for a in ARMS:
        row.update({a+"_gain": change, a+"_first_id": 7, a+"_L": 3-change, a+"_share": change/2,
                    a+"_max_abs": abs(change)})
    return row


def test_joint_and_individual_state_contributions() -> None:
    rows = [arm("bank", 6, "23", "last", 1), arm("both", 17, "12", "last", 1),
            arm("active", 17, "12", "last", 0.25), arm("blocks", 17, "12", "last", 0.9)]
    summary, entries = analyze(rows)
    assert summary["bank_minus_joint_L"]["exact"] == summary["identical_first_id"] == 4
    r, = entries
    assert r["sends"] == "12" and r["receives"] == "23"
    assert r["donor_interaction"] == pytest.approx(-0.15)
    assert r["donor_first_entry_gain"] == 0.9 and r["donor_second_entry_gain"] == 0.25
    assert "random_gain_difference" not in r
    with pytest.raises(ValueError):
        analyze(rows + rows)
    with pytest.raises(KeyError):
        analyze(rows[:-1])


def test_closing_comparison_is_reversed_and_output_only() -> None:
    end = arm("both", 23, "0", "last", 1)
    for i, (a, role) in enumerate(zip(ARMS[:4], ["everyday", "medical", "unrelated", "different"], strict=True)):
        end["base_"+role+"_first_id"] = end[a+"_first_id"] = i
        end["base_"+role+"_L"] = end[a+"_L"] = i
    d = closing([end, arm("both", 23, "0", "phrase", 0), dict(end, endpoint="continuation")])
    assert d["phrase_logits"]["exact"] == 5
    assert d["complete_at_end_first_id"] == d["complete_at_end_log_odds"]["exact"] == 4
    assert equivalent([None, 0, -1e-6, 1e-4])["within_tolerance"] == 2
    assert equivalent([None])["max_error"] is None
