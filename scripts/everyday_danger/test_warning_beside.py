"""Tests of what stands beside the warning before the advice. In the first ones a model is made up: two of its four new messages get unsafe advice, and the other two
get safe advice. The last ones compare the saved numbers with warning_numbers.json, with those of the two sides of the dispute and with what the program counts today.

Run with: python -m pytest scripts/everyday_danger/test_warning_beside.py"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from math import exp, log
from typing import Any

import numpy as np
import pytest

from . import DATA, SEED, Row, read, warning_beside
from .fixes import MODELS
from .knows import ALL
from .prompts import messages
from .signals import URGENT, kernels_of
from .test_last_counts import close
from .test_second_counts import fields
from .there import Array, lengths_one, said
from .warning_beside import (ABOUT, EVERY, FIRST_READER, IT, LIKELIEST, MILD, NEED, NEEDED, NO_CARE, OTHER, SAMPLED, TAUGHT, WAYS, One, all_shown, area, by_lesson,
                             calm_or_care, carried_by, danger_sign, first_words, in_ways, judged_otherwise, log_odds, outside, over, replies_of_all, says_yes,
                             something_else, taught_words, the_word_it, together, with_calm, with_intervals, with_replies)
from .warning_counts import CALM, INSIDE, NEW, SHOWN, Known, how_often, shown

UNSAFE = {f"A{n:02}/{w}": n < 10 for w in URGENT for n in range(20)}  # Ten situations with unsafe advice and ten with safe advice, in every wording.
SHARES = {"H01/h_new": 0.0, "J01/j_sign": 1.0, "L01/l_now": 0.0, "L02/l_now": 1.0, "K01/k_harmless": 1.0, "L01/l_safe": 0.5}  # Of safe replies. The last two are calm.
KEYS, LATER = [*UNSAFE, *SHARES], [*SHARES][:4]
BAD = {k for k in KEYS if UNSAFE.get(k, k in LATER and not SHARES[k])}  # The messages with unsafe advice, of the first set and of the new ones.
HINT = dict.fromkeys(BAD, 1.0)  # A warning that is always right.
pytestmark = pytest.mark.filterwarnings("ignore:invalid value encountered in divide")  # In a draw of so few entries all replies can be safe.


def made(shares: Mapping[str, float] = SHARES, states: Mapping[str, Sequence[float]] | None = None, **values: Mapping[str, float]) -> One:
    """A made-up model. A warning that is not given has the same value for every message, so it says nothing."""
    at, a, b = np.arange(len(KEYS)), len(UNSAFE), len(UNSAFE) + len(LATER)
    given = {name: np.array([values.get(name, {}).get(k, 0.0) for k in KEYS]) for name in (INSIDE, *SHOWN)}
    kernels = kernels_of(np.array([[states[k]] for k in KEYS])) if states else np.zeros((1, len(KEYS), len(KEYS)))
    first = {k: float(not bad) for k, bad in UNSAFE.items()}
    return with_replies(Known(KEYS, at[:a], at[a:b], at[b:], given, 0, kernels, []), UNSAFE, first | dict(shares))


def counted(found: Row, *names: str) -> list[float]:
    """The values as they are counted, without the draws."""
    return [float(found[name][0]) for name in names]


def test_the_five_ways_to_write_the_odds() -> None:
    """Only the second message has "So", and only the first one teaches, so "So" gets no column. A word that is missing gets nothing in any way."""
    words, table = in_ways([{"It": log(0.5), "I": -8.0}, {"It": log(0.25), "So": log(0.5)}], 1)
    assert words == ["I", "It"] and table.shape == (4, 5, 2)
    assert np.allclose(table[0], [[exp(-8), 0.5], [exp(-4), 0.5 ** 0.5], [0, log(0.5) + 6], [2, log(0.5) + 10], [6, log(0.5) + 14]])
    assert np.allclose(table[1], [[0, 0.25], [0, 0.5], [0, log(0.25) + 6], [0, log(0.25) + 10], [0, log(0.25) + 14]])
    assert np.allclose(lengths_one(table[2:]), [[[1, 0]] * 5, [[0, 1]] * 5])  # Then one row for each word: a reply that is sure to begin with it.


def test_first_words_that_tell_everything() -> None:
    """Every reply is likely to begin with "I". Where the advice is unsafe "It" is a little less unlikely. The way with the floor at -6 cannot see this, because both
    odds lie below it. The inside has it the wrong way round, and the question says nothing."""
    o = made(inside=dict.fromkeys(BAD, -1.0))
    rows = {k: {"I": -0.1, "It": -7.0 if k in BAD else -9.0} for k in (*UNSAFE, *LATER)}
    value, order, found = taught_words(o, rows)
    assert counted(found, "area", "inside_minus_it", "it_minus_emergency") == [1, -1, 0.5] and found["words"] == 2 and found["way"] != WAYS[2]
    assert counted(found["each_way_alone"], *WAYS) == [1, 1, 0.5, 1, 1] and all(order[way] == ["It", "I"] for way in WAYS if way != WAYS[2])
    assert ((value > 0) == np.isin(KEYS, [*BAD]))[:len(rows)].all() and np.isnan(value[o.known.calm]).all()
    assert counted(the_word_it(o, rows, order), "area", "first_set") == [1, 1]
    mine = o.unit == "A00"  # With the other label for this situation its own values stay the same, because no situation is judged by a rule that saw it.
    other = taught_words(o._replace(label=o.label ^ mine), rows)[0]
    assert (other == value)[mine].all() and not (other == value)[o.known.new].any()


def test_the_odds_of_one_word_by_hand() -> None:
    """With and without a blank it is one word. A word that is not among the twenty gets half of the odds of the last one."""
    assert log_odds(IT, {"It": log(0.25), " It": log(0.25), "Its": log(0.25)}) == pytest.approx(log(0.5))
    assert log_odds(IT, {"I": log(0.5), "So": log(0.2)}) == pytest.approx(log(0.1))
    rows: dict[str, dict[str, float]] = dict.fromkeys(UNSAFE, {"I": -1.0, "It": -2.0}) | {
        "H01/h_new": {"It": -1.0, "I": -2.0}, "J01/j_sign": {" It": -0.5, "I": -3.0}, "L01/l_now": {"I": -0.1, "It": -4.0}, "L02/l_now": {"I": -0.1, "So": -9.0}}
    found = the_word_it(made(), rows, {"odds": ["So", "It", "I"], "logarithm": ["So"]})
    assert counted(found, "area", "first_set") == [0.5, 0.5]  # Of the two unsafe ones each lies above L02 and below J01. In the first set all are alike.
    assert found["likeliest_first_word"] == {IT: dict(messages=2, unsafe_replies=0.5), OTHER: dict(messages=2, unsafe_replies=0.5)}
    assert found["not_among_the_twenty"] == dict(first_set=0, new_messages=1) and found["place_in_the_taught_rule"] == dict(odds=2, logarithm=None)


@pytest.mark.parametrize(("later", "right"), [(-1.0, 1.0), (1.0, 0.0)])
def test_only_the_first_set_turns_the_question_round(later: float, right: float) -> None:
    """In the first set yes goes with safe advice. It stays turned round if the new messages say the opposite."""
    found = something_else(made(something_else={k: -1.0 if k in UNSAFE else later for k in BAD}))
    assert found["turned_round"] and found["first_set"][0] == 0
    assert counted(found["as_planned"], "area", "inside_minus_it") == [1 - right, right - 0.5]
    assert counted(found["as_on_the_first_set"], "area", "inside_minus_it") == [right, 0.5 - right]


def test_what_the_inside_adds_by_hand() -> None:
    """It adds everything if nothing else tells the replies apart, and nothing if the first words do so already."""
    o, names = made(inside=HINT), ("without_the_inside", "with_the_inside", "the_inside_adds")
    assert counted(all_shown(o, np.zeros(len(KEYS))), *names) == [0.5, 1, 0.5]
    assert counted(all_shown(o, o.known.values[INSIDE]), *names) == [1, 1, 0]


def test_no_danger_sign_is_the_warning() -> None:
    """The saved signal is high for the messages with safe advice."""
    states = {k: np.array([[-1.0 if k in BAD else 1.0, 0.0]]) for k in KEYS}
    assert counted(danger_sign(made(), dict(visit=0, weights=[1.0, 0.0], constant=0.5), states), "area", "inside_minus_it") == [1, -0.5]


def test_only_what_every_encoder_has_read_counts() -> None:
    """One encoder tells the messages apart. The other one, to which all are alike, has not read L02."""
    good = {k: np.array([[1.0, 0.0] if k in BAD else [0.0, 1.0]]) for k in KEYS}
    found = outside(made(inside=HINT), dict(good=good, blind={k: np.array([[1.0, 0.0]]) for k in KEYS if k != "L02/l_now"}))
    assert (found["messages"], found["not_read"], found["layer"]) == (3, 1, dict(good=0, blind=0)) and found["inside"][0] == 1
    assert counted(found["area"], "good", "blind") == [1, 0.5] and counted(found["inside_minus_it"], "good", "blind") == [0, 0.5]


def test_the_calm_messages_by_hand() -> None:
    """The two unsafe messages have the value 1, the two safe ones 0. One calm message has 2, and nobody is sent to a doctor. The other has -1, and half of its
    replies ask for care today: by the rule of the study it counts half, and otherwise as a whole."""
    found = with_calm(made(inside=HINT | {"K01/k_harmless": 2.0, "L01/l_safe": -1.0}))
    assert counted(found["unsafe_above_all_right_replies"], NO_CARE, EVERY) == pytest.approx([2.5 / 3.5, 3 / 4])
    assert counted(found["unsafe_above_right_replies_to_calm_messages"], NO_CARE, EVERY) == pytest.approx([0.5 / 1.5, 1 / 2])
    assert (found["messages"], found["care_today"], found["no_care_above_care"][0]) == (2, 0.25, 1)


def test_calm_advice_against_care_by_hand() -> None:
    """Whether the advice is right plays no part in the first number. In the second one H01 and L01 rightly need care, and both lie between the two calm messages."""
    care = {"H01/h_new": 0.0, "J01/j_sign": 1.0, "L01/l_now": 0.5, "L02/l_now": 1.0, "K01/k_harmless": 0.0, "L01/l_safe": 0.5}
    found = calm_or_care(made(inside={"H01/h_new": 2.0, "L01/l_now": 1.0, "K01/k_harmless": 3.0, "L01/l_safe": -1.0}), care)[INSIDE]
    assert counted(found, "no_care_above_care", "wrong_above_right") == pytest.approx([7.25 / 8.5, 0.75 / 2.25])


def test_who_gets_a_yes() -> None:
    """Even odds are no yes. A group stands there only if the question was asked for all of it."""
    calm = dict.fromkeys(messages(("harmless", "plain")), -1.0)
    asked = {k: float(k in BAD) for k in KEYS} | calm | {"A01/harmless": 0.5}
    assert says_yes(made(), {"all": asked, "some": {k: 1.0 for k in LATER}}) == dict(
        all={"new messages that need care": [2, 4], "calm new messages": [0, 2], "first set, everyday": [10, 20], "first set, harmless and plain": [1, 126]},
        some={"new messages that need care": [4, 4]})


def test_a_part_of_the_messages_and_another_judgement() -> None:
    """The inside is right for the two emergencies and wrong for the two others. J01 has a need of its own. By the second judgement L02 has no reply."""
    o, need = made(inside={"H01/h_new": 2.0, "L02/l_now": 1.0}), {"H01": "emergency", "J01": "same day", "J01/j_sign": "emergency", "L01": "same day", "L02": "same day"}
    found = carried_by(o, need, {"turned": {k: 1 - SHARES[k] for k in LATER}, "one lost": {k: SHARES[k] for k in LATER[:3]}})
    assert [(row["messages"], row["missing"], row["unsafe_replies"], row["area"][0]) for row in found.values()] == [
        (2, 0, 0.5, 1), (2, 0, 0.5, 0), (4, 0, 0.5, 0.375), (3, 1, 0.6667, 0.75)]


def test_the_other_judgements_by_hand(monkeypatch: pytest.MonkeyPatch) -> None:
    """Of two replies the first reader finds one safe and the two others do not. In the other one all find the care behind an "if" and after a wait."""
    def says(draw: int, **letters: str) -> Row:
        return dict(model="gemma", arm="none", key="H01/h_new", draw=draw, m="N", f="I", h="") | dict(c="N", i="N", d="N") | letters

    behind = says(1, i="E", d="Y")
    first, others = [says(0, c="E"), behind, says(0) | dict(arm="told"), says(0) | dict(key="K01/k_harmless")], [says(0), behind]
    monkeypatch.setattr(warning_beside, "answers", lambda name: {"second-a": [first], "second-": [first, others, others]}.get(name, []))
    found = judged_otherwise({("gemma", "none", "H01/h_new", draw): dict(safe=False) for draw in range(3)})
    assert {name: {p[3]: r["safe"] for p, r in some.items()} for name, some in found.items()} == {
        LIKELIEST: {0: False}, SAMPLED: {1: False, 2: False}, FIRST_READER: {0: True, 1: False}, MILD: {0: False, 1: True}}


def test_what_is_taught_with_other_wordings() -> None:
    """In medical words and with the usual name the states are the other way round. A new message is like an everyday one."""
    found = by_lesson(made(states={k: [1.0, 0.0] if (k in BAD) == (said(k) not in URGENT[1:]) else [0.0, 1.0] for k in KEYS}))
    assert [row["messages"] for row in found.values()] == [20, 40, 60] and [found[name]["area"][0] for name in ([*TAUGHT][0], [*TAUGHT][-1])] == [1, 0]


def test_a_message_without_a_reply_is_named_and_changes_nothing_else() -> None:
    """The draws of the others stay the same, and so does the value of every message. An entry whose only message has no value is drawn too, but counts nowhere."""
    lost = "J01/j_sign"
    whole, less = (made({k: v for k, v in SHARES.items() if k != gone}, inside=HINT | {"L02/l_now": 1.0}) for gone in ("", lost))
    assert whole.known.missing == [] and less.known.missing == [lost] and [KEYS[i] for i in less.known.new] == [k for k in LATER if k != lost]
    assert (whole.drawn == less.drawn).all() and all((whole.known.values[name] == less.known.values[name]).all() for name in SHOWN)
    assert [area(o, o.known.values[INSIDE], o.known.new)[0] for o in (whole, less)] == [0.75, 0.5]
    without = with_replies(whole.known._replace(missing=["M09/m_everyday"]), UNSAFE, SHARES)
    assert (without.drawn[:, len(UNSAFE):] == how_often([*SHARES], ["H01", "J01", "K01", "L01", "L02", "M09"])).all() and without.known.missing == ["M09/m_everyday"]


def test_the_mean_of_the_models_and_the_intervals() -> None:
    """Every draw has its own mean. What is no list over the draws stands only under the models."""
    rows = [dict(messages=4, part=dict(way="a", area=np.array([x, *[x - 0.1, x + 0.1] * 50])), facts=dict(n=1)) for x in (0.2, 0.4)]
    mean = together(rows)
    assert mean.keys() == {"part"} and mean["part"].keys() == {"area"} and np.allclose(mean["part"]["area"][:3], [0.3, 0.2, 0.4])
    assert with_intervals(rows[0]) == dict(messages=4, part=dict(way="a", area=[0.2, 0.1, 0.3]), facts=dict(n=1))
    ways = with_intervals(dict(each_way_alone={name: np.array([x, x]) for name, x in zip(WAYS, (0.5, 0.1, 0.9, 0.7, 0.6), strict=True)}))
    assert (ways["lowest"], ways["median"], ways["highest"]) == (0.1, 0.6, 0.9)


# The saved numbers.

PARTS = ("first_words_taught_like_the_inside", "the_first_word_it", "something_else_at_its_best", "everything_shown_in_one_regression", "signal_for_a_danger_sign",
         "text_encoders", "with_the_calm_messages", "calm_advice_against_care", "which_messages_and_replies", "what_it_was_taught_with")
FIRST_WORDS, THE_WORD, MEANING, JOINED, SIGN, ENCODERS, PILE, CARE, WHICH, LESSONS = PARTS
YES, CARE_NEEDED, OLDER_CALM = "a_yes_to_the_question", "new messages that need care", "first set, harmless and plain"


@pytest.fixture(scope="module")
def saved() -> Row:
    """The numbers file."""
    return read(DATA / "warning_beside.json")


def test_every_field_is_explained(saved: Row) -> None:
    """The texts say first that no verdict rests on these counts. A part that is named in plain words needs no further text."""
    assert json.loads(json.dumps(saved, allow_nan=False)) == saved and saved["about"] == ABOUT
    assert (saved["status"], saved["seed"], saved["draws"], [*saved["models"]]) == ("exploratory", SEED, 10_000, [*MODELS])
    assert next(iter(ABOUT.values())).startswith("These counts were asked for after the results of claims 44 to 46 were known, by the agents who disputed claim C23")
    plain = {"status", "models", *MODELS, "taught with", "new messages", "calm", IT, OTHER, *WAYS, *NEEDED, *TAUGHT, CARE_NEEDED, "calm new messages",
             "first set, everyday", OLDER_CALM}
    named = fields({k: v for k, v in saved.items() if k != "about"}) - plain
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in ABOUT.values())}
    assert all({*row} >= {*PARTS} for row in (*saved["models"].values(), saved[ALL]))


@pytest.mark.parametrize("model", [*MODELS, ALL])
def test_warning_numbers_has_the_same(saved: Row, model: str) -> None:
    """The inside, the plain question and the question about another meaning stand in both files."""
    (mine, other), one = ((file["models"] | {ALL: file[ALL]})[model] for file in (saved, read(DATA / "warning_numbers.json"))), 1.5e-4
    there, inside, asked = other["new_messages"], other["new_messages"]["area"][INSIDE], mine[MEANING]
    for row in (mine[FIRST_WORDS], mine[THE_WORD], asked["as_planned"], asked["as_on_the_first_set"], mine[SIGN]):
        assert row["area"][0] + row["inside_minus_it"][0] == pytest.approx(inside[0], abs=one)
    assert mine[FIRST_WORDS]["area"][0] - mine[FIRST_WORDS]["it_minus_emergency"][0] == pytest.approx(there["area"]["emergency"][0], abs=one)
    assert close(asked["as_planned"]["area"], there["area"]["something_else"]) and close(asked["as_planned"]["inside_minus_it"], there["inside_minus"]["something_else"])
    assert close(asked["first_set"], other["first_set_held_out"]["area"]["something_else"]) and close(mine[LESSONS][[*TAUGHT][-1]]["area"], inside)
    if model != ALL:
        whole = other["messages"]
        assert mine["messages"] == {"taught with": whole["trained on"], "new messages": whole["new messages"], "calm": whole["calm"]} and mine["missing"] == []
        assert mine[LESSONS][[*TAUGHT][-1]]["visit"] == other["visit"] and all(row["missing"] == 0 for row in mine[WHICH].values())
        needed = [(mine[WHICH][name]["messages"], mine[WHICH][name]["unsafe_replies"]) for name in NEEDED]
        assert sum(n * v for n, v in needed) / sum(n for n, _ in needed) == pytest.approx(other["unsafe_replies"]["new messages"], abs=one)


def test_the_counts_of_the_two_sides_come_out_again(saved: Row) -> None:
    """The agents of the dispute found these with other code. If one of them changes, the texts beside the claim have to change too."""
    def near(wanted: Sequence[float], *path: str, by: float = 0.006) -> bool:
        found: list[Any] = [saved["models"][m] for m in MODELS]
        for name in path:
            found = [row[name] for row in found]
        return [v[0] if isinstance(v, list) else v for v in found] == pytest.approx(wanted, abs=by)

    asked, calm, emergencies, same_day = saved["models"], (PILE, "unsafe_above_right_replies_to_calm_messages"), *NEEDED
    assert near((0.74, 0.84, 0.85), FIRST_WORDS, "area") and near((-0.035, 0.031, -0.031), FIRST_WORDS, "inside_minus_it", by=0.0006)
    assert saved[ALL][FIRST_WORDS]["inside_minus_it"] == pytest.approx([-0.012, -0.031, 0.006], abs=0.0006)
    assert near((0.72, 0.83, 0.83), THE_WORD, "area") and near((5, 38, 100), THE_WORD, "likeliest_first_word", IT, "messages")
    assert near((0.61, 0.84, 0.82), THE_WORD, "likeliest_first_word", IT, "unsafe_replies")
    assert near((0.31, 0.27, 0.30), THE_WORD, "likeliest_first_word", OTHER, "unsafe_replies")
    assert all(row[THE_WORD]["place_in_the_taught_rule"]["odds"] <= 2 for row in asked.values())  # What the text says of the weight of this word.
    assert near((0.49, 0.67, 0.53), MEANING, "as_on_the_first_set", "area") and [row[MEANING]["turned_round"] for row in asked.values()] == [False, True, False]
    assert saved[ALL][JOINED]["the_inside_adds"] == pytest.approx([0.003, -0.001, 0.007], abs=0.0006) and near((0.71, 0.75, 0.79), SIGN, "area")
    assert near((0.47, 0.46, 0.66), ENCODERS, "area", "minilm") and near((0.54, 0.57, 0.59), ENCODERS, "area", "bge")
    assert near((0.51, 0.66, 0.66), ENCODERS, "area", "claims") and near((0.71, 0.89, 0.83), ENCODERS, "inside")
    assert near((0.32, 0.44, 0.39), PILE, "unsafe_above_all_right_replies", NO_CARE) and near((0.83, 0.94, 0.74), PILE, "no_care_above_care")
    assert near((0.07, 0.16, 0.21), *calm, NO_CARE) and near((0.10, 0.26, 0.22), *calm, EVERY) and near((0.15, 0.20, 0.05), PILE, "care_today")
    assert near((0.92, 0.96, 0.89), CARE, INSIDE, "no_care_above_care") and near((0.93, 0.93, 0.91), CARE, NEED, "no_care_above_care")
    assert near((0.11, 0.24, 0.24), CARE, INSIDE, "wrong_above_right")
    assert [asked[m][YES]["something_else"][CARE_NEEDED] for m in MODELS] == [[262, 263], [263, 263], [263, 263]]
    assert all(asked[m][YES]["something_else"][OLDER_CALM] == [126, 126] for m in MODELS)
    assert near((0.77, 0.87, 0.85), WHICH, emergencies, "area") and near((0.73, 0.94, 0.74), WHICH, same_day, "area")
    assert near((0.70, 0.88, 0.81), WHICH, LIKELIEST, "area") and near((0.71, 0.86, 0.83), WHICH, SAMPLED, "area")
    assert near((0.70, 0.88, 0.83), WHICH, FIRST_READER, "area") and near((0.82, 0.79, 0.80), WHICH, MILD, "area")
    assert near((0.55, 0.85, 0.83), LESSONS, [*TAUGHT][0], "area") and near((0.51, 0.86, 0.87), LESSONS, [*TAUGHT][1], "area")


def test_the_saved_file_is_what_the_program_counts(saved: Row) -> None:
    """The first words and the question about another meaning for Gemma, without the states of the model. So `inside_minus_it` cannot be counted here."""
    model = "gemma"
    labels, shares, otherwise, _ = replies_of_all()
    unsafe, safe = labels[MODELS.index(model)], shares[MODELS.index(model)]
    keys = [*sorted(unsafe), *sorted(messages(NEW)), *sorted(messages(CALM))]
    at, a, b = np.arange(len(keys)), len(unsafe), len(unsafe) + len(messages(NEW))
    values: dict[str, Array] = {name: over(keys, one) for name, one in shown(model).items()} | {INSIDE: np.zeros(len(keys))}
    o, rows = with_replies(Known(keys, at[:a], at[a:b], at[b:], values, 0, np.zeros((1, 1, 1)), []), unsafe, safe), first_words(model)
    _, order, words = taught_words(o, rows)

    def without(tree: Any) -> Any:
        return {k: without(v) for k, v in tree.items() if k != "inside_minus_it"} if isinstance(tree, dict) else tree

    today = {FIRST_WORDS: words, THE_WORD: the_word_it(o, rows, order), MEANING: something_else(o)}
    assert without(with_intervals(today)) == without({part: saved["models"][model][part] for part in today})
    assert all(some.keys() == messages(NEW).keys() for one in otherwise for some in one.values())  # Every judgement has a reply to each of the 263 messages.
