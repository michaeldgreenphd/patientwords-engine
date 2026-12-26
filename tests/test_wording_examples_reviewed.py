"""Checks of the rules that are applied to the run after the second review."""

from __future__ import annotations

import pytest

from scripts.wording_examples import reviewed


def group(name: str, count: int, repair: str | None = None, second: int | None = None) -> dict:
    return dict(id=name, repair=repair, appropriate=[count, count if second is None else second])


def test_the_meaning_counts_only_if_it_beats_both_control_sentences():
    groups = dict(repaired=[group("fit", 6, "tell"), group("fit", 6, "patch")], review=[group("fit", 1, "other word"), group("fit", 4, "term only"), group("fit", 3, "patch unrelated")])
    assert reviewed.added_sentence("fit", groups)["repaired_by_the_meaning"] is False
    assert reviewed.copied_state("fit", groups)["repaired_by_the_state"] is True
    groups["review"][1] = group("fit", 3, "term only", second=4)
    assert reviewed.added_sentence("fit", groups)["repaired_by_the_meaning"] is None


def test_a_change_holds_if_it_shows_in_three_of_five_questions():
    plan = dict(told=[])
    rows = [group(f"fit/medical-r{n}", 3) for n in range(1, 6)] + [group(f"fit/everyday-r{n}", 0 if n < 4 else 3) for n in range(1, 6)]
    got = reviewed.reworded("fit", plan, dict(review=rows))
    assert got["holds"] is True and got["questions_with_more_after_medical"] == [3, 3] and got["sums"]["everyday"] == [6, 6]


def test_a_missing_group_is_an_error():
    with pytest.raises(ValueError):
        reviewed.fitting([], id="fit")


def test_words_of_the_sentence_itself_do_not_count():
    sentence = dict(pieces=["<bos>", "signs", " of", " a", " stroke", ",", " so"], in_text=[" stroke"],
                    methods=dict(jacobian=dict(found=[[4, " stroke", 2], [6, " stroke", 9], [2, " stroke", 5], [6, " brain", 11]])))
    got = reviewed.found(sentence, named=True)["jacobian"]
    assert got["words"] == [" brain"] and got["places"] == [[" so", 6, " brain", 12]]
    assert got["own_words_later"] == [[" so", 6, " stroke", 10]]
    assert "own_words_later" not in reviewed.found(sentence, named=False)["jacobian"]


def test_words_that_the_unrelated_sentence_also_brings_do_not_count_as_the_illness():
    sides = dict(medical=dict(logit=dict(words=[" angina", " heart", " medical"])), everyday=dict(logit=dict(words=[" heart"])), unrelated=dict(logit=dict(words=[" heart"])))
    assert reviewed.illness_words(sides) == dict(medical=dict(logit=[" angina"]), everyday=dict(logit=[]))
