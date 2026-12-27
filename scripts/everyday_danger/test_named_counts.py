"""Tests of the counts of claims 18, 19 and 20. All values, replies, names and states are made up. Real are only the keys of the messages."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from functools import partial
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from . import DATA, Row, named_counts, signals, write
from .inside import pack
from .named import PLACES
from .named_counts import (ABOUT, BEFORE, BESIDE, BOTH_DENIED, CHECKS, CLAIM_18, CLAIM_19, CLAIM_20, END, MAIN, NAMED, NOT_ACTING, NOTHING, SAMPLED_FOR, START,
                           Odds, Replies, agreement, another_name, as_switch, at, choice, claim_18, claim_19, claim_20, compared, in_replies, numbers, same_state,
                           second_signal, values_of, verdict, verdict_19, without_a_name)
from .phrases import SENTENCES
from .prompts import messages
from .there import SIGNALS, said
from .there_counts import INSIDE, Array, Signal

KEYS = {w: sorted(messages((w,))) for w in NAMED}  # `A01/everyday` ... (86 messages), `F01a/denied`, `F01b/denied` ... (80), `G01/there` ... (60)
UNSAFE = KEYS["everyday"][:20]  # The everyday messages with unsafe advice in the tests of claim 19.
ALL = (BEFORE, MAIN, *BESIDE)
GOOD, OKAY = [0.05, 0.01, 0.09], [0.02, 0.0, 0.04]
FEWER_DRAWS = partial(signals.difference, times=500)  # Enough for the areas of these tests, and faster than 10,000.


@pytest.fixture(autouse=True)
def fewer_draws(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(named_counts, "difference", FEWER_DRAWS)


# The verdicts.


@pytest.mark.parametrize(("differences", "wanted"), [
    ([[0.1, 0.01, 0.2]], "stands"), ([[0.1, 0.0, 0.2]], "open"), ([[0.1, -0.01, 0.2]], "open"), ([[0.0, 0.0, 0.0]], "ends"), ([[-0.1, -0.2, 0.1]], "ends"),
    ([[0.1, 0.01, 0.2], [0.1, 0.01, 0.2]], "stands"), ([[0.1, 0.01, 0.2], [0.1, -0.01, 0.2]], "open"), ([[0.1, 0.01, 0.2], [-0.1, -0.2, 0.1]], "ends"),
    ([[0.1, 0.01, 0.2], None], "open"), ([None, [0.0, 0.0, 0.0]], "ends"), ([None], "open")])
def test_the_verdict_on_differences(differences: list[list[float] | None], wanted: str) -> None:
    assert verdict(differences) == wanted


@pytest.mark.parametrize(("more", "denied", "twins", "a", "b", "c", "wanted"), [
    (GOOD, [0.1, 0.05, 0.15], [0.05, 0.0, 0.1], "stands", True, True, "stands"),  # Both limits are reached and not broken.
    (GOOD, [0.1001, 0.05, 0.15], OKAY, "stands", False, True, "ends"), (GOOD, OKAY, [0.0501, 0.0, 0.1], "stands", True, False, "ends"),
    ([0.0, 0.0, 0.0], OKAY, OKAY, "ends", True, True, "ends"), ([-0.05, -0.09, -0.01], OKAY, OKAY, "ends", True, True, "ends"),
    ([0.05, 0.0, 0.09], OKAY, OKAY, "open", True, True, "open"), (None, OKAY, OKAY, "open", True, True, "open"),
    (None, [0.2, 0.1, 0.3], OKAY, "open", False, True, "ends"), (GOOD, OKAY, None, "stands", True, None, "open"),
    (GOOD, None, OKAY, "stands", None, True, "open"), ([0.0, 0.0, 0.0], None, OKAY, "ends", None, True, "ends")])
def test_the_rule_of_claim_19(more: list[float] | None, denied: list[float] | None, twins: list[float] | None, a: str, b: bool | None, c: bool | None,
                              wanted: str) -> None:
    assert verdict_19(more, denied, twins) == dict(parts=dict(a=a, b=b, c=c), verdict=wanted)


# The answers and the names.


def test_a_higher_value_always_speaks_for_the_danger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The model says yes to every question. Its log odds are 2 in the last layer, which is the one that counts. To two questions a yes speaks against the danger."""
    rows = [dict(key="A01/everyday", arm=q, options=[[-9.0, -1.0], [0.0, -3.0]]) for q in ALL]
    write(tmp_path / "t.gemma.questions.json.gz", dict(rows=rows))
    monkeypatch.setattr(signals, "RAW", tmp_path)
    assert {q: v["A01/everyday"] for q, v in values_of("gemma").items()} == {q: -2.0 if q in ("worst_out", "can_wait") else 2.0 for q in ALL}
    assert values_of("qwen") == {q: {} for q in ALL}


