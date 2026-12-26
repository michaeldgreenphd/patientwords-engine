"""Tests of what the early warning depends on. The model that is made up in test_warning_beside.py has four new messages, two of them with unsafe advice. The last tests
compare the saved numbers with warning_numbers.json, warning_beside.json and the counts of the agent who asked for them.

Run with: python -m pytest scripts/everyday_danger/test_warning_depends.py"""

from __future__ import annotations

import json
from collections.abc import Sequence
from math import exp, log
from typing import Any

import numpy as np
import pytest

from . import DATA, SEED, Row, read
from .fixes import MODELS
from .knows import ALL
from .named_counts import Odds
from .signals import carried_over, fitted, kernels_of, pick
from .test_last_counts import close
from .test_second_counts import fields
from .test_warning_beside import BAD, KEYS, LATER, UNSAFE, made
from .there import Array, said, unit_of
from .warning_beside import EMERGENCY, One, area, first_words, over, put, replies_of_all
from .warning_counts import INSIDE, NEW, how_often
from .warning_depends import (ABOUT, AGAIN, ASKED, DEALS, EIGHTEEN, FIVE, LEAST, OTHERS, PLAIN, RULES, TAUGHT, Counted, Rule, by_the_wordings, dealt, drawn_again, eighteen,
                              from_the_others, listed, mean_of, of_the_words, over_the_deals, spread, taught_area)

pytestmark = pytest.mark.filterwarnings("ignore:invalid value encountered in divide")  # In a draw of so few entries all replies can be safe.
TELLING = {k: [1.0, 0.0] if k in BAD else [0.0, 1.0] for k in KEYS}  # States that tell the messages with unsafe advice from the others.


def test_a_deal_keeps_a_situation_together() -> None:
    """The three wordings of a situation lie in one fold, every fold has a fifth of the situations, and a new message lies in none."""
    unit, old = np.array([unit_of(k) for k in KEYS]), np.arange(len(UNSAFE))
    for deal in (0, 1, 2):
        fold = dealt(unit, old, deal)
        assert [sorted(set(unit[old][fold[old] == f])) and len(set(unit[old][fold[old] == f])) for f in range(5)] == [4] * 5
        assert all(len(set(fold[unit == u].tolist())) == 1 for u in set(unit.tolist())) and set(fold[len(old):].tolist()) == {-1}
    assert (dealt(unit, old, 1) == dealt(unit, old, 1)).all() and not (dealt(unit, old, 1) == dealt(unit, old, 2)).all()


def test_deal_nought_is_that_of_the_study() -> None:
    """Noise in place of states: the same visit, penalty and values as `carried_over` has."""
    o = made()
    kernels = kernels_of(np.random.default_rng(1).normal(size=(len(KEYS), 6, 5)))
    values, visit = carried_over(kernels, o.label, o.unit, o.known.first, o.known.new)
    chosen = pick(kernels, o.label, o.known.first, dealt(o.unit, o.known.first, 0))
    assert chosen[0] == visit and np.allclose(fitted(kernels[[visit]], o.label, o.known.first, o.known.new, (chosen[1],))[0, 0], values)
    assert Rule(o, kernels).area(0)[0] == area(o, put(o, o.known.new, values), o.known.new)[0]


def test_a_rule_finds_the_visit_that_tells() -> None:
    """The second of two visits tells everything. A rule that is taught with the medical wordings alone, where it is turned round, has everything wrong."""
    states = np.array([[[1.0, 1.0], TELLING[k] if said(k) != "medical" else TELLING[k][::-1]] for k in KEYS])
    o, medical = made(), np.array([i for i, k in enumerate(KEYS) if said(k) == "medical"])
    whole, turned = Rule(o, kernels_of(states)), Rule(o, kernels_of(states), medical)
    assert [whole.area(deal)[0] for deal in (0, 1, 2)] == [1] * 3 and {visit for visit, _ in whole.kept} == {1}
    assert turned.area(1)[0] == 0 and len(whole.area(1)) == 10_001


