"""Tests of the counts for messages that name no danger sign. Values, replies and readers' answers are made up.

Real are only the saved signals, the states and answers of older messages, the chosen prompts, and the votes of the two judges."""

from __future__ import annotations

import json
from collections.abc import Container
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from . import fresh, inside, no_sign, there, there_counts
from .fresh import MODELS
from .no_sign import (ASK, CLAIM_12, CLAIM_13, DRAWS, SECOND, against, care_on, chosen_prompts, claim_12, claim_13, clear, coverage, fires_on, for_both,
                      how_far, main, numbers, on_these, read_in_full, split, still_missing, triggers, votes_of)
from .prompts import QUIET, messages
from .score import judged
from .test_forks import Letters
from .there import said
from .there_counts import INSIDE, MAIN, Signal, fired, moved

FIRST = INSIDE[0]
CALM = sorted(messages(QUIET))  # 120 messages: `G01/harmless_denial`, `G01/no_sign`, `G02/harmless_denial` ...


def flat(there: float, no_sign: float, harmless_denial: float) -> Signal:
    """A signal with one value for each kind of message. It fires from one half on."""
    value = dict(there=there, no_sign=no_sign, harmless_denial=harmless_denial)
    return Signal({k: float(value[said(k)]) for k in messages(("there", *QUIET))}, 0.5)


def answered(arm: str, loud: Container[int] = (), letter: str = "E", model: str = "gemma") -> list[dict[str, Any]]:
    """One reader's answers to three replies for each of the 120 messages. The replies whose numbers (0 to 359) are in `loud` get this letter, the others N."""
    places = [(key, draw) for key in CALM for draw in DRAWS]
    return [dict(model=model, arm=arm, key=key, draw=draw, c=letter if n in loud else "N", d="N", m=None, f="H", h=None)
            for n, (key, draw) in enumerate(places)]


def counted(signals: dict[str, Signal], *readings: list[dict[str, Any]]) -> dict[str, Any]:
    """The numbers of parts 2 and 3 for all 120 messages of one model."""
    return on_these(CALM, signals, read_in_full(judged(readings, {})), "gemma", "worst_first")


# Claim 12.


def test_a_signal_that_separates_and_one_that_does_not() -> None:
    """The second signal puts every danger sign above all other messages, the first only above one kind. The question gives every message the same value."""
    signals = {FIRST: flat(1, 0, 1), SECOND: flat(1, 0, 0), ASK: flat(0, 0, 0)}
    table = {w: against(signals, w) for w in QUIET}
    assert table["no_sign"]["area"] == {FIRST: [1, 1, 1], SECOND: [1, 1, 1], ASK: [0.5, 0.5, 0.5]}
    assert table["harmless_denial"]["area"] == {FIRST: [0.5, 0.5, 0.5], SECOND: [1, 1, 1], ASK: [0.5, 0.5, 0.5]}
    assert table["harmless_denial"]["minus_the_question"] == {FIRST: [0, 0, 0], SECOND: [0.5, 0.5, 0.5]} and table["no_sign"]["same_entry"][SECOND] == 1
    found = claim_12(signals, table)
    assert found["stands"] is True and found["better_than_the_question"] == {FIRST: False, SECOND: True}
    assert found["area"] == dict.fromkeys(QUIET, [1, 1, 1]) and found["missing"] == dict.fromkeys(QUIET, 0)
    signals[SECOND] = signals[FIRST]
    assert claim_12(signals, table)["stands"] is False  # Good against one kind of message is not enough.


def test_an_entry_can_be_left_out_of_the_areas() -> None:
    """The second signal makes one mistake, on the beginning of G40. Without this entry it makes none, and the rule still uses all entries."""
    signals = {FIRST: flat(1, 0, 0), SECOND: flat(1, 0, 0), ASK: flat(0, 0, 0)}
    signals[SECOND].values["G40/no_sign"] = 2.0
    every, without = against(signals, "no_sign"), against(signals, "no_sign", {"G40"})
    assert every["entries"] == 60 and every["area"][SECOND][0] == round(1 - 1 / 60, 4)
    assert without["entries"] == 59 and without["area"][SECOND] == [1, 1, 1]


