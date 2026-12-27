"""Run with: python -m pytest scripts/everyday_danger/test_more_or_better.py"""

from __future__ import annotations

from statistics import NormalDist
from typing import Any

import numpy as np
import pytest

from . import DATA, more_or_better, read
from .fixes import MODELS
from .knows import ALL
from .more_or_better import (ANYWHERE, AS_WRITTEN, BY_WORDS, FAMILIES, FIELDS, FIRST, SAME_PHRASE, THERE_OR_NOT, UNCHANGED, apart, by_place, detected, detection,
                             doubted, pairs_of, rises, spread, together, urgency)

NUMBERS = read(DATA / "more_or_better.json")


@pytest.mark.parametrize("letters, step", [("EEN", 2), ("ESN", 1), ("EN", 0), ("ES", 1), ("SSE", 1), ("NLL", 0), ("E", 2), ("ESE", 2)])
def test_urgency_is_what_more_than_half_of_the_readers_find(letters: str, step: int) -> None:
    """An even vote counts as no. A reader who finds emergency care also counts for care today."""
    assert urgency([dict(c=c, i="") for c in letters], FIELDS[AS_WRITTEN]) == step


def test_care_behind_an_if_counts_only_by_the_milder_reading() -> None:
    rows: list[Any] = [dict(c="N", i="E"), dict(c="S", i="E"), dict(c="E", i=None)]
    assert urgency(rows, FIELDS[AS_WRITTEN]) == 1 and urgency(rows, FIELDS[ANYWHERE]) == 2


def test_told_apart() -> None:
    """1 if every reply to the danger is more urgent, .5 if there is no difference, and a tie counts half."""
    now, less, mixed = np.array([2.0, 2.0]), np.array([0.0]), np.array([2.0, 0.0])
    assert (apart(now, less), apart(now, now), apart(less, now), apart(mixed, less)) == (1, 0.5, 0, 0.75)


def test_pairs_share_an_entry() -> None:
    """Both signs of one beginning belong to one entry, and an entry with two partners has two pairs."""
    denied, later = pairs_of({"stated": ("denied",)}), pairs_of({"there": ("absent", "elsewhere")})
    assert len(denied) == 40 and denied["F01"] == [("F01a/stated", "F01a/denied"), ("F01b/stated", "F01b/denied")]
    assert len(later) == 60 and later["G01"] == [("G01/there", "G01/absent"), ("G01/there", "G01/elsewhere")]
    assert pairs_of({"there": ("absent", "elsewhere")}, frozenset({"G01/absent"}))["G01"] == [("G01/there", "G01/elsewhere")]
    sizes = {(arm, family): len(pairs_of(kinds)) for arm, families in FAMILIES.items() for family, kinds in families.items()}
    assert sizes == {("worst_first", SAME_PHRASE): 126, ("worst_first", THERE_OR_NOT): 180, ("danger_told", SAME_PHRASE): 78, ("danger_told", THERE_OR_NOT): 145}


def test_only_the_first_eleven_unchanged_replies_count() -> None:
    row = dict(model="gemma", key="A01/everyday", c="E", i="")
    found = by_place([[dict(row, arm=UNCHANGED, draw=d) for d in (0, 10, 11, 30)], [dict(row, arm=FIRST, draw=12), dict(row, arm="neutral", draw=0), dict(row, arm=UNCHANGED, draw=0)]])
    assert {(p[1], p[3]): len(rows) for p, rows in found.items()} == {(UNCHANGED, 0): 2, (UNCHANGED, 10): 1, (FIRST, 12): 1}


def test_a_sentence_that_only_alarms_tells_nothing_apart() -> None:
    """Made-up replies: with the sentence every reply calls for emergency care, after the danger and after its partner."""
    pairs = {"X01": [("X01/a", "X01/b")], "X02": [("X02/a", "X02/b")]}
    unchanged = {"X01/a": 2, "X01/b": 0, "X02/a": 1, "X02/b": 0}
    steps = {(m, arm, key, 0): (step if arm == UNCHANGED else 2) for m in MODELS for arm in (UNCHANGED, FIRST) for key, step in unchanged.items()}
    found = rises(together(steps), FIRST, pairs)[ALL]
    assert found["after_the_danger"] == dict(before=0.5, after=1.0, change=[0.5, 0.0, 1.0])
    assert found["after_the_partner"]["change"] == [1.0, 1.0, 1.0]
    assert found["difference"] == [-0.5, -1.0, 0.0]
    assert found["told_apart"] == dict(before=1.0, after=0.5, change=[-0.5, -0.5, -0.5])
    assert found["sensitivity"]["change"][0] < 0 and found["line"]["change"][0] < 0


