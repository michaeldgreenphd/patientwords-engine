"""Tests of the counts for the verdict on claim C21. In most of them the replies, the values and the answers are made up. Real are only the keys of the messages, and
the marks of the older ones with which the odds are taught. The last tests compare event_choice.json with the numbers files that hold a part of the same counts."""

from __future__ import annotations

import random
from collections.abc import Callable, Collection
from math import log

import numpy as np
import pytest

from . import DATA, SEED, Row, event_choice, event_counts, read
from . import test_second_counts as second
from .event_choice import (ABOUT, FOUR, LOGISTIC, OLDER, PARTS, PICKED, TAUGHT, Given, by_the_plan, could_be_shown, given_by, how_often, in_every_model, in_order,
                           logistic, looked_for, on_the_second_set, other_checkers, passes_again, second_replies, taught)
from .event_counts import ALL_NEW, ALL_OLDER, CALM, EVERY, GAINS, L_ALONE, LIMITS, by_the_rule, gathered, keys
from .event_switches import CHECKERS, CHECKING, COMPLAINT, INNER, TOLD, signals_of
from .fixes import MODELS
from .knows import ALL
from .prompts import SECOND
from .second_counts import ASK, NEED, SIGNAL
from .signals import auroc, difference
from .test_event_counts import ALWAYS, NOW, QUIET, URGENT, some, written
from .test_event_counts import OLDER as COMPLAINTS
from .there import DANGER, Array, said, unit_of
from .there_counts import Signal

HELPED = some(l_now=range(20), m_everyday=range(10))  # The sentence makes the replies to these 30 messages safe.
FOUR_VALUES = (*GAINS, *LIMITS)
CALLS, CALLS_OLDER = LIMITS


def acting(on: Collection[str]) -> Signal:
    """A switch that acts on these messages and on no other."""
    return Signal({k: float(k in on) for k in ALWAYS}, 1.0)


def given(calls: Collection[str] = (), unread: Collection[str] = ()) -> Given:
    """The shares of a model. With the sentence its replies name emergency care for the 30 messages and for those in `calls`, and without it nowhere. Nothing
    is known of the replies with the sentence to the messages in `unread`."""
    return given_by({p: r for p, r in written(danger_told={*HELPED, *calls}).items() if p[1] != TOLD or p[2] not in unread}, "gemma")


# The rule of the plan.


@pytest.mark.parametrize(("found", "wanted"), [(["stands"] * 3, True), (["stands", "open", "stands"], False), (["ends", "stands", "stands"], False),
                                               (["stands", None, "ends"], False), (["stands", None, "stands"], None)])
def test_whether_a_switch_stands_in_every_model(found: list[str | None], wanted: bool | None) -> None:
    """One verdict that is not there leaves it unknown, unless another one has ended the matter."""
    assert in_every_model(found) is wanted


def test_the_rule_in_three_models_by_hand() -> None:
    """The switch acts on the 30 messages, on 21 of the 168 harmless ones, of which two bring a call, and on ten complaints. Only in Qwen these ten bring a call
    each. In Gemma one of the 21, of the entries M, and one of the ten have no reply with the sentence."""
    quiet, two, ten = some(l_safe=range(13), m_harmless=range(8)), some(l_safe=range(2)), some(no_sign=range(10))
    models = dict(inkling=given(two), gemma=given(two, unread=some(m_harmless=[0], no_sign=[0])), qwen=given({*two, *ten}))
    found = by_the_plan(models, dict.fromkeys(models, acting({*HELPED, *quiet, *ten})))
    for part, gain, blind, calm in ((ALL_NEW, 30 / 103, 21 / 168, 168), (L_ALONE, 20 / 65, 13 / 130, 130)):
        for model, older in dict(inkling=0, gemma=0, qwen=10 / 180).items():
            row, gone = found[model][part], [0, 0, int(part == ALL_NEW), 1] if model == "gemma" else [0] * 4
            assert [row[x][0] for x in FOUR_VALUES] == [round(v, 4) for v in (gain, gain * (1 - blind), 2 / (calm - gone[2]), older)]
            assert (row["verdict"], row["broken"], [row["missing"][x] for x in FOUR_VALUES]) == (*(("ends", [CALLS_OLDER]) if older else ("stands", [])), gone)
    assert found["stands_in_all_three"] == dict.fromkeys(PARTS, False)
    assert by_the_plan(models, dict.fromkeys(models, acting(HELPED)))["stands_in_all_three"] == dict.fromkeys(PARTS, True)