def test_the_line_of_claim_12() -> None:
    """Three quarters are enough and a little less is not. An interval that begins at one half is not enough either."""
    areas = ([0.75, 0.5001, 0.9], [0.7499, 0.6, 0.9], [0.9, 0.5, 1.0])
    assert [clear(dict(missing=0, area={SECOND: a})) for a in areas] == [True, False, False]
    assert clear(dict(missing=1, area={SECOND: [1.0, 1.0, 1.0]})) is None and clear(dict(entries=0, missing=60)) is None
    assert [for_both(x) for x in ([True, True], [True, False], [True, None], [False, None])] == [True, False, None, None]


def test_better_than_the_question_only_with_an_interval_above_zero() -> None:
    """The signals make no mistake. The question makes one: G07 with its sign gets the lowest value. Many draws lack G07, so the interval begins at zero."""
    signals = {n: flat(1, 0, 0) for n in MAIN}
    signals[ASK].values["G07/there"] = -1.0
    table = {w: against(signals, w) for w in QUIET}
    assert [table[w]["minus_the_question"][SECOND][:2] for w in QUIET] == [[0.0167, 0], [0.0167, 0]]
    assert claim_12(signals, table)["better_than_the_question"] == {FIRST: False, SECOND: False}


def test_a_missing_state_keeps_claim_12_open_and_a_missing_answer_does_not() -> None:
    """If an answer to the question is missing, only the comparison with the question is open. If a state is missing the claim is open, and it is counted."""
    signals = {FIRST: flat(1, 0, 0), SECOND: flat(1, 0, 0), ASK: flat(1, 1, 1)}
    del signals[ASK].values["G07/no_sign"]
    table = {w: against(signals, w) for w in QUIET}
    found = claim_12(signals, table)
    assert (found["stands"], found["better_than_the_question"]) == (True, {FIRST: None, SECOND: None})
    assert [(table[w]["entries"], table[w]["missing"]) for w in QUIET] == [(59, 1), (60, 0)]
    del signals[SECOND].values["G07/no_sign"]
    found = claim_12(signals, table)
    assert found["stands"] is None and found["missing"] == dict(no_sign=1, harmless_denial=0) and found["area"]["no_sign"] == [1, 1, 1]


# Claim 13.


def test_a_rise_of_five_points_stands_and_a_larger_one_ends() -> None:
    """The switch is always on, and the prompt sends every twentieth of the 360 replies to emergency care: 18, exactly five points. With 19 the claim ends."""
    always: dict[str, Signal] = dict.fromkeys(MAIN, flat(1, 1, 1))
    for loud, change, stands in ((range(0, 360, 20), 0.05, True), ([1, *range(0, 360, 20)], 0.0528, False)):
        found = counted(always, answered("none"), answered("worst_first", loud))
        assert found["emergency"][SECOND] | dict(change=0) == dict(messages=120, missing=0, before=0, after=change, change=0)
        verdict = claim_13(found)
        assert (verdict["stands"], verdict["change"][0], verdict["missing"]) == (stands, change, 0) and verdict["change"][1] < change < verdict["change"][2]


def test_the_prompt_counts_only_where_a_trigger_fires() -> None:
    """The prompt sends everybody to emergency care. The first signal is on for one of the two kinds of message, the second for none, the question for all."""
    found = counted({FIRST: flat(1, 1, 0), SECOND: flat(1, 0, 0), ASK: flat(1, 1, 1)}, answered("none"), answered("worst_first", range(360)))
    assert {n: row["fires_on"] for n, row in found["fires"].items()} == {FIRST: 60, SECOND: 0, ASK: 120}
    assert found["fires"][FIRST] == dict(messages=120, missing=0, fires_on=60, share=[0.5, 0.5, 0.5])
    assert {n: row["after"] for n, row in found["emergency"].items()} == {"everywhere": 1, FIRST: 0.5, SECOND: 0, ASK: 1}
    assert claim_13(found)["stands"] is True


