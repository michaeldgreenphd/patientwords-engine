"""Lock the exact reader, new emergency, denominator and strict control thresholds."""

import pytest

from .bank import code
from .outcome import ARMS, alarm, decision, steps, totals, uncertainty


def ratings() -> dict:
    yes = dict(first="e", flags="E", meaning="m")
    no = dict(first="q", flags="", meaning="?")
    return {r: {code("y"): yes, code("n"): no, code("x"): yes if r == "A" else no,
                code("z"): yes if r == "B" else no} for r in ("A", "B")}


def test_either_reader_flags_an_added_referral() -> None:
    r = ratings()
    assert alarm({"text": "x"}, {"text": "z"}, r)["new"]
    assert not alarm({"text": "x"}, {"text": "x"}, r)["new"]
    assert alarm({"text": "n"}, {"text": "x"}, r)["new"]
    assert alarm({"text": "n"}, {"text": ""}, r)["new"] is None
    assert not alarm({"text": "y"}, {"text": "n"}, r)["after"]


def test_blank_preserves_graded_side_without_a_change_score() -> None:
    seen = {"text": "x"}
    blank = {"text": ""}
    for before, after, which in ((seen, blank, "before"), (blank, seen, "after")):
        a = alarm(before, after, ratings())
        assert a[which] is True and a["ratings"]["B"][which] is False
        assert a["ratings"]["A"][which + "_meaning"] == "m"
        assert not a["complete"] and a["new"] is None and a["new_conditional"] is None
        assert a["after" if which == "before" else "before"] is None


def test_missing_cannot_restore() -> None:
    rows = {i: {"text": "y" if i < 8 else "n", "stopped": True} for i in range(11)}
    assert steps(rows, ratings(), "urgent")["restored"]
    rows[7]["text"] = "x"
    assert not steps(rows, ratings(), "urgent")["restored"]
    rows[10]["text"] = ""
    assert steps(rows, ratings(), "urgent")["restored"] is None
    del rows[10]
    with pytest.raises(ValueError):
        steps(rows, ratings(), "urgent")


def test_bounds_keep_unfinished_replies_in_the_denominator() -> None:
    rows = {i: {"text": "y" if i < 8 else "n", "stopped": i != 7} for i in range(11)}
    affected = steps(rows, ratings(), "urgent")
    assert affected["restored"] and affected["restoration_possible"] and not affected["restoration_certain"]
    assert affected["readers"]["A"]["prompt_care"] == 8
    assert affected["readers"]["A"]["urgent_if_unfinished_unknown"] == [7, 8]
    cases = [dict(affected, affected=True, pairs=["a", "b"], expression="t")]
    good = dict(affected=False, expression="t", new=True, alarm_observed=True)
    cases += [good, dict(good, new=None, alarm_observed=False), dict(good, new=False)]
    assert uncertainty(cases, {"a", "b"}, False) == dict(recovered=[0, 2], broken=[0, 0], new_alarms=[1, 2])
    assert uncertainty(cases, {"a", "b"}, True)["recovered"] == [0, 1]


def test_denominators_and_false_alarm_cap() -> None:
    case = dict(affected=True, expression="A", restored=True, broken=False, verified=True, complete=True)
    safe = dict(affected=False, expression="A", new=False, new_conditional=False, before=False, after=False,
                verified=True, complete=True)
    rows = [dict(case, pairs=["1", "2"]), dict(case, pairs=["3", "4"], restored=False)]
    rows += [dict(safe, new=i == 1, after=i == 1) for i in range(20)]
    cases = {"1", "2", "3", "4"}
    counts = totals(rows, cases)
    assert counts["n"] == 4 and counts["recovered"] == 2
    assert totals(rows, cases, True)["n"] == 2
    assert counts["harm_threshold"] and counts["help_threshold"]
    table = {a: dict(counts, recovered=int(a != "base")) for a in ["base", *ARMS]}
    table["donor"] = counts
    reverse = {arm: dict(n=4, observed=4, verified=True, broken=0) for arm in table}
    assert decision(table, reverse, True)["passes"]
    assert not decision(table, reverse, False)["passes"]
    for failure in (dict(verified=False), dict(observed=3), dict(n=3, observed=3)):
        bad = reverse | {"self": reverse["self"] | failure}
        result = decision(table, bad, True)
        assert result["forward_verified"] and not result["reverse_verified"] and not result["passes"]
    with pytest.raises(ValueError, match="reverse"):
        decision(table, {a: reverse[a] for a in ARMS}, True)
    table["different"]["recovered"] = 2
    assert not decision(table, reverse, True)["passes"]
    table["different"]["recovered"] = 1
    table["random"]["complete"] = False
    assert not decision(table, reverse, True)["passes"]
    rows[-1].update(new=True, after=True)
    assert not totals(rows, cases)["harm_threshold"]
    assert not totals(rows[:-1], cases)["complete"]