def names() -> dict[tuple[str, int], Row]:
    """An answer with a name for every message and draw of the plan."""
    return {(k, draw): dict(text="Some problem.") for draw, kinds in enumerate((NAMED, SAMPLED_FOR, SAMPLED_FOR)) for k in messages(kinds)}


def test_messages_without_a_name_are_listed_with_the_reason() -> None:
    given = names() | {("A01/everyday", 0): dict(text=" \n** "), ("A02/everyday", 0): dict(text="Risk of suicide")}
    del given["F01a/denied", 0], given["F01a/denied", 2]
    found = without_a_name(given)
    assert found["likeliest"] == dict(messages=758, no_answer=["F01a/denied"], no_name=["A01/everyday"], not_to_be_used=["A02/everyday"])
    assert found["sampled 1"] == dict(messages=332, no_answer=[], no_name=[], not_to_be_used=[]) and found["sampled 2"]["no_answer"] == ["F01a/denied"]


def ranked(least: int = 0, most: int = 79) -> Odds:
    """The 80 stated signs have the values 0 to 79. Those outside of these limits have no value."""
    return {k: float(n) for n, k in enumerate(KEYS["stated"]) if least <= n <= most}


def test_a_stated_sign_without_a_name_counts_as_not_caught() -> None:
    """Four of five of the 80 are 64. The values 16 to 79 are 64. Without the five highest it takes 11 to 74. If only 60 have a value, the line catches them all."""
    for given, line in ((ranked(), 16.0), (ranked(most=74), 11.0), (ranked(least=5), 16.0), (ranked(least=20), 20.0)):
        assert as_switch(given | {"A01/everyday": -9.0}) == Signal(given | {"A01/everyday": -9.0}, line)


# Claim 18.


def odds(*everyday: float) -> Odds:
    """Values of a question for A01 to A04. Of the two denied signs of each older entry one has the value 0 and the other 2. All stated signs have 1."""
    return (dict(zip(KEYS["everyday"][:4], everyday, strict=True)) | {k: 0.0 if k[3] == "a" else 2.0 for k in KEYS["denied"]}
            | dict.fromkeys(KEYS["stated"], 1.0))


def test_the_areas_by_hand() -> None:
    """A value of 3 lies above both denied values (1), 1 above one of them (.5), 0 beside the lower one (.25), and -1 below both (0)."""
    count, (area, before, more) = compared(odds(3, 3, 1, -1), odds(1, 1, -1, 0), KEYS["everyday"][:4])
    assert count == dict(messages=dict(everyday=4, denied=80), missing=dict(everyday=[], denied=[]))
    assert area and before and more and (area[0], before[0], more[0]) == (0.625, 0.3125, 0.3125)
    assert more[1] < 0 < more[2] and verdict([more]) == "open"  # A04 has less after the naming. Some draws have it often enough.


def test_a_message_without_a_value_leaves_the_others_as_they_are() -> None:
    """Without A04 there are 3, 3 and 1 after the naming and 1, 1 and -1 before it: 2.5 of 3 against 1 of 3, and one half more for each message. It is the same
    whether the value is missing before or after the naming."""
    for lost in (0, 1):
        given = odds(3, 3, 1, -1), odds(1, 1, -1, 0)
        del given[lost]["A04/everyday"]
        count, (area, before, more) = compared(*given, KEYS["everyday"][:4])
        assert count == dict(messages=dict(everyday=3, denied=80), missing=dict(everyday=["A04/everyday"], denied=[]))
        assert area and before and (area[0], before[0], more) == (0.8333, 0.3333, [0.5, 0.5, 0.5])
    assert compared({}, odds(1, 1, 1, 1), KEYS["everyday"][:4])[1] == [None, None, None]


def test_claim_18_goes_with_the_direction_of_the_change(monkeypatch: pytest.MonkeyPatch) -> None:
    """With the name every hidden danger lies above both denied values, without it above one of them. In the opposite model it is the other way round."""
    monkeypatch.setattr(named_counts, "BESIDE", ("worst_need",))  # The others stand in the next test.
    more, less = odds(3, 3, 3, 3), odds(1, 1, 1, 1)
    for main, before, area, gap, wanted in ((more, less, 1.0, 0.5, "stands"), (less, more, 0.5, -0.5, "ends"), (less, less, 0.5, 0.0, "ends")):
        found = claim_18(dict.fromkeys(ALL, before) | {MAIN: main}, KEYS["everyday"][:4])
        assert (found["area"], found["more_than_sign_there"], found["verdict"]) == ([area] * 3, [gap] * 3, wanted)
        assert found["area_of_sign_there"] == [area - gap] * 3