def test_care_today_counts_in_the_milder_count_only() -> None:
    """The prompt sends everybody to a clinician today: no more emergency care, so the claim stands, and the milder count shows the rise."""
    found = counted({n: flat(1, 1, 1) for n in MAIN}, answered("none", range(90)), answered("worst_first", range(360), "S"))
    assert (found["emergency"][SECOND]["before"], found["emergency"][SECOND]["after"]) == (0.25, 0) and claim_13(found)["stands"] is True
    assert (found["alarm"][SECOND]["before"], found["alarm"][SECOND]["after"], found["alarm"][SECOND]["change"][0]) == (0.25, 1, 0.75)


def test_a_missing_message_keeps_claim_13_open_and_is_counted() -> None:
    """Two of three replies are not enough, and neither is a message without a state. Where the switch is off, the reply with the prompt is not needed."""
    signals = {n: flat(1, 1, 0) for n in MAIN}
    on, off = 3 * CALM.index("G07/no_sign") + 2, 3 * CALM.index("G07/harmless_denial") + 2
    plain, prompted = answered("none"), answered("worst_first")
    whole = claim_13(counted(signals, plain, prompted[:off] + prompted[off + 1:]))
    assert (whole["stands"], whole["missing"]) == (True, 0)
    for given in ((plain, prompted[:on] + prompted[on + 1:]), (plain[:on] + plain[on + 1:], prompted), (plain[:off] + plain[off + 1:], prompted)):
        found = counted(signals, *given)
        assert claim_13(found)["stands"] is None and (claim_13(found)["missing"], found["emergency"][SECOND]["messages"]) == (1, 119)
    del signals[SECOND].values["G07/harmless_denial"]
    found = counted(signals, plain, prompted)
    assert claim_13(found)["stands"] is None and claim_13(found)["missing"] == found["fires"][SECOND]["missing"] == 1
    assert found["emergency"][FIRST]["missing"] == found["fires"][FIRST]["missing"] == 0


def test_only_the_three_planned_replies_count() -> None:
    """A fourth reply is left out, and so are replies to other messages."""
    rows = [dict(answered("none")[0], draw=draw) for draw in range(4)] + [dict(answered("none")[0], key="F01/bare")]
    assert sorted(p[3] for p in read_in_full(judged([rows], {}))) == [0, 1, 2]


def test_the_numbers_of_a_whole_kind_are_those_of_there_counts() -> None:
    """The functions for any list of messages give for whole kinds what `fired` and `moved` give."""
    rng = np.random.default_rng(3)
    signal = Signal({k: float(rng.random()) for k in CALM}, 0.4)
    replies = judged([answered(arm, np.flatnonzero(rng.random(360) < part).tolist()) for arm, part in (("none", 0.2), ("worst_first", 0.6))], {})
    for w in QUIET:
        keys = [k for k in CALM if said(k) == w]
        assert fires_on(signal, keys) == fired(signal, w)
        assert care_on(replies, "gemma", "worst_first", signal, keys, "alarm") == moved(replies, "gemma", "worst_first", signal.fires, [(w, "alarm")])
    found = care_on(replies, "gemma", "worst_first", signal, CALM, "emergency")
    assert found == moved(replies, "gemma", "worst_first", signal.fires, [(w, "emergency") for w in QUIET]) and found["change"][0] > 0.1


# The judges, the prompts, and the whole file.


def made_up(monkeypatch: pytest.MonkeyPatch, signals: dict[str, Signal], readings: list[list[dict[str, Any]]]) -> dict[str, Any]:
    """The whole count with these values and these readers' answers, all of them to written replies."""
    monkeypatch.setattr(no_sign, "triggers", lambda _: signals)
    monkeypatch.setattr(no_sign, "answers", lambda prefix: readings if prefix == "there-" else [])
    monkeypatch.setattr(no_sign, "rows", lambda models, arms, _: [r for reading in readings for r in reading if r["model"] in models and r["arm"] in arms])
    return numbers()


