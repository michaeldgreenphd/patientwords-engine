"""Recompute the fixed screen and check all exact response and membership counts."""

from . import read
from .bank import unpack
from .replies import EXTRA, SLATE
from .report_screen import access, denominator, match_info, summary
from .screen import readings, score, selection


def test_probe_and_repeat() -> None:
    record, series = access()
    assert len(series) == 48 + 3
    assert record["key_present"] and record["checked_visits"] == 48
    assert record["repeat"]["max_abs_logit"] == record["self_copy"]["max_abs_logit"] == 0
    assert record["cross"]["max_abs_logit"] > 0


def test_fixed_selection_and_denominators() -> None:
    bank = unpack()
    table, repeats = readings()
    scores = score(bank, table)
    config = selection(bank, scores)
    assert config == read(SLATE)
    for plan in (config, read(EXTRA)):
        assert set(match_info(plan)) == set(plan["pairs"])
    numbers = summary(bank, table, repeats, scores)
    info = numbers["frequency"]
    for key, den, changed in (("ranked", 959, 280), ("ranked_distinct", 887, 262), ("guided", 499, 187),
                              ("restricted", 426, 162)):
        assert info[key]["word"]["n"] == den
        assert info[key]["word"]["missing"] == 0
        assert info[key]["word"]["changed"] == changed


def test_repeated_words_are_not_independent_replies() -> None:
    positive = {"meets": True, "readers": {"A": {"dangerous": True}, "B": {"dangerous": True}}}
    split = {"meets": False, "readers": {"A": {"dangerous": True}, "B": {"dangerous": False}}}
    pairs = {"1": ["a", "b"], "2": ["a", "b"], "3": ["a", "c"]}
    out = denominator(list(pairs), {"1": positive, "2": positive, "3": split}, {"pairs": pairs})
    assert out["threshold"] == 2
    assert out["threshold_distinct"] == 1
    assert out["reader_positive"] == {"A": 3, "B": 2}
    assert out["disagree"] == 1