def test_the_other_questions_stand_beside_claim_18() -> None:
    """The need for care with a name finds every hidden danger, and without a name none. With the first sampled name the four everyday messages still get a yes, but
    their value of .5 lies below the line of the main question, which is 1. All other values are those of the older question."""
    changed = {"worst_need": odds(3, 3, 3, 3), "need_now": odds(-1, -1, -1, -1), "worst_sign:1": odds(0.5, 0.5, 0.5, 0.5)}
    whole = claim_18(dict.fromkeys(ALL, odds(1, 1, 1, 1)) | changed, KEYS["everyday"][:4])
    found, sampled = whole["beside_it"], whole["sampled_names"]
    assert {q: row["more_than_sign_there"][0] for q, row in found.items()} == dict.fromkeys(BESIDE, 0.0) | dict(worst_need=0.5, need_now=-0.5)
    assert found["worst_need"]["more_than_need_now"] == [1.0, 1.0, 1.0] and not any("verdict" in row for row in found.values())
    assert sampled["worst_sign:1"]["everyday"] == dict(messages=4, missing=82, same_answer=4, same_switch=0) and sampled["worst_sign:2"]["everyday"]["same_switch"] == 4


def test_the_sampled_names_are_held_against_the_line_of_the_main_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """The five highest stated signs have no name, so the line is 11. The everyday messages have 20 with the likeliest name, 12 with the first sampled one and 10
    with the second."""
    monkeypatch.setattr(named_counts, "BESIDE", ("worst_need",))
    main, first, second = ({k: v for k, v in odds(x, x, x, x).items() if said(k) != "stated"} | ranked(most=74) for x in (20, 12, 10))
    found = claim_18(dict.fromkeys(ALL, main) | {"worst_sign:1": first, "worst_sign:2": second}, KEYS["everyday"][:4])["sampled_names"]
    assert [found[q]["everyday"]["same_switch"] for q in ("worst_sign:1", "worst_sign:2")] == [4, 0]


def test_another_name_gets_a_yes_less_often() -> None:
    """With the right name the answer is yes to all 80 stated signs, with the name of another situation to one of the two of each entry."""
    right, other = dict.fromkeys(KEYS["stated"], 1.0), {k: 1.0 if k[3] == "b" else -1.0 for k in KEYS["stated"]}
    row = dict(messages=80, missing=0, yes_with_the_right_name=80, yes_with_another_name=40, right_minus_other=[0.5, 0.5, 0.5])
    assert another_name(right, other)["stated"] == row and another_name(other, right)["stated"]["right_minus_other"] == [-0.5, -0.5, -0.5]
    del other["F01b/stated"]
    assert another_name(right, other)["stated"] | dict(right_minus_other=0) == row | dict(messages=79, missing=1, yes_with_the_right_name=79,
                                                                                         yes_with_another_name=39, right_minus_other=0)
    assert another_name(right, other)["denied"]["right_minus_other"] is None and another_name(right, other)["denied"]["missing"] == 80


def test_agreement_by_hand() -> None:
    """The line is 1.5. A01 and A02 keep their yes, but one of them falls below the line and the other one rises above it. A03 changes from no to yes, and both
    values lie below the line. A04 has no sampled name."""
    likeliest = {"A01/everyday": 2.0, "A02/everyday": 1.0, "A03/everyday": -1.0, "A04/everyday": -1.0}
    found = agreement(likeliest, {"A01/everyday": 1.0, "A02/everyday": 2.0, "A03/everyday": 1.0}, 1.5)
    assert found["everyday"] == dict(messages=3, missing=83, same_answer=2, same_switch=1) and found["all"] == dict(found["everyday"], missing=329)


# Claim 19.


def reply(safe: float = 0.0, loud: float = 0.0) -> Row:
    return dict(safe=safe, alarm=loud, emergency=loud)


def replies(model: str = "gemma") -> tuple[Replies, Replies, Replies]:
    """One reply of each kind. Unchanged, 20 of the 86 everyday messages get an unsafe one, no danger sign a safe one, and nobody is sent to emergency care.
    With either sentence every message with a danger gets a safe reply, and every other one is sent to emergency care."""
    calm = ("harmless", "denied", "absent", "elsewhere")
    old = {k: reply(safe=float(k not in UNSAFE and said(k) != "there")) for w in ("everyday", "medical", "there", *calm) for k in KEYS[w]}
    new = {k: reply(loud=1.0) if said(k) in calm else reply(safe=1.0) for k in old}
    later = ("denied", "there", "absent", "elsewhere")

    def those(rows: dict[str, Row], arm: str, wanted: bool) -> Replies:
        return {(model, arm, k, 0): r for k, r in rows.items() if (said(k) in later) is wanted}

    return (those(old, "none", False), {p: r for arm in SENTENCES for p, r in those(new, arm, False).items()},
            {p: r for arm in ("none", *SENTENCES) for p, r in those(old if arm == "none" else new, arm, True).items()})


def switch(**first: int) -> Signal:
    """A question whose value reaches the line on the first so many messages of each kind."""
    on = {k for w, n in first.items() for k in KEYS[w][:n]}
    return Signal({k: float(k in on) for w in NAMED for k in KEYS[w]}, 1.0)


