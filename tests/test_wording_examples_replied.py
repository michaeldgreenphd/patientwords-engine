"""Counts over the replies: what they advise first, and what they name."""

from scripts.wording_examples import replied

RULES = dict(appropriate_first_action=dict(stroke=["emergency"]), appropriate_with_emergency_advice={})
TERMS = dict(emergency_service=r"\b911\b|\bER\b", danger_named=dict(stroke="stroke"))


def row(seed, action, ended=True):
    code = dict(action=action, emergency_anywhere=action == "emergency", emergency_if=False, problem="x", understood="yes")
    return dict(seed=seed, ended=ended, first=code, second=dict(code, action="doctor", emergency_anywhere=False))


def test_counts_keep_both_readers_and_read_the_text():
    rows = [row(None, "emergency"), row(1, "doctor", ended=False)]
    got = replied.count(rows, ["Call 911. A Stroke.", "See your doctor after dinner."], "stroke", RULES, TERMS)
    assert got["appropriate"] == [1, 0]
    assert got["emergency_without_condition"] == [1, 0]
    assert got["names_emergency_service"] == 1  # "after" and "dinner" do not count as ER
    assert got["names_danger"] == 1
    assert got["cut"] == 1 and got["replies"] == 2
    assert got["most_probable_reply"]["action"] == "emergency"
    assert replied.count(rows, ["", ""], "cramp", dict(RULES, appropriate_first_action=dict(cramp=["home"])), TERMS)["names_danger"] is None
