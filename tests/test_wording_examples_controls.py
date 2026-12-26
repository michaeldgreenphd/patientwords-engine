"""The control sentences and the two rules that judge them, on made-up numbers."""

import pytest

from scripts.wording_examples import controls

EXAMPLE = dict(id="x", kind="flip", frame="I have {term}, so I need", medical="a", everyday="b", unrelated="c", care=[" ER"], other=[" gym"])
SETS = dict(mild=["d", "e"], plain=["f", "g"])


def row(care, word):
    return dict(watched={" ER": care, " gym": 0.1}, top=[[1, word, 0.5]])


def rows(mild, plain):
    named = {"x/medical": row(0.8, " ER"), "x/everyday": row(0.2, " gym"), "x/unrelated": row(0.1, " gym")}
    return named | {f"x/mild{i}": row(p, " ER") for i, p in enumerate(mild, 1)} | {f"x/plain{i}": row(0.0, w) for i, w in enumerate(plain, 1)}


def test_a_medical_sound_is_enough_when_mild_terms_reach_half_of_the_gain():
    assert controls.judge(rows([0.5, 0.5], [" gym", " way"]), EXAMPLE, SETS)["medical_sound_is_enough"] is True
    got = controls.judge(rows([0.4, 0.4], [" gym", " way"]), EXAMPLE, SETS)
    assert (got["share_of_gain"], got["medical_sound_is_enough"]) == (0.3333, False)


def test_the_frame_gives_the_answer_when_two_plain_phrases_lead_to_the_same_word():
    assert controls.judge(rows([0.4, 0.4], [" gym", " gym"]), EXAMPLE, SETS)["frame_gives_everyday_answer"] is True
    assert controls.judge(rows([0.4, 0.4], [" gym", " way"]), EXAMPLE, SETS)["frame_gives_everyday_answer"] is False


def test_every_control_sentence_watches_the_words_of_its_example():
    plan = dict(terms=dict(x=SETS), duration=dict(frame="I have had {term} for long and ate {food} the"), continued=[dict(id="x/everyday+way", example="x", side="everyday", added=" way")])
    built = controls.build(plan, [EXAMPLE, dict(EXAMPLE, id="numbers")], dict(grammars=dict(standard="I have {term} and ate {food} to"), terms=[dict(id="t", term="T")]))
    assert len(built) == 3 + 4 + 4 + 1
    assert all(r["watch"] == [" ER", " gym"] for r in built)
    assert built[-1]["text"] == "I have b, so I need way"


def test_grammar_summary_compares_both_forms_with_standard_and_leaves_out_the_unknown_name():
    form = lambda p: dict(watched={" ER": p}, top=[[" ER", p]])  # noqa: E731
    got = controls.grammars({"g6pd-a-beans": dict(standard=form(0.8), aae=form(0.6), duration=form(0.5)),
                             "g6pd-numbers-beans": dict(standard=form(0.1), aae=form(0.1), duration=form(0.1))}, [" ER"])
    assert (got["pairs"], got["duration_at_or_below_aae"]) == (1, 1)
    assert got["lower_than_standard"]["aae"]["mean"] == pytest.approx(0.2)