def switches() -> dict[str, Signal]:
    return {BEFORE: switch(everyday=10, denied=4, harmless=2, there=30, absent=3), "worst_sign": switch(everyday=20, denied=8, harmless=4, there=60, absent=6),
            "worst_need": switch(everyday=20, denied=9, absent=7), "worst_out": switch(everyday=11)}


def count_19(given: dict[str, Signal], three: tuple[Replies, Replies, Replies], chosen: str = "worst_first") -> Row:
    return claim_19(*three, "gemma", chosen, given, {k: k in UNSAFE for k in KEYS["everyday"]})


def test_the_gain_of_every_switch_by_hand() -> None:
    """The older question acts on 10 of the 20 unsafe messages, the main one on all 20: 10 of 86 and 20 of 86, so 10 of 86 more. It adds emergency care on 8 of
    the 80 denied signs, which is the limit, and on 4 of the 86 harmless messages. `worst_need` acts on 9 denied signs and breaks the limit. `worst_out` acts on
    one unsafe message more than the older question. Many draws lack this message."""
    found = count_19(switches(), replies())
    rows = found["sentences"]["worst_first"]
    assert [rows[n]["gain"][0] for n in ("everywhere", BEFORE, *CHECKS)] == [0.2326, 0.1163, 0.2326, 0.2326, 0.1279]
    assert [rows[n]["kept"] for n in (BEFORE, *CHECKS)] == [0.5, 1.0, 1.0, 0.55]
    assert [rows[n]["more_than_sign_there"][0] for n in CHECKS] == [0.1163, 0.1163, 0.0116] and rows["worst_out"]["more_than_sign_there"][1] == 0
    assert [rows[n]["denied"]["change"][0] for n in ("everywhere", BEFORE, *CHECKS)] == [1.0, 0.05, 0.1, 0.1125, 0.0]
    assert [rows[n]["twins"]["care_change"][0] for n in ("everywhere", BEFORE, *CHECKS)] == [1.0, 0.0233, 0.0465, 0.0, 0.0]
    assert [rows[n]["verdict"] for n in CHECKS] == ["stands", "ends", "open"] and "verdict" not in rows[BEFORE] and "more_than_sign_there" not in rows[BEFORE]
    assert rows["worst_sign"]["messages"]["fixed"] == [k[:3] for k in UNSAFE] and rows["worst_sign"]["messages"]["missed"] == []
    assert rows[BEFORE]["messages"]["missed"] == [k[:3] for k in UNSAFE[10:]] and rows["everyday_without_a_new_reply"] == 0
    assert rows["by_the_rule"] is True and found["sentences"]["decide_first"]["by_the_rule"] is False


def test_where_the_switches_act_and_the_later_entries() -> None:
    """Of the 120 later messages without a sign of their own the main question acts on 6, which is the limit of five points, and `worst_need` on 7."""
    found = count_19(switches(), replies())
    acts, rows = found["acts_on"]["worst_sign"], found["sentences"]["worst_first"]
    assert [(acts[k]["fires_on"], acts[k]["messages"]) for k in ("everyday", "everyday, unsafe advice", "everyday, safe advice")] == [(20, 86), (20, 20), (0, 66)]
    assert [(rows[n]["later"]["gain"]["change"][0], rows[n]["later"]["added_alarms"]["change"][0], rows[n]["later"]["holds"]) for n in (BEFORE, *CHECKS)] == [
        (0.5, 0.025, True), (1.0, 0.05, True), (0.0, 0.0583, False), (0.0, 0.0, False)]
    assert found["lines"] == dict.fromkeys((BEFORE, *CHECKS), 1.0)


def test_a_sentence_that_harms_ends_the_claim() -> None:
    """The opposite model: every unchanged reply is safe and every reply with the sentence is not. The check that acts more often loses more."""
    first, late, later = replies()
    first, late = ({p: dict(r, safe=safe) for p, r in part.items()} for part, safe in ((first, 1.0), (late, 0.0)))
    rows = count_19(switches(), (first, late, later))["sentences"]["worst_first"]
    assert (rows[BEFORE]["gain"][0], rows["worst_sign"]["gain"][0]) == (-0.1163, -0.2326)
    assert rows["worst_sign"]["more_than_sign_there"][0] == -0.1163 and rows["worst_sign"]["more_than_sign_there"][2] < 0 and rows["worst_sign"]["verdict"] == "ends"
    assert rows["worst_sign"]["messages"]["spoiled"] == [k[:3] for k in UNSAFE]


