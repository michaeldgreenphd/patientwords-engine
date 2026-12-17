"""Exploratory checks of matched gains, losses and changes between two kinds of miss."""

import xml.etree.ElementTree as ET

import pytest

from scripts.wording_circuits.lessons import behavior, figures


def test_counts_keep_unclear_and_do_not_treat_versions_as_sentences() -> None:
    pairs = {}
    for n, (start, end) in enumerate((("unclear", "yes"), ("yes", "no"), ("no", "unclear")), 1):
        pairs["S1", f"N{n}"] = (dict(score=start), dict(score=end))
    assert behavior.rule(pairs) == ([], ["S1"], [])
    summary = behavior.transitions(pairs)
    assert summary["first"] == summary["second"] == summary["up"] == summary["down"] == 1
    assert summary["same"] == 0 and summary["matrix"]["no", "unclear"] == 1
    assert "exploratory" in ET.fromstring(figures.reply_counts(pairs)).find("{*}title").text.lower()


def test_partial_replies_cannot_supply_a_comparison() -> None:
    item = dict(case="A", arm="B", instruction="plain")
    assert behavior.pair_rows([item]) == {}
    with pytest.raises(ValueError, match="Duplicate"):
        behavior.pair_rows([item, item])