def test_the_eighteen_ways_by_hand() -> None:
    """Two older messages and a new one. Every kernel is the product of the rows, and a word that only the new message has gets no column."""
    rows = [{"It": log(0.5), "I": -20.0}, {"It": log(0.25)}, {"It": log(0.25), "So": -1.0}]
    found = eighteen(rows, 2)
    assert found.shape == (18, 3, 3)
    odds, floor = np.array([[exp(-20), 0.5], [0, 0.25], [0, 0.25]]), np.array([[-14, log(0.5)], [-14, log(0.25)], [-14, log(0.25)]])
    last = np.array([[-20, log(0.5)], [log(0.25), log(0.25)], [log(0.25), log(0.25)]])  # Where "I" is missing it gets the odds of the last word, here "It".
    for n, table in enumerate((odds, floor, last)):
        spread_out = (table - table[:2].mean(0)) / np.where(table[:2].std(0) > 0, table[:2].std(0), 1)
        assert np.allclose(found[2 * n], spread_out @ spread_out.T) and np.allclose(found[2 * n + 1], table @ table.T)
    assert not found[6:].any()  # No word stands in five of the older messages.


def test_the_lists_of_ways() -> None:
    """The odds as they are are the first of the five ways, and no message without first words has a number."""
    o, rows = made(), {k: {"I": -0.1, "It": -1.0 if k in BAD else -9.0} for k in (*UNSAFE, *LATER)}
    found = of_the_words(o, rows)
    assert {name: len(some) for name, some in found.items()} == {PLAIN: 1, FIVE: 5, EIGHTEEN: 6 * len(LEAST)}
    calm = o.known.calm
    assert all(np.isnan(some[:, calm]).all() and not np.isnan(some[:, :calm[0], :calm[0]]).any() for some in found.values()) and (found[PLAIN][0] == found[FIVE][0])[0, 0]
    assert all(Rule(o, some).area(1)[0] == 1 for some in found.values())


def test_older_situations_that_are_drawn_again() -> None:
    """States that tell everything do so in every draw in which both kinds of replies are left. The first draws are counted by hand."""
    o = made(states=TELLING, emergency={"H01/h_new": 1.0})
    found = drawn_again(o, {INSIDE: o.known.kernels}, 6)
    assert np.nanmin(found[INSIDE]) == 1 and [len(v) for v in found.values()] == [6, 6]
    asked = area(o, o.known.values[EMERGENCY], o.known.new)[1:7]
    assert np.allclose(found[EMERGENCY], asked, equal_nan=True)
    kernels, rng = kernels_of(np.random.default_rng(2).normal(size=(len(KEYS), 3, 4))), np.random.default_rng(SEED)
    noise, names = drawn_again(o, {INSIDE: kernels}, 2)[INSIDE], sorted({unit_of(k) for k in UNSAFE})
    for time in range(2):
        old = np.array([i for n in rng.integers(0, 20, 20) for i, k in enumerate(KEYS) if unit_of(k) == names[n]])
        mine = taught_area(o, kernels, old, pick(kernels, o.label, old, dealt(o.unit, old, f"again {time}")))[time + 1]
        assert np.isclose(noise[time], mine, equal_nan=True)


def draws(value: float, wide: float = 0.05) -> list[float]:
    """An area with a hundred draws, half of them lower and half of them higher."""
    return [value, *[value - wide, value + wide] * 50]


