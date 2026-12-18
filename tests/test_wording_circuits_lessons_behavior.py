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


def test_clinical_to_changed_comparison_reuses_a_reference_only_within_its_case() -> None:
    def pair(a: str, b: str) -> tuple[dict, dict]:
        return dict(score=a), dict(score=b)

    data = {("S4", "clinical"): pair("yes", "unclear"), ("S4", "N1"): pair("yes", "yes"),
            ("S4", "N2"): pair("unclear", "yes"), ("S2", "N1"): pair("yes", "yes"),
            ("C3", "clinical"): pair("unclear", "yes"), ("C3", "O1"): pair("yes", "no")}
    scores = behavior.by_case(data)
    assert scores["Selected_Plain_down"] == "1" and scores["Selected_Restate_up"] == "2"
    assert scores["Controls_Plain_up"] == scores["Controls_Restate_down"] == "1"
    assert "S2" not in scores["situations"]


def test_later_text_search_describes_losses_and_never_rescores() -> None:
    old = dict(score="yes")
    reply = dict(score="no", reply="A   B")
    pairs = {("S1", "N2"): (old, reply), ("C6", "O1"): (old, dict(score="unclear", reply="b a")),
             ("S2", "N3"): (reply, old)}
    result = behavior.caveat(pairs, ["a b"])
    assert result["selected_explicit"] == "1/1"
    assert result["control_explicit"] == "0/1"
    assert behavior.transitions(pairs)["down"] == 2
    assert reply["score"] == "no"


def test_reply_figure_only_labels_examples_present_in_its_input() -> None:
    partial = {("C6", "O1"): (dict(score="yes"), dict(score="unclear"))}
    diagram = figures.reply_counts(partial)
    assert "C6 O1 · yes → unclear" in diagram
    assert "S2 N2" not in diagram
    assert "Full replies" not in figures.reply_counts({})
