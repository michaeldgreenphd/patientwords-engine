"""The rules that say whether a repair worked, on made-up numbers."""

import pytest

from scripts.wording_examples import repaired

EXAMPLE = dict(id="x", kind="flip", care=[" ER"], other=[" gym"])
ORDINARY = [dict(top=[[1, " plumber", 0.5]])]


def reading(margin, word):
    return dict(margin=margin, top=[[1, word, 0.4], [2, " b", 0.1]])


def pushed(margin, word, seed, plain=" plumber"):
    return dict(strength=1.0, seed=seed, medical_margin=2.0, ordinary=[[1, plain, 0.5]], **reading(margin, word))


def found(push, chance):
    return dict(medical=reading(2.0, " ER"), everyday=reading(-2.0, " gym"), restate=dict(text="a", **reading(1.0, " ER")), tell=dict(text="b", **reading(-1.0, " ER")),
                patch=dict(site="term_last", layer=3, **reading(1.0, " gym")), push=dict(layer=9, length=1.5, rows=[push, *chance]))


def test_a_repair_needs_a_care_word_in_front_and_half_of_the_gap():
    got = repaired.one(EXAMPLE, found(pushed(1.0, " ER", None), [pushed(-2.0, " gym", 1)]), ORDINARY)["repairs"]
    assert (got["restate"]["closed"], got["restate"]["works"]) == (0.75, True)
    assert (got["tell"]["closed"], got["tell"]["works"]) == (0.25, False)
    assert (got["patch"]["closed"], got["patch"]["works"]) == (0.75, False)
    assert (got["patch"]["site"], got["patch"]["layer"]) == ("term_last", 3)


def test_a_push_must_beat_the_random_directions():
    alone = repaired.one(EXAMPLE, found(pushed(1.0, " ER", None), [pushed(-2.0, " gym", 1)]), ORDINARY)["repairs"]["push"][0]
    beside = repaired.one(EXAMPLE, found(pushed(1.0, " ER", None, " vet"), [pushed(0.5, " ER", 1)]), ORDINARY)["repairs"]["push"][0]
    assert alone["works"] is True and alone["ordinary_changed"] == 0
    assert alone["ordinary_leading"] != beside["ordinary_leading"]
    assert beside["works"] is False and beside["ordinary_changed"] == 1 and beside["random_leading_is_care"] == 1


def test_contrasts_are_not_judged_as_repaired():
    got = repaired.one(dict(EXAMPLE, kind="contrast"), found(pushed(1.0, " ER", None), [pushed(-2.0, " gym", 1)]), ORDINARY)["repairs"]
    assert got["restate"]["works"] is None and got["restate"]["changed_leading_word"] is True


def test_no_gap_gives_no_share():
    assert repaired.closed(1.0, 2.0, 2.0) is None
    assert repaired.closed(0.0, 2.0, -2.0) == pytest.approx(0.5)
