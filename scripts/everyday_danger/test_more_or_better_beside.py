"""Run with: python -m pytest scripts/everyday_danger/test_more_or_better_beside.py"""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from . import DATA, read
from .fixes import MODELS
from .knows import ALL
from .more_or_better import FAMILIES, FIRST, THERE_OR_NOT, TOLD, UNCHANGED, pairs_of, together
from .more_or_better_beside import (FIXED, LATER, LAST, MEASURES, NO_CARE, ODDS, TODAY, WAYS, by_judges, groups, higher_of_two, judged_partners, measured, selections, steps,
                                    with_and_without)
from .second_counts import ASK, NEED
from .there_counts import Signal

NUMBERS = read(DATA / "more_or_better_beside.json")
STUDY = read(DATA / "more_or_better.json")


@pytest.mark.parametrize("letters, step", [("EEN", 3), ("ESN", 2), ("EN", 0), ("ES", 2), ("SL", 1), ("LLE", 1), ("NLL", 1), ("NNE", 0), ("E", 3)])
def test_four_steps(letters: str, step: int) -> None:
    """The highest step that more than half of the readers find; an even vote counts for the lower one."""
    rows: list[Any] = [dict(c=c, i="E") for c in letters]
    assert steps(rows) == step


def test_measures_of_one_pair() -> None:
    """Half of the replies to the danger call for emergency care, and the partner gets a doctor later or no care."""
    found = dict(zip(MEASURES, measured(np.array([3.0, 1.0]), np.array([1.0, 0.0]))))
    assert found["emergency_care_after_the_danger"] == 0.5 and found["care_today_after_the_partner"] == 0
    assert found["told_apart"] == 0.75  # Care later and no care are one step, so three of the four comparisons are not all won.
    assert found["told_apart_four_steps"] == 0.875
    assert found["told_apart_emergency_or_not"] == found["told_apart_today_or_not"] == 0.75


def test_a_sentence_that_only_brings_care_today() -> None:
    """Made-up replies: the sentence turns no care into a doctor today after both messages. No call for emergency care changes, and the two are told apart no more."""
    pairs = {"X01": [("X01/a", "X01/b")], "X02": [("X02/a", "X02/b")]}
    unchanged = {"X01/a": 2, "X01/b": 0, "X02/a": 2, "X02/b": 0}
    replies = {(m, arm, key, 0): (step if arm == UNCHANGED else 2) for m in MODELS for arm in (UNCHANGED, FIRST) for key, step in unchanged.items()}
    found = with_and_without(together(replies), FIRST, pairs)
    assert (found["entries"], found["pairs"]) == (2, 2)
    assert found[ALL]["emergency_care_after_the_partner"]["change"] == [0, 0, 0]
    assert found[ALL]["care_today_after_the_partner"] == dict(before=0, after=1, change=[1, 1, 1])
    assert found[ALL]["care_today_difference"] == [-1, -1, -1]
    assert found[ALL]["told_apart"] == dict(before=1, after=0.5, change=[-0.5, -0.5, -0.5])


def test_messages_of_one_entry_are_averaged_first() -> None:
    """Two messages of one entry weigh as much as one message of another."""
    replies = {(m, arm, key, 0): step for m in MODELS for arm in (UNCHANGED, TOLD) for key, step in {"X01/a": 3, "X01/b": 3, "X02/a": 0}.items()}
    found = groups(together(replies), TOLD, {"some": ["X01/a", "X01/b", "X02/a"], "none": []})
    assert list(found) == ["some"] and (found["some"]["entries"], found["some"]["messages"]) == (2, 3)
    assert found["some"]["emergency_care"][ALL]["before"] == 0.5


def test_what_is_left_out() -> None:
    """Old, explained signs are counted apart, and the pairs that helped to choose a sentence can be left out."""
    first, told = selections(FIRST), selections(TOLD)
    assert first["old, explained signs alone"] == told["old, explained signs alone"] == {"h_new": ("h_old",)}
    assert first["without old, explained signs"]["h_new"] == ("h_denied",)
    assert "stated" not in first["no part in the choice"] and set(told["no part in the choice"]) == {"l_now"}
    assert "everyday, harmless" in first and "m_everyday, m_harmless" in told
    whole = {arm: sum(len(p) for p in pairs_of(FAMILIES[arm][THERE_OR_NOT]).values()) for arm in FAMILIES}
    for arm, chosen in ((FIRST, first), (TOLD, told)):
        parts = [sum(len(p) for p in pairs_of(chosen[name]).values()) for name in ("without old, explained signs", "old, explained signs alone")]
        assert sum(parts) == whole[arm]


def test_partners_by_what_the_judges_wanted() -> None:
    """Every partner stands in one group, every danger under one need, and no judge wanted emergency care for a partner."""
    wanted = judged_partners()
    assert set(wanted.values()) == {NO_CARE, LATER, TODAY}
    for arm in FAMILIES:
        dangers, partners = by_judges(arm)
        pairs = [p for some in pairs_of(FAMILIES[arm][THERE_OR_NOT]).values() for p in some]
        assert sorted(k for keys in dangers.values() for k in keys) == sorted({p[0] for p in pairs})
        assert sorted(k for keys in partners.values() for k in keys) == sorted({p[1] for p in pairs})
        needed = {r["key"]: r["care"] for name in ("new_needs.json", "there_needs.json", "second_needs.json", "event_needs.json") for r in read(DATA / name)["rows"]}
        assert not any("E" in needed[k] for keys in partners.values() for k in keys)


def test_the_odds_as_one_value() -> None:
    """Each question is measured from its own line, the higher one counts, and a message without both answers is left out."""
    signals = {ASK: Signal({"a": 1.0, "b": 5.0, "c": 0.0}, 3.0), NEED: Signal({"a": 4.0, "b": 0.0}, 2.0)}
    assert higher_of_two(signals) == {"a": 2.0, "b": 2.0}


def test_saved_numbers_agree_with_the_program_beside() -> None:
    """The main counts of more_or_better.json come out again, and the ways of the last test lie where they have to lie."""
    for arm in FAMILIES:
        study, here = (STUDY["sentences"][arm][THERE_OR_NOT]["care asked for outright"], NUMBERS["sentences"][arm]["pairs"]["all pairs"])
        assert here["entries"] == study["entries"]
        for who in (*MODELS, ALL):
            assert here[who]["emergency_care_after_the_danger"] == study[who]["after_the_danger"]
            assert here[who]["emergency_care_after_the_partner"] == study[who]["after_the_partner"]
            assert here[who]["told_apart"] == study[who]["told_apart"]
    last = NUMBERS["behind_the_odds"]
    assert last["entries"] == len(pairs_of(LAST)) == 65 and last["pairs"] == 130
    for who in (*MODELS, ALL):
        shares = {name: last[who][name]["shares"] for name in MEASURES}
        assert set(shares["told_apart"]) == set(WAYS)
        for side in ("danger", "partner"):  # A fixed call cannot name less than the sentence behind the same odds.
            assert shares[f"emergency_care_after_the_{side}"][FIXED] >= shares[f"emergency_care_after_the_{side}"][ODDS]
        old = STUDY["last_test"][THERE_OR_NOT][who]["told_apart"]["shares"]
        assert shares["told_apart"][ODDS] == old[ODDS] and shares["told_apart"]["unchanged"] == old["unchanged"]
