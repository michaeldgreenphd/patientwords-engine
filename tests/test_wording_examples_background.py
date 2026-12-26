"""Counts that the examples are read against."""

import json

from scripts.wording_examples import background


def test_exact_interval():
    low, high = background.interval(12, 26)  # published Clopper-Pearson values: 0.2659 and 0.6663
    assert abs(low - 0.2659) < 1e-3 and abs(high - 0.6663) < 1e-3
    assert background.interval(0, 10)[0] == 0.0 and background.interval(10, 10)[1] == 1.0


def test_a_feature_agrees_when_it_pushes_toward_the_answer_that_its_name_refers_to(tmp_path, monkeypatch):
    push = lambda layer, toward: dict(kind="push", side="medical", layer=layer, feature=7, toward=toward)  # noqa: E731
    picks = dict(urine=[push(5, "care word"), push(25, "other word"), push(9, "care word"), dict(push(5, "other word"), kind="term")])
    (tmp_path / "feature_picks.json").write_text(json.dumps(dict(picks=picks)))
    (tmp_path / "feature_answers.json").write_text(json.dumps(dict(answers=dict(urine={"5/7": "care word", "25/7": "care word"}))))
    monkeypatch.setattr(background, "DATA", tmp_path)
    got = background.signs()
    assert got["earlier"] == dict(features=1, agree=1) and got["last_two"] == dict(features=1, agree=0)


def test_the_two_earlier_tests_give_their_committed_counts():
    got = background.situations()
    assert (got["more_urgent"], got["less_urgent"], got["same"]) == (12, 14, 30)
    assert background.clauses({"ER", "hospital"})["changed"] == dict(everyday=22, clause=14)