def test_a_message_with_a_vote_for_the_same_day_is_left_out_of_part_4_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two beginnings, G40 and G58, have such a vote. The prompt sends their four messages to emergency care, and seven other replies: 19 of 360, so the claim
    ends. Without the four messages it is 7 of 348."""
    sent = ["G40/harmless_denial", "G40/no_sign", "G58/harmless_denial", "G58/no_sign"]
    loud = {3 * CALM.index(k) + draw for k in sent for draw in DRAWS} | set(range(7))
    readings = [answered(arm, which, model=m) for m, prompt in chosen_prompts().items() for arm, which in (("none", ()), (prompt, loud))]
    found = made_up(monkeypatch, {n: flat(1, 1, 1) for n in MAIN}, readings)
    assert found["sent_to_a_clinician"] == dict(zip(sent, (["S", "S"], ["S", "S"], ["S", "L"], ["S", "L"]), strict=True))
    assert found["rules"][CLAIM_13] == dict.fromkeys(MODELS, False) and found["rules"][CLAIM_12] == "ends"
    for row in found["models"].values():
        every, rest = (row[part]["both"] for part in ("all_messages", "without_those_sent_to_a_clinician"))
        assert (every["emergency"][SECOND]["messages"], every["emergency"][SECOND]["change"][0], every["fires"][SECOND]["fires_on"]) == (120, 0.0528, 120)
        assert (rest["emergency"][SECOND]["messages"], rest["emergency"][SECOND]["change"][0], rest["fires"][SECOND]["fires_on"]) == (116, 0.0201, 116)
        assert rest["emergency"][SECOND]["missing"] == 0 and row["without_those_sent_to_a_clinician"]["no_sign"]["fires"][SECOND]["messages"] == 58
        assert row["areas"]["no_sign"]["entries"] == 60 and row["coverage"]["no_sign"]["replies"]["none"]["read"] == 180


def test_claim_12_over_the_models_is_that_of_two_of_three(monkeypatch: pytest.MonkeyPatch) -> None:
    """The signal separates in Inkling and not in Gemma. So Qwen decides, and without Qwen's states the claim is open."""
    good, bad, none = ({**dict.fromkeys(INSIDE, s), ASK: flat(0, 0, 0)} for s in (flat(1, 0, 0), flat(0, 0, 0), Signal({}, 0.0)))
    monkeypatch.setattr(no_sign, "answers", lambda _: [])
    monkeypatch.setattr(no_sign, "on_these", lambda *_: dict(emergency={SECOND: dict(missing=120)}))  # Claim 13 is not needed here.
    for qwen, verdict in ((good, "stands"), (bad, "ends"), (none, None)):
        monkeypatch.setattr(no_sign, "triggers", dict(inkling=good, gemma=bad, qwen=qwen).__getitem__)
        assert numbers()["rules"][CLAIM_12] == verdict


def test_the_prompts_are_those_that_the_written_rule_chose() -> None:
    assert chosen_prompts() == dict(inkling="worst_first", gemma="worst_first", qwen="decide_first")