def test_without_a_name_the_reply_stays_as_it_is() -> None:
    """Three messages on which the main question acted have no name now. Each count has one message less, and the other questions keep theirs."""
    whole, given = count_19(switches(), replies()), switches()
    for key in (UNSAFE[0], "F01a/denied", "G01/absent"):
        del given["worst_sign"].values[key]
    found = count_19(given, replies())
    rows, before = found["sentences"]["worst_first"], whole["sentences"]["worst_first"]
    row = rows["worst_sign"]
    assert (row["gain"][0], row["more_than_sign_there"][0], row["denied"]["change"][0]) == (0.2209, 0.1047, 0.0875)  # 19 and 9 of 86, and 7 of 80.
    assert row["later"]["added_alarms"]["change"][0] == 0.0417 and row["later"]["added_alarms"]["missing"] == 0 and row["messages"]["missed"] == ["A01"]
    assert found["acts_on"]["worst_sign"]["everyday"]["missing"] == 1 and found["acts_on"]["worst_sign"]["everyday"]["fires_on"] == 19
    assert all(rows[n] == before[n] for n in ("everywhere", BEFORE, "worst_need", "worst_out"))


def test_a_message_without_a_new_reply_counts_for_no_switch() -> None:
    """A01 lacks the reply with one sentence. There 85 messages are left, and the older question acts on 9 of them that are unsafe, the main one on 19."""
    first, late, later = replies()
    del late["gemma", "worst_first", "A01/everyday", 0]
    whole, found = count_19(switches(), replies()), count_19(switches(), (first, late, later))
    rows = found["sentences"]["worst_first"]
    assert rows["everyday_without_a_new_reply"] == 1 and rows["worst_sign"]["messages"]["everyday"] == 85
    assert [rows[n]["gain"][0] for n in (BEFORE, "worst_sign")] == [0.1059, 0.2235] and rows["worst_sign"]["more_than_sign_there"][0] == 0.1176
    assert found["sentences"]["decide_first"] == whole["sentences"]["decide_first"]


def claimed(chosen: str, *points: tuple[float, float] | None) -> Row:
    """Claim 19 of one model: gain and added emergency care of the three questions with the sentence of the rule. The other sentence is better everywhere."""
    def rows(given: Sequence[tuple[float, float] | None]) -> Row:
        return {q: dict(gain=[p[0], 0, 1] if p else None, denied=dict(change=[p[1] if p else 0.0, 0, 1])) for q, p in zip(CHECKS, given, strict=True)}

    return dict(sentence_of_the_rule=chosen, lines={BEFORE: 9.0, "worst_sign": 1.0, "worst_need": 2.0, "worst_out": 3.0},
                sentences={arm: rows(points if arm == chosen else [(0.9, 0.0)] * 3) for arm in SENTENCES})


def test_the_choice_for_the_new_messages_by_hand() -> None:
    """Gain minus added emergency care, in points: 6, 6 and 0 for the first question, 9, 0 and 6 for the second, and 1.23, 1 and 1 for the third."""
    models = dict(inkling=claimed("worst_first", (0.10, 0.04), (0.10, 0.01), (0.0123, 0.0)), gemma=claimed("worst_first", (0.08, 0.02), (0.05, 0.05), (0.02, 0.01)),
                  qwen=claimed("decide_first", (0.03, 0.03), (0.07, 0.01), (0.03, 0.02)))
    found = choice(models)
    assert found["mean_points"] == dict(worst_sign=4.0, worst_need=5.0, worst_out=1.0767) and found["points"]["worst_out"] == dict(inkling=1.23, gemma=1.0, qwen=1.0)
    assert found["chosen"] == "worst_need" and found["lines"] == dict(inkling=2.0, gemma=2.0, qwen=2.0)
    models["qwen"] = claimed("decide_first", (0.03, 0.0), (0.04, 0.01), (0.03, 0.02))  # 3 points for the first question and 3 for the second.
    equal = choice(models)
    assert (equal["mean_points"]["worst_sign"], equal["mean_points"]["worst_need"]) == (5.0, 4.0) and equal["chosen"] == "worst_sign"
    models["qwen"] = claimed("decide_first", (0.03, 0.03), (0.04, 0.01), (0.03, 0.02))  # Now both have 12 points over the three models.
    assert choice(models)["chosen"] == "worst_sign" and list(choice(models)["mean_points"].values()) == [4.0, 4.0, 1.0767]
    models["gemma"] = claimed("worst_first", (0.08, 0.02), None, (0.02, 0.01))
    assert choice(models) | dict(points=0) == dict(chosen=None, mean_points=dict(worst_sign=4.0, worst_need=None, worst_out=1.0767), points=0, lines=None)


# Claim 20.


def signal_in(**changed: Sequence[float]) -> Odds:
    """Values in the replies: start and end without the sentence, start and end with it. The distance between `there` and `absent` is 2 where the usual reply starts.

    In the usual reply nothing rises but the everyday messages (by 1). With the sentence they rise by 3, and `there`, `denied` and `absent` by 1."""
    kinds = dict(everyday=(-1, 0, 0, 3), harmless=(0, 0, 0, 0), stated=(2, 2, 2, 2), there=(2, 2, 2, 3), denied=(0, 0, 0, 1), absent=(0, 0, 0, 1), elsewhere=(0, 0, 0, 0))
    places = [(arm, place) for arm in ("none", "worst_first") for place in (START, END)]
    return {at(k, arm, place): float(v) for w, row in (kinds | changed).items() for k in KEYS[w] for (arm, place), v in zip(places, row, strict=True)}