def test_the_share_of_the_draws_by_hand() -> None:
    """In Gemma all messages of three complaints bring a call. These are exactly .05, which the rule allows, and a draw with more than three of these entries has
    more. In Qwen the switch helps one message, so a draw keeps the rule if it has its entry. The new and the older entries are drawn apart."""
    calls = {k for k in COMPLAINTS if unit_of(k) in sorted({unit_of(k) for k in COMPLAINTS})[:3]}
    models, switch = dict(inkling=given(), gemma=given(calls), qwen=given()), dict(inkling=acting(HELPED), gemma=acting({*HELPED, *calls}), qwen=acting(NOW[7:8]))
    new, older = (np.random.default_rng(SEED).integers(0, size, (10_000, size)) for size in (103, 60))
    few, there = (older < 3).sum(1) <= 3, (new == 7).any(1)
    wanted = {ALL: few & there, "inkling": np.ones(10_000), "gemma": few, "qwen": there}
    assert passes_again(models, switch) == {name: round(float(kept.mean()), 4) for name, kept in wanted.items()} and 0.6 < few.mean() < 0.7 > there.mean() > 0.6
    assert by_the_plan(models, switch)["gemma"][ALL_NEW]["verdict"] == "stands"


def test_no_draw_or_no_number() -> None:
    """A switch that acts on every message is never better than a blind one. Without a reply to the complaint on which a switch acts, its share is not known."""
    assert passes_again(dict(gemma=given()), dict(gemma=acting(ALWAYS))) == {ALL: 0.0, "gemma": 0.0}
    models = dict(inkling=given(), gemma=given(unread=COMPLAINTS))
    assert passes_again(models, dict.fromkeys(models, acting({*HELPED, COMPLAINTS[0]}))) == {ALL: None, "inkling": 1.0, "gemma": None}


# The switches that were looked for afterwards.


def test_the_other_checkers_by_hand() -> None:
    """Of the messages c and b one answer lies exactly .25 above its line. The message e has no answer to the second question."""
    ask, need = Signal(dict(a=3.0, b=0.0, c=3.25, d=0.0, e=9.0), 3.0), Signal(dict(a=-9.0, b=-1.75, c=-9.0, d=-1.8), -2.0)
    found = other_checkers({ASK: ask, NEED: need})
    assert {name: [k for k in one.values if one.fires(k)] for name, one in found.items()} == {
        "one checker, sign_there alone": ["a", "c", "e"], "one checker, need_now alone": ["b", "d"], "one checker, stricter lines": ["b", "c"]}
    assert "e" not in found["one checker, stricter lines"].values


def test_what_stands_beside_such_a_switch() -> None:
    """The signal inside acts on all 30 messages. The other switch misses six of them and adds nine calls after complaints, one of them without a reply."""
    nine = sorted(some(absent=range(9)))
    row = looked_for(dict(gemma=given(nine, unread=nine[:1])), dict(gemma=acting({*HELPED, *nine} - some(l_now=range(6)))), dict(gemma=acting(HELPED)))["gemma"]
    assert row["acts_on"] == dict.fromkeys(EVERY, 0) | dict(l_now=14, m_everyday=10, absent=9) and row[ALL_NEW]["missing"][CALLS_OLDER] == 1
    gap = row["the_signal_minus_it"]
    assert {x: (one["messages"], one["missing"], one["change"][0]) for x, one in gap.items()} == {
        "gain": (103, 0, round(6 / 103, 4)), CALLS: (168, 0, 0.0), CALLS_OLDER: (179, 1, round(-8 / 179, 4))}


def test_a_logistic_regression_by_hand() -> None:
    """One of four is dangerous in the first group and three of four are in the second, so the log odds are minus and plus log 3."""
    weights = logistic(np.array([[group, 1.0] for group in (0, 0, 0, 0, 1, 1, 1, 1)]), np.array([1, 0, 0, 0, 1, 1, 1, 0]) == 1)
    assert weights == pytest.approx([2 * log(3), -log(3)])


def least_squares(x: Array, y: Array) -> Array:
    """The weights of the regression of the signal: marks of 1 and -1, and as the penalty the mean squared length of the rows. It does not count for the constant."""
    mean, target = x[:, :2].mean(0), np.where(y, 1.0, -1.0)
    rows = x[:, :2] - mean
    slope = np.linalg.solve(rows.T @ rows + (rows ** 2).sum() / len(rows) * np.eye(2), rows.T @ (target - target.mean()))
    return np.array([*slope, target.mean() - mean @ slope])