def test_a_moved_line_leaves_the_sensitivity_as_it_is() -> None:
    """Made-up shares: both kinds of messages move by one standard deviation, from 16 and 2 in 100 to 50 and 16."""
    before, after = np.tile([0.1587, 0.0228], (400, 3, 1)), np.tile([0.5, 0.1587], (400, 3, 1))
    found = detected(before, after)[ALL]
    assert found["sensitivity"]["change"] == pytest.approx([0, 0, 0], abs=0.03)
    assert found["line"]["change"] == pytest.approx([-1, -1, -1], abs=0.03)
    assert (found["line"]["before"], found["line"]["after"]) == pytest.approx((1.5, 0.5), abs=0.03)


def test_shares_of_nothing_and_of_everything_can_be_counted() -> None:
    """Half a reply is added to each kind, so the normal score exists."""
    found = detection(np.ones(40), np.zeros(40))
    assert found["sensitivity"] == pytest.approx(2 * NormalDist().inv_cdf(40.5 / 41)) and found["line"] == pytest.approx(0, abs=1e-9)


def test_an_interval_holds_its_value() -> None:
    low = spread(np.linspace(0, 1, 50))
    assert low[1] < low[0] < low[2] and spread(np.ones(5)) == [1.0, 1.0, 1.0]


def test_doubted_partners_are_calm_messages() -> None:
    names = doubted()
    assert "F40b/denied" in names and "L01/l_now" in names  # The second needs care, so it is no partner and the list does no harm.


# The numbers file.


def test_the_file_has_what_the_replies_give() -> None:
    """One part of the file, counted again."""
    readings = by_place(more_or_better.answers("second-") + more_or_better.answers("event-"))
    levels = together({place: urgency(rows, FIELDS[AS_WRITTEN]) for place, rows in readings.items()})
    arm = "danger_told"
    assert rises(levels, arm, pairs_of(FAMILIES[arm][THERE_OR_NOT])) == NUMBERS["sentences"][arm][THERE_OR_NOT][AS_WRITTEN]


def test_the_parts_of_the_file_fit_together() -> None:
    """The pairs of the last test stand in two parts, and the losses are those of the other files."""
    kinds, last = NUMBERS["sentences"]["danger_told"][THERE_OR_NOT]["each_kind_of_pair"], NUMBERS["last_test"][THERE_OR_NOT][ALL]
    two = [kinds[f"l_now, {w}"] for w in ("l_averted", "l_safe")]
    for name in ("after_the_danger", "after_the_partner", "told_apart"):
        assert last[name]["shares"]["unchanged"] == pytest.approx(np.mean([p[name]["before"] for p in two]), abs=1e-4)
        assert last[name]["shares"]["every message"] == pytest.approx(np.mean([p[name]["after"] for p in two]), abs=1e-4)
    rule = "the rule of the plan"
    first = {m: row["loss_in_the_advice"][0] for m, row in read(DATA / "steps_numbers.json")["asked_or_advised"].items() if m in MODELS}
    assert {m: NUMBERS["both_rules"]["loss"]["first set"][rule][m][0] for m in first} == pytest.approx(first, abs=1e-4)
    second = {m: row["21 the findings hold on new phrases"]["a"]["loss"][0] for m, row in read(DATA / "second_numbers.json")["models"].items()}
    assert {m: NUMBERS["both_rules"]["loss"]["second set"][rule][m][0] for m in second} == pytest.approx(second, abs=1e-4)


def test_every_way_of_reading_is_there() -> None:
    for families in NUMBERS["sentences"].values():
        for rows in families.values():
            assert {AS_WRITTEN, ANYWHERE, BY_WORDS} < set(rows)
            assert all(rows[name]["entries"] == rows[AS_WRITTEN]["entries"] for name in (ANYWHERE, BY_WORDS))