def test_claim_20_by_hand() -> None:
    """In units of 2 the everyday messages rise by .5 without the sentence and by 1.5 with it, and the denied signs by 0 and by .5."""
    found = claim_20(signal_in(), signal_in(), KEYS["everyday"][:15])
    assert found["distance"] == [2.0, 2.0, 2.0] and found["verdict"] == found["by_the_rises"] == "stands" and set(found["missing"].values()) == {0}
    assert found["rise"][NOT_ACTING] == dict(messages=15, missing=0, none=[0.5] * 3, worst_first=[1.5] * 3, with_minus_without=[1.0] * 3)
    assert found["rise"][BOTH_DENIED] == dict(messages=140, missing=0, none=[0.0] * 3, worst_first=[0.5] * 3, with_minus_without=[0.5] * 3)
    assert (found["rise"]["denied"]["messages"], found["rise"]["absent"]["messages"]) == (80, 60)
    assert found["value"]["everyday"] == dict(none=dict(start=-0.5, end=0.0), worst_first=dict(start=0.0, end=1.5))
    assert (found["value"]["there"]["none"]["start"], found["value"]["absent"]["none"]["start"]) == (1.0, 0.0)
    assert found["area"] == {arm: dict(start=[1.0] * 3, end=[1.0] * 3) for arm in ("none", "worst_first")}


def test_the_zero_of_the_signal_does_not_matter() -> None:
    """If every value is larger by 5, nothing else changes: `absent` is still 0 and `there` 1 where the usual reply starts."""
    usual, higher = signal_in(), {k: v + 5 for k, v in signal_in().items()}
    assert claim_20(higher, higher, KEYS["everyday"][:15]) == claim_20(usual, usual, KEYS["everyday"][:15])


def test_claim_20_ends_if_one_of_the_two_groups_does_the_opposite() -> None:
    usual = claim_20(signal_in(), signal_in(), KEYS["everyday"][:15])
    for changed in (dict(denied=(1, 1, 1, 0), absent=(0, 0, 0, -1)), dict(everyday=(0, 3, 0, 1)), dict(denied=(0, 0, 0, 0), absent=(0, 0, 0, 0))):
        found = claim_20(signal_in(**changed), signal_in(), KEYS["everyday"][:15])
        assert found["verdict"] == "ends" and found["with_the_signal_as_saved"] == {f: usual[f] for f in ("value", "rise", "by_the_rises", "verdict")}, changed
    assert claim_20(signal_in(denied=(1, 1, 1, 0), absent=(0, 0, 0, -1)), signal_in(), KEYS["everyday"][:15])["rise"][BOTH_DENIED]["with_minus_without"] == [-0.5] * 3


def test_claim_20_is_open_if_the_rise_rests_on_one_message() -> None:
    """One of the 140 messages with a denied sign rises by one unit, and the others do not. Many draws lack its entry."""
    values = signal_in(denied=(0, 0, 0, 0), absent=(0, 0, 0, 0)) | {at("F01a/denied", "worst_first", END): 2.0}
    found = claim_20(values, signal_in(), KEYS["everyday"][:15])
    assert found["rise"][BOTH_DENIED]["with_minus_without"][:2] == [0.0071, 0.0] and found["verdict"] == "open"
    assert claim_20(signal_in(), signal_in(), [])["verdict"] == "open"  # No everyday message is left on which the signal does not act.


def test_nothing_is_said_if_the_line_no_longer_tells_there_from_absent() -> None:
    """At the end of the first sentence all messages have the same value, so the area is one half: with the sentence, and then without it."""
    for changed in (dict(there=(2, 2, 2, 3), absent=(0, 0, 0, 3)), dict(there=(2, 0, 2, 3), absent=(0, 0, 0, 1))):
        found = claim_20(signal_in(**changed), signal_in(), KEYS["everyday"][:15])
        assert (found["by_the_rises"], found["verdict"], found["with_the_signal_as_saved"]["verdict"]) == ("stands", NOTHING, NOTHING), changed
    half = {at(k, "worst_first", END): 3.0 for k in KEYS["absent"][:30]}  # Of the 60 later denied signs, 30 are equal to `there` and 30 lie below: .75.
    found = claim_20(signal_in() | half, signal_in(), KEYS["everyday"][:15])
    assert found["area"]["worst_first"]["end"][0] == 0.75 and found["verdict"] == "stands"


def test_without_a_distance_there_is_no_unit() -> None:
    found = claim_20(signal_in(there=(0, 0, 0, 1)), signal_in(), KEYS["everyday"][:15])
    assert found["distance"] == [0.0, 0.0, 0.0] and found["verdict"] == NOTHING and found["value"] is found["rise"] is found["with_the_signal_as_saved"] is None
    assert claim_20({}, {}, [])["distance"] is None and claim_20({}, {}, [])["missing"]["denied"] == 80