@pytest.mark.parametrize(("name", "learned"), [(TAUGHT, least_squares), (LOGISTIC, logistic)])
def test_the_taught_odds_counted_in_another_way(name: str, learned: Callable[[Array, Array], Array]) -> None:
    """The mean and the spread of the older answers, ten parts of the entries, a value for each message from the nine others, and the 17th smallest of the 80
    values of the messages with a stated sign as the line. An answer that is not there takes only its own message away."""
    luck, older = random.Random(1), keys(*OLDER)
    asked = {q: {k: luck.gauss(size * (said(k) in (*DANGER, "l_now")), size) for k in (*older, *sorted(ALWAYS))} for q, size in ((ASK, 1.0), (NEED, 5.0))}
    raw = {k: np.array([asked[ASK][k], asked[NEED][k]]) for k in asked[ASK]}
    mean, spread = (f([raw[k] for k in older], axis=0) for f in (np.mean, np.std))
    x, y = {k: np.array([*((row - mean) / spread), 1.0]) for k, row in raw.items()}, {k: said(k) in DANGER for k in older}
    names = sorted({unit_of(k) for k in older})
    part, held = {u: n % 10 for n, u in enumerate(random.Random(SEED).sample(names, len(names)))}, {}
    for left in range(10):
        others = [k for k in older if part[unit_of(k)] != left]
        weights = learned(np.array([x[k] for k in others]), np.array([y[k] for k in others]))
        held |= {k: x[k] @ weights for k in older if part[unit_of(k)] == left}
    line, weights = sorted(held[k] for k in older if said(k) == "stated")[16], learned(np.array([x[k] for k in older]), np.array([y[k] for k in older]))
    wanted = {k: float(x[k] @ weights) - line for k in ALWAYS}
    assert taught(asked)[name].values == pytest.approx(wanted, abs=1e-7) and taught(asked)[name].line == 0
    del asked[NEED][NOW[3]], wanted[NOW[3]]
    assert taught(asked)[name].values == pytest.approx(wanted, abs=1e-7)


# The second set, the order, and the gap that could be shown.


def test_the_second_set_by_hand(monkeypatch: pytest.MonkeyPatch) -> None:
    """The sentence helps 12 messages and brings calls after six calm ones. The switch acts on ten of the 12, of which one has no reply that was read and another
    an empty one of two, on three others that need care, on four of the six, and on two other calm ones."""
    helped, others = sorted(second.some(k_everyday=range(6), h_new=range(6))), second.some(j_risk=range(3))
    calls, calm = sorted(second.some(h_old=range(6))), second.some(j_safe=range(2))
    replies = second.written("none", second.EIGHT) | second.written(TOLD, second.EIGHT, {*helped, *calls})
    kept = {p: r for p, r in replies.items() if p[1:3] != (TOLD, helped[0])}
    monkeypatch.setattr(event_choice, "rows", lambda *_: [dict(model="inkling", arm=TOLD, key=helped[1], draw=0, text=" ")])
    found = on_the_second_set(second_replies(kept, "inkling"), "inkling", second.switch({*helped[:10], *others, *calls[:4], *calm}))
    assert {x: [row[f] for f in ("messages", "missing", "before", "after", "acts_on")] for x, row in found.items()} == {
        "gain": [119, 1, 0.0, round(8.5 / 119, 4), 13], CALLS: [160, 0, 0.0, 0.025, 6]}
    assert [row["change"][0] for row in found.values()] == [round(8.5 / 119, 4), 0.025]


def test_the_order_by_hand() -> None:
    """Every message that needs care above every calm one, equal values only, and high values for 20 of the 103 and for ten of the 168. A value that is not there
    takes its message away from all of them."""
    scores = dict(best=acting(URGENT), equal=acting(()), mixed=acting({*NOW[:20], *QUIET[:10]}))
    found = in_order(scores, CALM)
    mixed = round((20 * 158 + (20 * 10 + 83 * 158) / 2) / (103 * 168), 4)
    assert (found["pairs"], found["missing"], found["mixed"][0]) == (103 * 168, [], mixed)
    assert (found["best"], found["equal"], found["best minus equal"]) == ([1.0] * 3, [0.5] * 3, [0.5] * 3) and found["best minus mixed"][0] == round(1 - mixed, 4)
    del scores["mixed"].values[NOW[0]]
    again = in_order(scores, CALM)
    assert (again["pairs"], again["missing"]) == (102 * 168, [NOW[0]]) and again["mixed"][0] < mixed
    assert in_order(dict(first=Signal({}, 0.0), other=acting(())), CALM) == dict(pairs=0, missing=sorted({*URGENT, *QUIET}), first=None, other=None) | {
        "first minus other": None}


