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


def test_common_batch_is_distinct_from_independent_ordinary_repetitions() -> None:
    rows = [arm("bank", 6, "2", "phrase", 1), arm("both", 17, "1", "phrase", 1),
            arm("blocks", 17, "1", "phrase", 0.5), arm("active", 17, "1", "phrase", 0.25)]
    for r in rows:
        r["base_medical_first_id"] = 9
    assert not analyze(rows)[0]["bank_minus_joint_logits"]["observed"]
    for a in ARMS:
        rows[0][a+"_peer_max_abs"] = 0 if a != "random" else 1e-4
    data = analyze(rows)[0]
    assert data["same_group"] == data["same_original"] == 1
    assert data["bank_minus_joint_logits"]["exact"] == 4
    assert data["bank_minus_joint_logits"]["max_error"] == 1e-4
    for change in ({"group": "b"}, {"base_medical_first_id": 0}):
        with pytest.raises(ValueError, match="common baselines"):
            analyze([rows[0], rows[1] | change, *rows[2:]])


def test_both_sides_and_all_four_measured_shares_needed() -> None:
    from .boundary import analyze, fact_check
    from .report_tables import facts

    rows = facts("fact_plan")[1] + facts("carriers")[1]
    _, matched = analyze(rows)
    check = fact_check(rows, matched)
    assert len(check["by_setting"]) == 210 and len(check["at_exit"]) == 6
    cell = check["at_exit"]["phrase/2"]
    assert cell["n"] == 12 and cell["comparable"] == cell["first_larger"] == 8
    actual = check["by_setting"]["bank.6.3.phrase.forward"]
    assert actual["positive_gap"] == actual["beats_all"] == 8
    assert actual["switches"]["donor"] == 1 and actual["switches"]["self"] == 0
    name = next(iter(cell["first_minus_second"]))
    one = next(r for r in matched if r["pair"] == name and r["position"] == "phrase" and r["sends"] == "2")
    one["donor_bank_share"] = None
    cell = fact_check(rows, matched)["at_exit"]["phrase/2"]
    assert cell["comparable"] == 7 and name not in cell["first_minus_second"]