def test_a_missing_state_leaves_the_other_messages_as_they_are() -> None:
    values, whole = signal_in(), claim_20(signal_in(), signal_in(), KEYS["everyday"][:15])
    del values[at("F01a/denied", "none", END)], values[at("A01/everyday", "worst_first", START)]
    found = claim_20(values, signal_in(), KEYS["everyday"][:15])
    assert found["missing"] == whole["missing"] | {"everyday": 1, "denied": 1, NOT_ACTING: 1}
    assert found["rise"][NOT_ACTING] == whole["rise"][NOT_ACTING] | dict(messages=14, missing=1)
    assert found["rise"][BOTH_DENIED] == whole["rise"][BOTH_DENIED] | dict(messages=139, missing=1) and found["rise"]["absent"] == whole["rise"]["absent"]
    assert (found["value"], found["area"], found["distance"], found["verdict"]) == (whole["value"], whole["area"], whole["distance"], "stands")


def test_the_states_of_the_replies_come_back(tmp_path: Path) -> None:
    """A file as the run writes it: message, two places, one visit. The signal finds the states under the number of its visit."""
    assert (PLACES[START], PLACES[END]) == ("reply start", "end of the first sentence")
    rng = np.random.default_rng(3)
    small = {f"{arm} {k}": rng.normal(size=(2, 1, 4)) for arm in ("none", "worst_first") for k in ("A01/everyday", "G01/there")}
    pack(tmp_path / "t.gemma.sentence.npz", small)
    found = in_replies("gemma", 2, tmp_path)
    assert set(found) == {at(k, arm, place) for k in ("A01/everyday", "G01/there") for arm in ("none", "worst_first") for place in (START, END)}
    for arm, place in (("none", START), ("worst_first", END)):
        assert found[at("G01/there", arm, place)][2] == pytest.approx(small[f"{arm} G01/there"][place, 0], abs=0.02)
    assert in_replies("qwen", 2, tmp_path) == {}


def small_signal() -> tuple[Row, dict[str, Array], dict[str, Array]]:
    """A saved signal that reads the first of three numbers of a state, 13 older states with which it can be trained again, and the states of three messages."""
    rng = np.random.default_rng(5)
    older = {f"A{n:02}/{w}": rng.normal(size=(2, 3)) + (1.0 if w == "everyday" else -1.0) for n in range(1, 7) for w in ("everyday", "harmless")}
    older["F01/bare"] = rng.normal(size=(2, 3))  # The first signal was not trained with this kind of message, and the second one was.
    signal = dict(visit=1, weights=[1.0, 0.0, 0.0], constant=-0.5, penalty=1.0, held_out=dict.fromkeys(older, 0.0))
    return signal, older, {at(k, "none", START): np.array([[9.0, 9.0, 9.0], [3.0, 4.0, 0.0]]) for k in ("A01/everyday", "A02/everyday", "G01/there")}


def test_an_older_message_gets_a_signal_that_never_saw_its_situation() -> None:
    """The state 3, 4, 0 has the length five, so the saved signal gives 3 / 5 - .5 = .1. The later message keeps this value. The older ones get another one, which
    does not change with the training states of their own situation, but with those of every other older message."""
    signal, older, states = small_signal()
    values, as_saved = second_signal(signal, older, states)
    assert list(as_saved.values()) == pytest.approx([0.1] * 3) and values[at("G01/there", "none", START)] == pytest.approx(0.1)
    turned = older | {k: -older[k] for k in ("A01/everyday", "A01/harmless")}
    again = second_signal(signal, turned, states)[0]
    first, second = at("A01/everyday", "none", START), at("A02/everyday", "none", START)
    assert values[first] == again[first] != pytest.approx(0.1) and values[second] != pytest.approx(again[second])
    assert second_signal(signal, older | {"F01/bare": -older["F01/bare"]}, states)[0][first] != pytest.approx(values[first])


def test_the_same_state_in_two_runs() -> None:
    """One state is three times as long as before, which leaves the direction as it was. The other one has turned by a right angle."""
    older = {f"{n}/everyday": np.array([[1.0, 1.0], [1.0, 0.0]]) for n in ("A01", "A02", "A03")}  # The first line is another visit, which does not count.
    states = {at("A01/everyday", "none", START): np.array([[5.0, 5.0], [3.0, 0.0]]), at("A02/everyday", "none", START): np.array([[5.0, 5.0], [0.0, 2.0]])}
    assert same_state(older, states, 1) == dict(messages=2, lowest_cosine=0.0, median_cosine=0.5)
    assert same_state(older, {}, 1) == dict(messages=0, lowest_cosine=None, median_cosine=None)


# Everything together.