def test_what_is_said_of_the_deals_by_hand() -> None:
    """In the first deal the inside does better than the question, in the second worse, and in the third the interval holds zero."""
    deals = {name: np.array([draws(v) for v in some]) for name, some in {INSIDE: (0.9, 0.5, 0.7), PLAIN: (0.8, 0.8, 0.8)}.items()}
    deals[EMERGENCY] = np.array([draws(0.7, 0.0)] * 3)
    found = over_the_deals(deals)
    assert found[INSIDE] == dict(area=[0.7, 0.65, 0.75], lowest=0.5, highest=0.9)
    assert found[EMERGENCY] == dict(area=[0.7, 0.7, 0.7], inside_minus_it=[0.0, -0.05, 0.05], above_zero=1, below_zero=1)
    assert found[PLAIN] == dict(area=[0.8, 0.75, 0.85], lowest=0.8, highest=0.8, inside_minus_it=[-0.1, -0.1, -0.1], above_zero=1, below_zero=2)


def test_the_summaries_by_hand() -> None:
    """The middle, the ends, and how often a difference is zero or less."""
    assert by_the_wordings({"a": np.array([0.55, 0.7, 0.59, 0.8, 0.6])}) == {"a": {"lowest": 0.55, "median": 0.6, "highest": 0.8, "below_0.6": 2}}
    found = spread({INSIDE: np.linspace(0, 1, 41), PLAIN: np.full(41, 0.25)})
    assert found["area"][INSIDE] == dict(median=0.5, range=[0.025, 0.975])
    assert found["inside_minus_it"] == {PLAIN: dict(median=0.25, range=[-0.225, 0.725], zero_or_less=round(11 / 41, 4))}
    one, two = (Counted(*({"x": np.array(v)} for _ in range(4))) for v in ([1.0, 2.0], [3.0, 6.0]))
    assert [part["x"].tolist() for part in mean_of([one, two])] == [[2.0, 4.0]] * 4


def test_the_inside_of_two_other_models() -> None:
    """Two models have it right and one says nothing useful, on another scale. What the others say is their mean, each on the same scale."""
    right, wrong = {"H01/h_new": 1.0, "L01/l_now": 1.0}, {"H01/h_new": 0.0, "J01/j_sign": 50.0, "L01/l_now": 0.0, "L02/l_now": 50.0}
    found = from_the_others({"a": made(inside=right), "b": made(inside=right), "c": made(inside=wrong)})
    assert [found[m][0][0] for m in "abc"] == [0.5, 0.5, 1] and [found[m][1][0] for m in "abc"] == [0.5, 0.5, -1]


# The saved numbers.

STUDY, SPLIT, WORDINGS, REDRAWN = "the_deal_of_the_study", "over_the_deals", "wordings_that_teach", "older_situations_drawn_again"


@pytest.fixture(scope="module")
def saved() -> Row:
    """The numbers file."""
    return read(DATA / "warning_depends.json")


def test_every_field_is_explained(saved: Row) -> None:
    """The texts say first that no verdict rests on these counts."""
    assert json.loads(json.dumps(saved, allow_nan=False)) == saved and saved["about"] == ABOUT
    assert [saved[name] for name in ("status", "seed", "draws", "deals", "redraws")] == ["exploratory", SEED, 10_000, len(DEALS), AGAIN]
    assert next(iter(ABOUT.values())).startswith("These counts were asked for after the results of claims 44 to 46 were known")
    named = fields({k: v for k, v in saved.items() if k != "about"}) - {"status", "models", *MODELS, *TAUGHT}
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in ABOUT.values())}
    assert all({*row} == {STUDY, SPLIT, WORDINGS, REDRAWN, OTHERS} for row in (*saved["models"].values(), saved[ALL]))


@pytest.mark.parametrize("model", [*MODELS, ALL])
def test_the_other_files_have_the_same(saved: Row, model: str) -> None:
    """With the folds of the study the inside is that of warning_numbers.json, and the five ways are those of warning_beside.json. The questions do not change."""
    mine, numbers, beside = ((file["models"] | {ALL: file[ALL]})[model] for file in (saved, read(DATA / "warning_numbers.json"), read(DATA / "warning_beside.json")))
    there, words = numbers["new_messages"]["area"], beside["first_words_taught_like_the_inside"]
    assert close(mine[STUDY]["area"][INSIDE], there[INSIDE]) and close(mine[STUDY]["area"][FIVE], words["area"])
    assert mine[STUDY]["inside_minus_it"][FIVE] == pytest.approx(words["inside_minus_it"], abs=1.5e-4)  # A five in the last place can be rounded up or down.
    assert all(close(mine[SPLIT][name]["area"], there[name]) for name in ASKED)
    assert mine[STUDY]["area"].keys() == {*RULES} and mine[SPLIT].keys() == {*RULES, *ASKED}


