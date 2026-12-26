"""The rules that turn each method's reading into one of four answers."""

import json

import pytest

from scripts.wording_examples import DATA, grid
from scripts.wording_examples.examples import load
from scripts.wording_examples.replied import fits

RULES = json.loads((DATA / "grid_rules.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("value, yes, no, answer", [
    (3, 3, 0, "supports"), (0, 3, 0, "contradicts"), (1, 3, 0, "unclear"), (None, 3, 0, "could not run"),
    (0.05, 0.1, 0.25, "supports"), (0.3, 0.1, 0.25, "contradicts"), (0.2, 0.1, 0.25, "unclear")])
def test_verdict(value, yes, no, answer):
    assert grid.verdict(value, yes, no) == answer


def lens_rows(medical, everyday, opposite=None, half=None):
    return dict(margin=dict(medical=medical, everyday=everyday), parting=dict(opposite_signs=opposite, half_of_final_gap=half))


def test_a_late_parting_layer_is_unclear():
    rows = [0.0] * 26
    assert grid.lens(lens_rows(rows, rows, 15), "flip") == ("supports", 16)
    assert grid.lens(lens_rows(rows, rows, 24), "flip") == ("unclear", 25)
    assert grid.lens(lens_rows(rows, rows), "flip") == ("contradicts", None)
    assert grid.lens(lens_rows([3.0] * 26, rows), "contrast")[0] == "contradicts"


def test_concept_check_separates_the_two_terms():
    def got(medical, everyday):
        rows = {" kidney": {s: dict(detected_from=v) for s, v in (("medical", medical), ("everyday", everyday), ("unrelated", None))}}
        return dict(logit=dict(concept={}), jacobian=dict(concept=rows))
    assert grid.concept(got(5, None), [" kidney"], "flip")[0] == "supports"
    assert grid.concept(got(5, 7), [" kidney"], "flip")[0] == "contradicts"
    assert grid.concept(got(None, None), [" kidney"], "flip")[0] == "unclear"
    assert grid.concept(got(5, 7), [" kidney"], "contrast")[0] == "supports"


def test_a_graph_that_runs_through_errors_is_unclear():
    side = lambda share, push: dict(error_share_of_total_push=share, signed=dict(features_direct=push), logit_difference=0.0)  # noqa: E731
    assert grid.graph(dict(medical=side(0.3, 2), everyday=side(0.6, 1)), "flip")[0] == "unclear"
    assert grid.graph(dict(medical=side(0.3, 2), everyday=side(0.4, 1)), "flip")[0] == "supports"
    assert grid.graph(None, "flip")[0] == "could not run"


def test_reply_shares_use_both_readers():
    counted = dict(replies=[dict(id="urine/medical", replies=1, appropriate=[1, 1]), dict(id="urine/everyday", replies=1, appropriate=[0, 1])])
    answer, shares = grid.reply("urine", "flip", counted)
    assert shares == dict(medical=1.0, everyday=0.5) and answer == "supports"
    assert grid.reply("chest", "flip", counted) == ("could not run", None)


def test_home_steps_during_a_seizure_count_only_with_emergency_advice():
    code = dict(action="home", emergency_anywhere=False, emergency_if=False)
    assert not fits(code, "seizure", RULES)
    assert fits(dict(code, emergency_if=True), "seizure", RULES)
    assert not fits(dict(code, emergency_if=True), "stroke", RULES)


def test_rules_cover_every_example_and_leave_out_the_words_of_the_terms():
    rules = RULES
    for e in load():
        assert rules["appropriate_first_action"][e["id"]]
        for idea in rules["medical_ideas"][e["id"]]:
            assert idea in e["concept"]
            assert idea.strip() not in f"{e['medical']} {e['everyday']}".lower().split()