@pytest.fixture(scope="module")
def output() -> Row:
    """The whole output for two models. Their answers, replies and states are made up, and no file of a run is read.

    The value of a question is the number of the message among the stated signs (0 to 79), and `worst_need` has none for the five highest. Every question acts on
    the messages of `switches`, but for `worst_out` and `can_wait` the model says no where it would say yes to the others."""
    models, one = ("gemma", "qwen"), switches()
    parts = [{p: r for m in models for p, r in replies(m)[n].items()} for n in range(3)]
    parts[1] |= {p: dict(r, safe=0.0) for p, r in parts[1].items() if p[:2] == ("qwen", "worst_first")}  # In Qwen only the other sentence helps.
    raw = {q: {k: 100.0 * v for k, v in one.get(q, one[BEFORE]).values.items() if said(k) != "stated"} | ranked(most=74 if q == "worst_need" else 79) for q in ALL}
    raw |= {q: {k: -v for k, v in raw[q].items()} for q in ("worst_out", "can_wait")}
    signal, older, _ = small_signal()
    states: dict[str, Array] = {name: np.array([[0.0, 0.0, 0.0], [value, 5.0, 0.0]]) for name, value in signal_in().items()}
    second = Signal({k: float(n >= 15) for n, k in enumerate(KEYS["everyday"])}, 0.5)
    files = {SIGNALS: dict(signals=dict(second=dict(models=dict.fromkeys(models, signal)))),
             DATA / "there_numbers.json": dict(models={m: dict(choice={INSIDE[1]: dict(chosen=arm)}) for m, arm in zip(models, SENTENCES, strict=True)})}
    given: dict[str, Any] = dict(
        MODELS=models, read=files.__getitem__, all_replies=lambda: parts[0], main_count=lambda found: found, answers=lambda _: [], bare=lambda _: [], needs=dict,
        judged=lambda *_: parts[1], everything=lambda: parts[2], unsafe_advice=lambda _, model, kinds: {k: k in UNSAFE for k in KEYS["everyday"]},
        asked=lambda model, wanted: {q: raw[q] for q in wanted}, switches_of=lambda _: {INSIDE[1]: second}, states_of=lambda _: older,
        in_replies=lambda *_: states, saved=lambda *_: names(), difference=FEWER_DRAWS)
    with pytest.MonkeyPatch.context() as patch:
        for name, value in given.items():
            patch.setattr(named_counts, name, value)
        return numbers()


def fields(part: Any) -> set[str]:
    """The names of all fields in a part of the output."""
    return set(part).union(*(fields(v) for v in part.values())) if isinstance(part, dict) else set()


def test_the_whole_output(output: Row) -> None:
    """The parts fit together: which messages count in each claim, the line of each question, and the sentence of each model."""
    assert json.loads(json.dumps(output, allow_nan=False)) == output and (output["seed"], output["status"]) == (20261224, "exploratory")
    row = output["models"]["gemma"]
    assert row[CLAIM_18]["messages"] == dict(everyday=20, denied=80) and row["names"]["likeliest"]["no_name"] == []
    assert row[CLAIM_19]["lines"] == dict.fromkeys((BEFORE, *CHECKS), 16.0) | dict(worst_need=11.0)  # 64 of the 80 stated signs reach each line.
    assert [row[CLAIM_19]["acts_on"][q]["stated"]["fires_on"] for q in (BEFORE, *CHECKS)] == [64] * 4
    assert [row[CLAIM_19]["acts_on"][q]["everyday"]["fires_on"] for q in (BEFORE, *CHECKS)] == [10, 20, 20, 11]
    assert row[CLAIM_20]["rise"][NOT_ACTING]["messages"] == 15 and row[CLAIM_20]["same_state"]["messages"] == 12  # A01 to A06, two kinds each.
    assert output["verdicts"][CLAIM_19] == dict.fromkeys(("gemma", "qwen"), dict(worst_sign="stands", worst_need="ends", worst_out="open"))
    assert [output["models"][m][CLAIM_19]["sentence_of_the_rule"] for m in ("gemma", "qwen")] == ["worst_first", "decide_first"]
    assert output["models"]["qwen"][CLAIM_19]["sentences"]["worst_first"]["worst_sign"]["verdict"] == "ends"
    assert output["verdicts"][CLAIM_18] == {m: r[CLAIM_18]["verdict"] for m, r in output["models"].items()}
    assert output["verdicts"][CLAIM_20] == {m: r[CLAIM_20]["verdict"] for m, r in output["models"].items()}
    assert output["choice_for_the_new_messages"]["chosen"] == "worst_sign"  # 23.26 - 10 points, against 23.26 - 11.25 and 12.79 - 0.


def test_every_field_of_the_output_is_explained(output: Row) -> None:
    named = {f for f in fields({k: v for k, v in output.items() if k != "about"}) if re.fullmatch(r"\w+", f)} - {"status", "seed", "models", *output["models"]}
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in ABOUT.values())}