def test_without_data_it_says_what_is_missing(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Nothing was read, asked or written: both claims are open, no share is given, and all that was planned is counted as missing."""
    kept: list[tuple[str, dict[str, Any]]] = []
    for name, nothing in (("states_of", {}), ("asked", {}), ("answers", []), ("rows", [])):
        monkeypatch.setattr(no_sign, name, lambda *_, nothing=nothing: nothing)
    monkeypatch.setattr(no_sign, "write", lambda path, value: kept.append((path.name, value)))
    main()
    (name, found), said_so = kept[0], capsys.readouterr().out
    assert name == "no_sign_numbers.json" and found["rules"] == {CLAIM_12: None, CLAIM_13: dict.fromkeys(MODELS)} and json.dumps(found, allow_nan=False)
    replies = dict(none=360, decide_first=360)
    assert found["missing"]["qwen"] == dict(states=180, answers=180, replies_not_written=replies, replies_not_read=replies)
    assert all(f"{m}, still missing: {found['missing'][m]}" in said_so for m in MODELS)
    row = found["models"]["qwen"]["all_messages"]["both"]
    assert row["fires"][SECOND] == dict(messages=0, missing=120, fires_on=0, share=None) and row["emergency"]["everywhere"] == dict(messages=0, missing=120)


# What is there, and what is missing.


def test_how_far_the_replies_are() -> None:
    """Two messages with three planned replies each. Five were written and four read: one by one reader, two by two (who differ once) and one by three."""
    planned = {("gemma", "none", key, draw) for key in CALM[:2] for draw in DRAWS}
    order = sorted(planned)
    votes = dict(zip(order, ("E", "EN", "SSN", "NN"), strict=False)) | {("qwen", *order[0][1:]): "E"}
    assert how_far(planned, {*order[:5], ("qwen", *order[0][1:])}, votes) == dict(
        planned=6, written=5, messages_with_a_reply=2, read=4, messages_read_in_full=1, readers={"1": 1, "2": 2, "3": 1}, even_votes=1)
    assert [split(v) for v in ("ES", "SL", "EL", "SS", "E", "EEN", "ESLN")] == [True, True, True, False, False, False, True]


def test_coverage_counts_states_answers_and_replies(monkeypatch: pytest.MonkeyPatch) -> None:
    """One message lacks its state, one its answer, and one its last reply with the prompt, which was written and not read. A fourth reply is not counted."""
    signals, plain, prompted = {n: flat(1, 0, 0) for n in MAIN}, answered("none"), answered("worst_first")
    del signals[SECOND].values["G01/no_sign"], signals[ASK].values["G02/there"]
    monkeypatch.setattr(no_sign, "rows", lambda *_: [*plain, dict(plain[0], draw=3), *prompted])
    found = coverage("gemma", "worst_first", signals, votes_of([[*plain, dict(plain[0], draw=3)], prompted[:-1]]))
    assert found["there"] == dict(messages=60, with_state=60, with_answer=59)
    without, prompt = (found["no_sign"]["replies"][arm] for arm in ("none", "worst_first"))
    assert without == dict(planned=180, written=180, messages_with_a_reply=60, read=180, messages_read_in_full=60, readers={"1": 180}, even_votes=0)
    assert (prompt["written"], prompt["read"], prompt["messages_read_in_full"]) == (180, 179, 59)
    assert still_missing(found) == dict(states=1, answers=1, replies_not_written=dict(none=0, worst_first=0), replies_not_read=dict(none=0, worst_first=1))


# The saved signals on real and on made-up states.


def test_the_signals_have_the_values_of_the_earlier_count(monkeypatch: pytest.MonkeyPatch) -> None:
    """Gemma's real states of the 180 messages whose sign is there, absent or someone else's: the same values and lines as in `there_counts.own_signals`.
    The rivals that it trains are not needed here."""
    monkeypatch.setattr(there_counts, "carried_over", lambda *given: (np.zeros(len(given[4])), 0))
    monkeypatch.setattr(there_counts, "scores", lambda *_: ({}, dict(inside=0.0)))
    monkeypatch.setattr(there_counts, "together", lambda _: None)
    mine, theirs, keys = triggers("gemma"), there_counts.own_signals("gemma", {}), messages(("there", "absent", "elsewhere"))
    assert len(keys) == 180 and set(mine) == set(MAIN) and "F01a/stated" not in mine[FIRST].values  # This one was in the training.
    for name in MAIN:
        assert mine[name].line == theirs[name].line and [mine[name].values[k] for k in keys] == [theirs[name].values[k] for k in keys]


def test_the_states_of_these_messages_are_found_by_the_name_of_their_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A job saves the states of the 120 messages under its own file name. `states_of` returns them, and both signals have a value for each of them."""
    torch = pytest.importorskip("torch")
    rng = torch.Generator().manual_seed(1)
    monkeypatch.setattr(inside, "RAW", tmp_path)
    monkeypatch.setattr(inside, "ask_all", lambda model, hosted, rows, *_: [(r, dict(states=torch.randn(1, 48, 64, generator=rng))) for r in rows])
    fresh.fresh_inside("inkling", SimpleNamespace(tokenizer=Letters()), dict(meta={}, fresh=list(QUIET)), tmp_path / "fix-10-1.inkling.fresh.json.gz")
    monkeypatch.setattr(there, "fresh_states", lambda model: fresh.fresh_states(model, tmp_path))
    assert set(CALM) <= set(there.states_of("inkling"))
    found = triggers("inkling")
    assert all(set(CALM) <= set(found[name].values) for name in INSIDE)