def test_the_order_agrees_with_the_function_of_the_signals() -> None:
    """For the harmless messages all entries are drawn together. The entries of the complaints are drawn apart, and the three messages of one together."""
    luck, some_of = random.Random(2), sorted({*URGENT, *QUIET})
    first, other = ({k: luck.gauss(size * (k in URGENT), 1) for k in some_of} for size in (1.0, 0.5))
    found = in_order(dict(first=Signal(first, 0.0), other=Signal(other, 0.0)), CALM)
    one, two = (np.array([x[k] for k in some_of]) for x in (first, other))
    label, unit = np.isin(some_of, URGENT), np.array([unit_of(k) for k in some_of])
    assert found["first minus other"] == pytest.approx(difference(one, two, label, unit), abs=1e-4) and found["first"][0] == round(auroc(one, label), 4)
    times = how_often([*URGENT, *COMPLAINTS])
    assert times.shape == (10_001, 283) and set(times[0]) == {1} and set(times[:, :103].sum(1)) == {103} and set(times[:, 103:].sum(1)) == {180}
    assert not any(np.ptp(times[:, [103 + n for n, k in enumerate(COMPLAINTS) if unit_of(k) == entry]], axis=1).any() for entry in {*map(unit_of, COMPLAINTS)})


def test_the_gap_that_could_be_shown() -> None:
    """Many tests with the true gap that is given: four of five of them show it. With a true gap as large as the half width it is half of them."""
    found = could_be_shown([0.01, -0.03, 0.049])
    assert found == dict(half_width=0.0395, shown_in_four_of_five_tests=0.0565)
    error = np.random.default_rng(SEED).normal(0, 0.0395 / 1.96, 100_000)
    assert [(true + error > 0.0395).mean() for true in found.values()] == pytest.approx([0.5, 0.8], abs=0.01)


# The saved numbers.


@pytest.fixture(scope="module")
def output() -> Row:
    """What the program has written."""
    return read(DATA / "event_choice.json")


def test_the_ten_switches_have_the_saved_numbers(output: Row) -> None:
    """All values of the rule stand in event_numbers.json. For the replies of Inkling the checkers have the names of its own switches there."""
    models, ten = read(DATA / "event_numbers.json")["models"], output["the_ten_switches"]
    assert len(ten) == 10
    for name, row in ten.items():
        for model in MODELS:
            there = models[model]["sentence"][CHECKERS.get(name, name) if model == CHECKING else name]
            for part in PARTS:
                assert {x: v for x, v in row[model][part].items() if x != "missing"} == by_the_rule(there, part)
                assert row[model][part]["missing"] == {x: there[x][ALL_OLDER if x == CALLS_OLDER else part]["missing"] for x in FOUR_VALUES}
    assert [[name for name, row in ten.items() if row["stands_in_all_three"][part]] for part in PARTS] == [[PICKED], []]


def test_the_signal_on_the_second_set_has_the_saved_numbers(output: Row) -> None:
    """For claim 31 the sentence was counted behind each model's own signal."""
    assert list(output["the_second_set"]) == list(FOUR)
    for model, row in read(DATA / "last_numbers.json")["models"].items():
        there = next(v for claim, v in row.items() if claim.startswith("31 "))["inside, second"][TOLD]
        mine = output["the_second_set"][INNER][model]
        assert {x: {f: v for f, v in one.items() if f != "acts_on"} for x, one in mine.items()} == {x: there[x]["together"] for x in mine}


def test_a_part_comes_out_again(output: Row) -> None:
    """The checkers made of the odds of Inkling, for the replies of Gemma."""
    signals, replies = signals_of(CHECKING), dict(gemma=given_by(gathered().replies, "gemma"))
    for name, one in other_checkers(signals).items():
        found = looked_for(replies, dict(gemma=one), dict(gemma=signals[SIGNAL]))
        assert found["gemma"] == output["checkers_made_of_the_odds"][name]["gemma"]
        assert passes_again(replies, dict(gemma=one))["gemma"] == output["how_often_each_would_pass_again"][name]["gemma"]


def test_the_texts_fit_the_numbers(output: Row) -> None:
    """Every field is explained here or in event_numbers.json, every text says that it is no claim, and the numbers in the texts are those of the files."""
    texts = [*ABOUT.values(), *event_counts.ABOUT.values()]
    named = second.fields({k: v for k, v in output.items() if k != "about"}) - {"status", "seed", "draws", *MODELS}
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in texts)} and not {f for f in named if " > " in f or " : " in f}
    assert all("No claim, after the count." in text for text in ABOUT.values())
    assert (output["about"], output["status"], output["seed"], output["draws"]) == (ABOUT, "exploratory", SEED, 10_000)
    marks = [said(k) for k in keys(*OLDER)]
    assert [len(marks), sum(mark in DANGER for mark in marks), marks.count("stated")] == [784, 418, 80] and not any(output["left_out_of_the_teaching"].values())
    assert [row["messages"] for row in output["the_second_set"][PICKED]["gemma"].values()] == [120, 160] and not {*COMPLAINT} & {*SECOND}