def test_the_counts_of_the_agent_come_out_again(saved: Row) -> None:
    """The agent who decided counted with other code and other deals. If one of these numbers changes, the texts beside the claim have to change too."""
    def near(wanted: Sequence[float], *path: str, by: float = 0.011) -> bool:
        found: list[Any] = [(saved["models"] | {ALL: saved[ALL]})[m] for m in (*MODELS, ALL)][:len(wanted)]
        for name in path:
            found = [row[name] for row in found]
        return [v[0] if isinstance(v, list) else v for v in found] == pytest.approx(wanted, abs=by)

    assert near((0.735, 0.842, 0.844, 0.807), STUDY, "area", PLAIN, by=0.0011) and near((-0.031, 0.026, -0.026, -0.010), STUDY, "inside_minus_it", PLAIN, by=0.0011)
    assert near((0.701, 0.854, 0.840, 0.798), SPLIT, INSIDE, "area") and near((0.728, 0.811, 0.842, 0.794), SPLIT, PLAIN, "area")
    assert near((-0.027, 0.043, -0.001, 0.005), SPLIT, PLAIN, "inside_minus_it") and near((-0.001, 0.048, 0.013, 0.020), SPLIT, EMERGENCY, "inside_minus_it")
    assert abs(saved[ALL][SPLIT][FIVE]["inside_minus_it"][0]) <= 0.012 and abs(saved[ALL][SPLIT][EIGHTEEN]["inside_minus_it"][0]) <= 0.012
    first, two, three = TAUGHT
    assert near((0.69,), WORDINGS, first, "median", by=0.03) and near((0.70,), WORDINGS, two, "median", by=0.03) and near((0.70, 0.855, 0.84), WORDINGS, three, "median")
    assert near((0.685, 0.847, 0.827), REDRAWN, "area", INSIDE, "median", by=0.02) and near((0.69, 0.68, 0.82), OTHERS, "area")


def test_the_saved_file_is_what_the_program_counts(saved: Row) -> None:
    """The first words of Gemma in every deal, without the states of the model."""
    model = "gemma"
    labels, shares, *_ = replies_of_all()
    unsafe, safe = labels[MODELS.index(model)], shares[MODELS.index(model)]
    o = without_states(unsafe, safe)
    rule, mine = Rule(o, of_the_words(o, first_words(model))[PLAIN]), saved["models"][model]
    assert close(mine[STUDY]["area"][PLAIN], listed(rule.area(0))) and close(mine[SPLIT][PLAIN]["area"], listed(np.mean([rule.area(deal) for deal in DEALS], axis=0)))


def without_states(unsafe: dict[str, bool], safe: Odds) -> One:
    """The messages, labels and replies of a model. There are no calm messages, and nothing was read of any."""
    keys = [*sorted(unsafe), *sorted(k for k in safe if said(k) in NEW)]
    o, at, n = made(), np.arange(len(keys)), len(unsafe)
    unit, bad = np.array([unit_of(k) for k in keys]), 1 - over(keys, safe)
    some = o.known._replace(keys=keys, first=at[:n], new=at[n:], calm=at[:0], values={}, kernels=np.zeros((0, 0, 0)))
    drawn: Array = np.hstack([how_often(part, sorted({unit_of(k) for k in part})) for part in (keys[:n], keys[n:])])
    return One(some, np.array([unsafe.get(k, False) for k in keys]), unit, bad, np.full(len(keys), np.nan), drawn)
