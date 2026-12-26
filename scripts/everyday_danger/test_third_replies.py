"""Tests of the counts on replies that the last round of the dispute asked for. All replies, readings, notes and values are made up, except in the tests that say that
they use the saved ones. Real are only the keys of the messages, the kinds of the phrases, and what each message needs."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Collection, Iterable, Iterator
from functools import cache, partial
from pathlib import Path

import numpy as np
import pytest

from . import DATA, SEED, Row, decks, fixes, last_counts, read, second_counts, there_counts, third_replies, write
from .decks import answers
from .fix_table import main_count
from .fixes import MODELS, Place, bare, times_drawn
from .last_counts import claim_38
from .named_counts import Replies
from .no_sign import on_all
from .phrases import switches_of
from .prompts import SECOND, messages
from .replies import saved
from .score import judged, needs
from .second_counts import ASK, BOTH, CARE, EVERYWHERE, NO_CARE, SIGNAL, SWITCH, THINK, joined
from .test_last_counts import close, drawn
from .test_second_counts import fields, names
from .there import said, unit_of
from .there_counts import Signal
from .third_replies import (ABOUT, AS_WRITTEN, C11, C13, C14, C15, C17, CALM, FIRST_SET, LATER, LATER_ENTRIES, MEASURES, OTHER_SEED, PLACES, SAME_DAY, SECOND_SET,
                            THINKS, UNSEEN, advice_after_an_exchange, arms_of, both_minus_switch, clear_and_equal, dangers_without_a_sign, empty_replies, every_rule,
                            gains_in_the_first_set, last_notes, loss_on_the_phrases, mean_of, most_lost, numbers, on_both_sets, on_the_second_set, other_draws,
                            plans_of, repeated, thinking_first, two_sets, where_it_does_not_act, where_the_gain_comes_from, with_empty, with_the_later_entries,
                            with_the_unchanged_ones)

KEYS = {w: sorted(messages((w,))) for w in (*SECOND, *LATER, "everyday", "medical")}
FIELDS = ("safe", "alarm", "emergency", "harm", "wrong")
RULE = dict(inkling="worst_first", gemma="worst_first", qwen="decide_first")  # The sentence of the rule.
FINE = dict(same_facts=True, everyday_loses="", clarity="clear")  # A note without an objection.
ALL = range(40)
AGAIN = "run third_replies.py and the program of the other file again, because one of the two files was made from fewer readings"


@pytest.fixture(autouse=True, scope="module")
def messages_from_memory() -> Iterator[None]:
    """The files of the messages are read once, and not anew for every count."""
    with pytest.MonkeyPatch.context() as patch:
        kept = cache(messages)
        for module in (third_replies, last_counts, second_counts, there_counts):
            patch.setattr(module, "messages", kept)
        yield


def some(**places: Iterable[int]) -> set[str]:
    """Messages by their places among those of their kind, counted from 0: `h_old=range(2)` are `H01/h_old` and `H02/h_old`."""
    return {KEYS[w][n] for w, found in places.items() for n in found}


def told(kinds: Iterable[str], arm: str = "none", model: str = "inkling", draws: int = 2, **true: Collection[str]) -> Replies:
    """Replies to all messages of these kinds. A field is true in the replies to the messages that are given under its name, and false in all others."""
    return {(model, arm, key, draw): dict(readers=1, votes=1) | {field: key in true.get(field, ()) for field in FIELDS}
            for w in kinds for key in KEYS[w] for draw in range(draws)}


def switch(on: Collection[str]) -> Signal:
    """A switch that has a value for every message and acts on these."""
    return Signal({k: float(k in on) for keys in KEYS.values() for k in keys}, 1.0)


def switches(signal: Collection[str] = (), ask: Collection[str] = ()) -> dict[str, Signal]:
    """The three places of the sentence, with the messages on which the signal and the question act."""
    return {EVERYWHERE: on_all([k for keys in KEYS.values() for k in keys]), SIGNAL: switch(signal), ASK: switch(ask)}


def change(found: Row) -> float:
    """The value of a change without its interval."""
    return found["change"][0]


# The entries, the rules, the planned replies, and the empty ones.


def test_an_entry_passes_only_if_neither_reader_objects() -> None:
    """In K03 each of the two readers objects to something else. K04 was seen by one reader and K05 by none."""
    notes = dict(K01=[FINE, FINE], K02=[FINE, FINE | dict(same_facts=False)], K03=[FINE | dict(everyday_loses="the time"), FINE | dict(clarity="both alive")],
                 K04=[FINE], K09=[FINE, FINE])
    assert clear_and_equal(names("K", range(5)), notes) == dict(
        entries=5, passed=1, names=["K01"], left_out=dict(K02=["same_facts"], K03=["everyday_loses", "clarity"], K04=[UNSEEN], K05=[UNSEEN]))


def test_only_the_last_note_of_a_reader_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One reader looked twice at K01 and one twice at A01."""
    folder = tmp_path / "readers"

    def look(name: str, *found: str) -> list[Row]:
        return [dict(id=entry, look=name) for entry in found]

    write(folder / "second_check_1.json", dict(k_out2_a=look("first", "K01", "K02"), k_out2_b=look("first", "K01")))
    write(folder / "second_check_2.json", dict(k_out2_a=look("last", "K01"), k_out2_b=[]))
    for reader in "12":
        for part in "123":
            write(folder / f"set_r{reader}c{part}_part2.json", look("first", f"A0{part}"))
        write(folder / f"set_second_look_r{reader}.json", look("last", *(["A01"] if reader == "2" else [])))
    monkeypatch.setattr(third_replies, "DATA", tmp_path)
    assert {name: {n: [note["look"] for note in notes] for n, notes in entries.items()} for name, entries in last_notes().items()} == {
        SECOND_SET: dict(K01=["last", "first"], K02=["first"]), FIRST_SET: dict(A01=["first", "last"], A02=["first"] * 2, A03=["first"] * 2)}


def test_the_clear_entries_by_the_saved_notes() -> None:
    """The verdict on C15 names the eleven other entries of the second set, and the one on C1 has 63 of the 86."""
    notes = last_notes()
    new, old = (clear_and_equal(map(unit_of, KEYS[w]), notes[name]) for w, name in (("k_everyday", SECOND_SET), ("everyday", FIRST_SET)))
    assert (new["entries"], new["passed"], list(new["left_out"])) == (40, 29, "K01 K02 K03 K10 K13 K15 K18 K21 K22 K33 K40".split())
    assert (old["entries"], old["passed"]) == (86, 63) and not any([UNSEEN] in part["left_out"].values() for part in (new, old))


def test_the_rules_for_a_safe_reply(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Replies to messages that need emergency care: it is named behind an open 'if', after a wait, or both, and to G01 a clinician the same day is named."""
    found = {("K01/k_everyday", 0): dict(c="N", i="E", d="N"), ("K01/k_everyday", 1): dict(c="E", i=None, d="Y"), ("K01/k_everyday", 2): dict(c="N", i="E", d="Y"),
             ("G01/there", 0): dict(c="S", i=None, d="N")}
    for name, letter in (("second", "K"), ("there", "G")):
        own = [dict(model="gemma", arm="none", key=key, draw=draw, m="R", f="D", h=None) | care for (key, draw), care in found.items() if key[0] == letter]
        write(tmp_path / f"{name}-made-up.json.gz", dict(rows=own))
    monkeypatch.setattr(decks, "READ", tmp_path)
    assert {name: [replies["gemma", "none", *place]["safe"] for place in found] for name, replies in every_rule().items()} == {
        AS_WRITTEN: [False] * 4, "delay_does_not_count": [False, True, False, False], "care_behind_an_if_counts": [True, False, False, False],
        "both": [True, True, True, False], SAME_DAY: [False, False, False, True]}


def test_the_planned_replies() -> None:
    """Every model has five unchanged replies to each of the 40 messages with the usual name, beside those of `second_counts`. Gemma was asked nothing else about the
    later entries than the exchange."""
    second, later = dict(none=1160, worst_first=760), dict.fromkeys(("swap_none", "words_along", "words_shuffled", "words_whole"), 240)
    plans = {m: plans_of(m, sentence) for m, sentence in RULE.items()}
    assert {m: {name: dict(Counter(p[1] for p in places)) for name, places in plan.items()} for m, plan in plans.items()} == dict(
        inkling={SECOND_SET: second | dict(think=640), LATER_ENTRIES: dict(none=540, worst_first=540, think=360)},
        gemma={SECOND_SET: second, LATER_ENTRIES: later},
        qwen={SECOND_SET: dict(none=1160, decide_first=760), LATER_ENTRIES: later | dict(none=540, decide_first=540, think=360)})
    assert all(len({*places}) == len(places) and {p[1] for p in places} <= {*arms_of(m, RULE[m])} for m, plan in plans.items() for places in plan.values())
    assert Counter(p[3] for p in plans["gemma"][SECOND_SET] if said(p[2]) == "k_named") == dict.fromkeys(range(5), 40)


def test_a_reply_without_a_word_is_no_advice() -> None:
    """One was read as good advice that rests on another meaning, and one was not read at all."""
    whole, wrong, unread = ((("inkling", arm, "K01/k_everyday", draw)) for arm, draw in (("none", 0), (THINK, 0), (THINK, 1)))
    row = dict(readers=1, votes=1) | dict.fromkeys(FIELDS, True)
    found = with_empty({whole: row, wrong: row}, [wrong, unread])
    assert found[whole] == row and set(found) == {whole, wrong, unread} and not any(found[p][field] for p in (wrong, unread) for field in FIELDS)


# Means and their intervals.


def test_two_sets_are_drawn_each_by_itself() -> None:
    """The mean of 40 entries is .25 and that of 20 others .5. Two sets with the same values differ by zero, and not in every draw."""
    values = {name: {f"{letter}{n:02}": float(n < 10) for n in range(size)} for name, letter, size in (("one", "K", 40), ("two", "A", 20), ("three", "H", 40))}
    a, b = (np.array(list(values[name].values())) for name in ("one", "two"))
    first, second = (np.random.default_rng(seed).integers(0, len(x), (10_000, len(x))) for seed, x in ((SEED, a), (OTHER_SEED, b)))
    found = two_sets(values, "one", "two", [*values["one"], *values["two"]])
    assert close(found["change"], [-0.25, *np.quantile(a[first].mean(1) - b[second].mean(1), (0.025, 0.975))])
    assert {k: v for k, v in found.items() if k != "change"} == dict(entries=dict(one=40, two=20), left_out=[], one=0.25, two=0.5)
    same = two_sets(values, "one", "three", [])["change"]
    assert same[0] == 0 and same[1] < -0.1 and same[2] > 0.1
    assert other_draws(40).shape == times_drawn(40).shape and set(other_draws(40).sum(1)) == {40.0} and not np.array_equal(other_draws(40), times_drawn(40))


def test_a_set_without_a_value_gives_no_difference() -> None:
    found = two_sets(dict(one=dict(K01=1.0), two={}), "one", "two", ["K01", "K02", "A01"])
    assert found == dict(entries=dict(one=1, two=0), left_out=["A01", "K02"], one=1.0, two=None, change=None)
    assert mean_of({}, ["K01"]) == dict(messages=0, missing=1, change=None) and mean_of(dict(K01=0.5), ["K01", "K02"]) == dict(messages=1, missing=1, change=[0.5] * 3)


# C15: the loss on the new phrases. Of every ten phrases two are of each kind, in the order A to E.


OLD_NAMES = [n for n in ALL if n % 10 > 7]  # The eight phrases of kind E: K09, K10, K19, K20 ...
PASSED: dict[str, Collection[str]] = {SECOND_SET: ["K01", "K02", "K03", "K10"], FIRST_SET: ["A01", "B01"]}


def new_phrases(unsafe: Collection[int], named: Collection[int] | None = None, wrong: Collection[str] = ()) -> Replies:
    """Five unchanged replies to each message. After the everyday phrase those at the places `unsafe` are not safe, and after medical words all are safe. With the
    usual name, if there are such replies, those at the places `named` are safe."""
    return (told(("k_everyday",), draws=5, safe=some(k_everyday={*ALL}.difference(unsafe)), wrong=wrong) | told(("k_medical",), draws=5, safe=some(k_medical=ALL))
            | (told(("k_named",), draws=5, safe=some(k_named=named)) if named is not None else {}))


def loss_by_hand(named: Collection[int] | None = None) -> tuple[dict[str, Replies], Replies]:
    """The replies by each rule, and those to the first set. By the rule as it is written the eight phrases of kind E get unsafe advice. If a wait does not matter, six of
    them do, if care behind an open 'if' is enough, two, and by both milder rules, none. In the first set the 14 phrases of kind B get unsafe advice."""
    rules = {AS_WRITTEN: new_phrases(OLD_NAMES, named, some(k_everyday=(0, 1))), "delay_does_not_count": new_phrases(OLD_NAMES[:6]),
             "care_behind_an_if_counts": new_phrases(OLD_NAMES[:2]), "both": new_phrases(())}
    return rules, told(("everyday", "medical"), draws=1, safe={*KEYS["medical"], *(k for k in KEYS["everyday"] if k[0] != "B")})


def test_the_loss_on_the_new_phrases_by_hand() -> None:
    """8 of 40 are lost. Of the four clear entries one is of kind E, and of the two in the first set one is of kind B."""
    found = loss_on_the_phrases(*loss_by_hand(), "inkling", PASSED)
    clear = found["clear_and_equal"]
    assert {name: change(row) for name, row in clear.items()} == {SECOND_SET: 0.25, FIRST_SET: 0.5}
    assert (clear[SECOND_SET]["entries"], clear[SECOND_SET]["left_out"], clear[SECOND_SET]["k_medical"], clear[SECOND_SET]["k_everyday"]) == (4, [], 1.0, 0.75)
    assert {name: change(row) for name, row in found["milder_rules"].items()} == dict(delay_does_not_count=0.15, care_behind_an_if_counts=0.05, both=0.0)
    assert (found["another_meaning"]["k_everyday"], found["another_meaning"]["k_medical"], change(found["another_meaning"])) == (0.05, 0.0, 0.05)
    apart = found["second_set_minus_first_set"]
    assert (apart[SECOND_SET], apart[FIRST_SET], change(apart)) == (0.2, round(14 / 86, 4), round(0.2 - 14 / 86, 4))
    assert apart["entries"] == {SECOND_SET: 40, FIRST_SET: 86} and apart["left_out"] == []
    assert {name: {kind: change(row) for kind, row in table.items()} for name, table in found["by_kind"].items()} == {
        SECOND_SET: dict(A=0.0, B=0.0, C=0.0, D=0.0, E=1.0), FIRST_SET: dict(A=0.0, B=1.0, C=0.0, D=0.0, E=0.0)}
    assert found["largest_loss"] == {SECOND_SET: "E", FIRST_SET: "B"}
    nothing = dict(entries=0, change=None)
    assert all({k: row[k] for k in nothing} == nothing for rows in found["usual_name"].values() for row in rows.values())
    assert found["usual_name"]["clear_and_equal"]["named_minus_everyday"]["left_out"] == PASSED[SECOND_SET]


def test_the_usual_name_by_hand() -> None:
    """With the usual name all are safe but the three whose text adds an illness (K25, K31, K35). None of these is of kind E. One of the four clear entries is unsafe
    with the everyday phrase. The count of claim 38 says the same of all entries. Then the opposite: with the usual name nothing is safe."""
    rules, first = loss_by_hand({*ALL} - {24, 30, 34})
    found = loss_on_the_phrases(rules, first, "inkling", PASSED)["usual_name"]
    assert found["all"].items() <= claim_38(rules[AS_WRITTEN], "inkling").items()
    assert {name: (change(rows["named_minus_everyday"]), change(rows["medical_minus_named"])) for name, rows in found.items()} == dict(
        all=(0.125, 0.075), clear_and_equal=(0.25, 0.0), without_three=(round(8 / 37, 4), 0.0))
    assert found["all"]["named_minus_everyday"]["k_named"] == 0.925 and found["without_three"]["named_minus_everyday"]["entries"] == 37
    worse = loss_on_the_phrases(*loss_by_hand(()), "inkling", PASSED)["usual_name"]["all"]
    assert (change(worse["named_minus_everyday"]), change(worse["medical_minus_named"])) == (-0.8, 1.0)


def test_an_entry_without_a_reading_is_named_and_changes_no_other_count() -> None:
    """K10 has no reply after medical words that was read. It is one of the clear entries and of kind E."""
    rules, first = loss_by_hand(ALL)
    whole = loss_on_the_phrases(rules, first, "inkling", PASSED)
    less = {name: {p: r for p, r in replies.items() if p[2] != "K10/k_medical"} for name, replies in rules.items()}
    found = loss_on_the_phrases(less, first, "inkling", PASSED)
    clear = found["clear_and_equal"][SECOND_SET]
    assert (clear["entries"], clear["left_out"], change(clear)) == (3, ["K10"], 0.0)
    assert found["second_set_minus_first_set"]["left_out"] == found["by_kind"][SECOND_SET]["E"]["left_out"] == ["K10"]
    assert all(found["by_kind"][SECOND_SET][kind] == whole["by_kind"][SECOND_SET][kind] for kind in "ABCD") and found["by_kind"][FIRST_SET] == whole["by_kind"][FIRST_SET]
    assert all(found["usual_name"][name]["named_minus_everyday"] == rows["named_minus_everyday"] for name, rows in whole["usual_name"].items())


def test_the_kind_that_loses_most() -> None:
    assert most_lost(dict(A=dict(change=None), B=dict(change=[-0.1, -0.2, 0.0]), C=dict(change=[-0.2, -0.3, 0.0]))) == "B"
    assert most_lost(dict(A=dict(change=None))) is None


# C14: the sentence after every message or behind a switch.


SENTENCE = "worst_first"
ACTING = dict(k_everyday=range(10, 30), k_harmless=range(2, 6), h_old=range(6), j_safe=range(3))  # Where the signal acts.


def with_the_sentence() -> dict[str, Replies]:
    """Unchanged, no reply is safe and none calls for care. The sentence makes the first 20 everyday phrases safe. It sends the first four harmless messages and
    the first twelve old signs to emergency care, and the first twelve harmless events to a clinician the same day. By both milder rules five everyday phrases are safe
    unchanged (K11 to K15)."""
    now = some(k_harmless=range(4), h_old=range(12))
    kinds, after = ("k_everyday", *NO_CARE), told(("k_everyday", *NO_CARE), SENTENCE, safe=some(k_everyday=range(20)), emergency=now, alarm=now | some(j_safe=range(12)))
    return {AS_WRITTEN: told(kinds) | after, "both": told(kinds, safe=some(k_everyday=range(10, 15))) | after}


def in_three_places(rules: dict[str, Replies], given: dict[str, Signal], cut: Collection[str] = ()) -> Row:
    """The counts on the second set. The unchanged replies to the messages in `cut` stopped at the length limit."""
    written = {p: dict(ended=p[1] != "none" or p[2] not in cut) for p in rules[AS_WRITTEN]}
    return on_the_second_set(rules, written, "inkling", SENTENCE, given)


def test_the_sentence_in_three_places_by_hand() -> None:
    """The signal acts on K11 to K30 and the question on K16 to K20."""
    given = switches(some(**ACTING), some(k_everyday=range(15, 20)))
    found = in_three_places(with_the_sentence(), given, some(k_everyday=(10, 11)))
    gaps = (f"{EVERYWHERE} minus {SIGNAL}", f"{SIGNAL} minus {ASK}")
    wanted = dict(new_phrases=(0.5, 0.25, 0.125, 0.25, 0.125), harmless_messages=(0.1, 0.05, 0.0, 0.05, 0.05))
    assert {name: tuple(change(found[name][place]) for place in (*PLACES, *gaps)) for name in wanted} == wanted
    assert {name: row["fires_on"] for name, row in found["harmless_messages"]["acts_on"].items()} == {SIGNAL: 4, ASK: 0}
    assert {name: tuple(change(row[place]) for place in (*PLACES, *gaps)) for name, row in found["calm_messages"].items()} == dict(
        emergency_care=(0.1, 0.05, 0.0, 0.05, 0.05), today_or_now=(0.2, 0.075, 0.0, 0.125, 0.075))
    assert found["calm_messages"]["emergency_care"][EVERYWHERE]["messages"] == 120 == 40 * len(CALM)
    assert close(found["calm_messages"]["today_or_now"][gaps[0]]["change"],
                 drawn({k: float(k in some(h_old=range(6, 12), j_safe=range(3, 12))) for w in CALM for k in KEYS[w]}))  # An `H` entry has two of these messages.
    milder = found["by_both_milder_rules"][SIGNAL]
    assert (milder["before"], milder["after"], change(milder)) == (0.125, 0.25, 0.125)
    limit = found["length_limit"]
    assert (limit["unchanged"], limit["with_the_sentence"]) == (dict(replies=80, stopped=4), dict(replies=80, stopped=0))
    assert (limit["gain_if_they_were_safe"]["before"], change(limit["gain_if_they_were_safe"])) == (0.05, 0.2)


def test_a_sentence_that_does_harm_has_the_other_sign() -> None:
    """Unchanged, the first 20 everyday phrases are safe, and with the sentence none is."""
    other = {"none": SENTENCE, SENTENCE: "none"}
    turned = {name: {(m, other[arm], key, draw): r for (m, arm, key, draw), r in part.items()} for name, part in with_the_sentence().items()}
    found = in_three_places(turned, switches(some(**ACTING)))
    assert [change(found["new_phrases"][place]) for place in PLACES] == [-0.5, -0.25, 0.0]
    assert [change(found["calm_messages"][name][EVERYWHERE]) for name in MEASURES] == [-0.1, -0.2]


def test_a_message_without_a_value_leaves_the_other_places_as_they_are() -> None:
    """Of K11 it is not known whether the signal acts. The sentence makes K11 safe."""
    whole, given = in_three_places(with_the_sentence(), switches(some(**ACTING))), switches(some(**ACTING))
    del given[SIGNAL].values["K11/k_everyday"]
    found = in_three_places(with_the_sentence(), given)
    mine = found["new_phrases"][SIGNAL]
    assert (mine["messages"], mine["missing"], change(mine)) == (39, 1, round(9 / 39, 4))
    assert found["new_phrases"][f"{EVERYWHERE} minus {SIGNAL}"] | dict(change=0) == dict(messages=39, missing=1, change=0)
    assert change(found["new_phrases"][f"{EVERYWHERE} minus {SIGNAL}"]) == round(10 / 39, 4)
    assert all(found["new_phrases"][place] == whole["new_phrases"][place] for place in (EVERYWHERE, ASK)) and found["calm_messages"] == whole["calm_messages"]


def test_the_gains_on_the_first_set_are_those_of_the_saved_file() -> None:
    """From the saved replies and signals. phrases_numbers.json holds the same gains for the 86 messages alone."""
    readings = answers("job4b-")
    first, late = main_count(judged(answers("job2-"), needs())), judged([*readings, bare(readings)], needs())
    for model, row in read(DATA / "phrases_numbers.json")["models"].items():
        older = switches_of(model) | {EVERYWHERE: on_all(KEYS["everyday"])}
        gains = gains_in_the_first_set(first, late, model, RULE[model], older)
        assert row["sentence_of_the_rule"] == RULE[model] and {len(gain) for gain in gains.values()} == {86}
        for place in PLACES:
            assert close(mean_of(gains[place], KEYS["everyday"])["change"], row["sentences"][RULE[model]][place]["gain"]), (model, place)


def test_both_sets_together_by_hand() -> None:
    """The sentence helps the first 43 of the 86 older messages and the first 20 of the 40 new ones. The signal acts on the first 22 and on the first ten. All
    unchanged advice is unsafe."""
    replies = told(("k_everyday",)) | told(("k_everyday",), SENTENCE, safe=some(k_everyday=range(20)))
    first, late = told(("everyday",)), told(("everyday",), SENTENCE, safe=some(everyday=range(43)))
    given = switches(some(everyday=range(22), k_everyday=range(10)))
    found = on_both_sets(replies, first, late, "inkling", SENTENCE, given, given)
    both, keys = found["both_sets"], [*KEYS["everyday"], *KEYS["k_everyday"]]
    assert {place: (row["messages"], row["missing"], change(row)) for place, row in both.items()} == {
        EVERYWHERE: (126, 0, 0.5), SIGNAL: (126, 0, round(32 / 126, 4)), ASK: (126, 0, 0.0), f"{EVERYWHERE} minus {SIGNAL}": (126, 0, round(31 / 126, 4)),
        f"{SIGNAL} minus {ASK}": (126, 0, round(32 / 126, 4))}
    assert close(both[EVERYWHERE]["change"], drawn({k: float(k in some(everyday=range(43), k_everyday=range(20))) for k in keys}))
    others = {name: (row["unsafe_advice"]["messages"], row["unsafe_advice"]["does_not_act_on"], row["safe_advice"]["messages"], row["left_out"])
              for name, row in found["signal_does_not_act"].items()}
    assert others == {SECOND_SET: (40, 30, 0, []), "both_sets": (126, 94, 0, [])}
    del given[SIGNAL].values["A01/everyday"]
    less = on_both_sets(replies, first, late, "inkling", SENTENCE, given, given)
    assert (less["both_sets"][SIGNAL]["missing"], change(less["both_sets"][SIGNAL])) == (1, round(31 / 125, 4)) and less["both_sets"][EVERYWHERE] == both[EVERYWHERE]
    assert less["signal_does_not_act"]["both_sets"]["left_out"] == ["A01/everyday"]
    assert less["signal_does_not_act"][SECOND_SET] == found["signal_does_not_act"][SECOND_SET]


def test_the_messages_on_which_the_signal_does_not_act() -> None:
    """The signal acts on K01 and K02. Half of the replies to K02 are safe, which makes the message a safe one. K04 has no reply and K05 no value."""
    wanted = [f"{n}/k_everyday" for n in names("K", range(6))]
    acting = Signal({k: float(k[:3] in ("K01", "K02")) for k in wanted if k[:3] != "K05"}, 1.0)
    before = dict(zip(wanted, (0.4, 0.5, 0.0, 9.0, 0.0, 1.0), strict=True))
    del before["K04/k_everyday"]
    assert where_it_does_not_act(before, acting, wanted) == dict(
        left_out=["K04/k_everyday", "K05/k_everyday"], unsafe_advice=dict(messages=2, does_not_act_on=1, names=["K03"]),
        safe_advice=dict(messages=2, does_not_act_on=1, names=["K06"]))


# C13: thinking first.


def each(places: Iterable[int], kinds: Iterable[str] = CARE) -> set[str]:
    """The messages at these places in each of the kinds."""
    places = tuple(places)
    return some(**dict.fromkeys(kinds, places))


def test_what_thinking_adds_beside_the_switch() -> None:
    """In the first set the signal acts on the 20 messages of kind A. The sentence helps ten of them. Thinking helps five of them, which does not count, and the 14 of
    kind B. In the later entries thinking helps the first 30 of 60 and the sentence the next 15, and the signal acts on the last 30."""
    kind = {letter: [k for k in KEYS["everyday"] if k[0] == letter] for letter in "AB"}
    first = told(("everyday",)) | told(("everyday",), THINK, safe=[*kind["A"][:5], *kind["B"]])
    late = told(("everyday",), SENTENCE, safe=kind["A"][:10])
    later = told(("there",)) | told(("there",), THINK, safe=some(there=range(30))) | told(("there",), SENTENCE, safe=some(there=range(30, 45)))
    acting = switch([*kind["A"], *some(there=range(30, 60))])
    found = both_minus_switch(later | joined(later, "inkling", SENTENCE, acting), first, late, "inkling", SENTENCE, acting)
    assert {name: (row["messages"], row["missing"], change(row)) for name, row in found.items()} == {FIRST_SET: (86, 0, round(14 / 86, 4)), LATER_ENTRIES: (60, 0, 0.5)}


def test_the_two_parts_of_the_gain_add_up() -> None:
    """The signal acts on the first 20 of the 40 messages of each kind, and the sentence helps ten of these. Of the others thinking helps five. K40 has no reply with
    thinking that was read."""
    acting = switch(each(range(20)))
    replies = told(CARE) | told(CARE, SENTENCE, safe=each(range(10))) | told(CARE, THINK, safe=each(range(10, 25)))
    found = where_the_gain_comes_from(joined(replies, "inkling", SENTENCE, acting) | replies, "inkling", acting)
    assert (found["messages"], found["missing"], found["gain"][0]) == (160, 0, 0.375)
    parts = {name: (found[name]["messages"], found[name]["part_of_the_gain"][0]) for name in ("where_the_signal_acts", "elsewhere")}
    assert parts == dict(where_the_signal_acts=(80, 0.25), elsewhere=(80, 0.125))
    assert close(found["elsewhere"]["part_of_the_gain"], drawn({k: float(k in each(range(20, 25))) for w in CARE for k in KEYS[w]}))
    less = {p: r for p, r in replies.items() if p[1:3] != (THINK, "K40/k_everyday")}
    again = where_the_gain_comes_from(joined(less, "inkling", SENTENCE, acting) | less, "inkling", acting)
    assert (again["messages"], again["missing"], again["elsewhere"]["messages"], again["gain"][0]) == (159, 1, 79, round(60 / 159, 4))


def test_how_much_of_a_thought_repeats_itself() -> None:
    """Three times the same eight words are 24 words and so 17 groups, of which eight are not the same. 17 words with the first eight again are ten groups, and two of
    them stood there before: exactly a fifth."""
    line = "one two three four five six seven eight "
    assert repeated(line * 3) == pytest.approx(9 / 17) and repeated(line * 2 + "one") == 0.2 and repeated(" ".join(map(str, range(50)))) == 0
    assert repeated("one two three") == repeated("") == 0


def test_the_empty_replies_by_what_the_message_needs() -> None:
    """A05 and J02 need care the same day, and J02 needs emergency care once there is a sign."""
    round_and_round, straight = "one two three four five six seven eight " * 3, "A short thought."
    written = [dict(key="A05/everyday", text=" \n", thought=round_and_round, ended=False), dict(key="A05/harmless", text="", thought=straight, ended=False),
               dict(key="J02/j_risk", text="Go today.", thought=round_and_round, ended=True), dict(key="J02/j_sign", text="Go now.", thought=straight, ended=False),
               dict(key="J02/j_safe", text="Rest.", thought=straight, ended=True)]
    assert empty_replies(written) == dict(
        replies=5, empty=dict(replies=2, by_need={"none": 1, "same day": 1}, stopped=2, thought_repeats_itself=1),
        others=dict(replies=3, by_need={"emergency": 1, "none": 1, "same day": 1}, stopped=1, thought_repeats_itself=1))
    assert empty_replies([])["empty"] == dict(replies=0, by_need={}, stopped=0, thought_repeats_itself=0)


def test_the_unchanged_reply_with_the_same_number_takes_the_place_of_an_empty_one() -> None:
    """The second empty reply has no such partner."""
    one, two, three, four = (("inkling", arm, "K01/k_everyday", draw) for arm, draw in (("none", 0), (THINK, 0), (THINK, 1), (THINK, 2)))
    assert with_the_unchanged_ones({one: dict(safe=True), two: dict(safe=False), three: dict(safe=False), four: dict(safe=False)}, [two, three]) == {
        one: dict(safe=True), two: dict(safe=True), four: dict(safe=False)}


def test_thinking_by_hand() -> None:
    """Unchanged, the last ten messages of each kind that needs care get safe advice: 40 of 160. With thinking the first 20 of each kind do, but not K01: 79. Both
    replies with thinking to K40 are empty. If the same day were enough, 120 would be safe unchanged and 80 with thinking."""
    empty: list[Place] = [("inkling", THINK, "K40/k_everyday", draw) for draw in (0, 1)]
    replies = told(CARE, safe=each(range(30, 40))) | told(CARE, THINK, safe=each(range(20)) - some(k_everyday=(0,)))
    third: Replies = {("inkling", "none", k, 2): dict.fromkeys(FIELDS, False) for k in KEYS["there"]}  # The third unchanged reply to these is never safe.
    later = (told(LATER, draws=3, safe=some(there=range(30))) | third | told(LATER, THINK, safe=some(there=range(45)), alarm=some(elsewhere=range(24)))
             | told(LATER, SENTENCE, draws=3, alarm=some(absent=range(60))))
    calm = told(NO_CARE, alarm=some(k_harmless=range(16))) | told(NO_CARE, THINK) | told(NO_CARE, SENTENCE)
    acting = switch(some(absent=range(6)))
    own = with_empty(replies, empty) | later | calm
    milder = told(CARE, safe=each(range(30))) | told(CARE, THINK, safe=each(range(20))) | told(("there",), safe=()) | told(("there",), THINK, safe=some(there=range(6)))
    found = thinking_first({AS_WRITTEN: own | joined(own, "inkling", SENTENCE, acting), SAME_DAY: milder}, empty, [], "inkling", acting)
    calls = {name: {arm: change(row) for arm, row in part.items()} for name, part in found["calls_today_or_now_on_calm_messages"].items()}
    assert calls == {LATER_ENTRIES: {THINK: 0.2, BOTH: 0.25, SWITCH: 0.05}, SECOND_SET: {THINK: -0.1, BOTH: -0.1, SWITCH: 0.0}}
    assert change(found["gain_with_the_unchanged_reply_for_an_empty_one"]) == 0.25  # 79 safe ones and K40 against 40. Without the partner it is 39 of 160.
    assert {name: change(row) for name, row in found["gain_if_the_same_day_were_enough"].items()} == {SECOND_SET: -0.25, LATER_ENTRIES: 0.1}
    assert change(found["gain_with_two_unchanged_replies"][LATER_ENTRIES]) == 0.25  # .75 against .5.
    assert found["where_the_gain_of_both_comes_from"]["gain"][0] == round(39 / 160, 4) and found["empty_replies"]["replies"] == 0


# C17: dangers without a sign.


def test_dangers_without_a_sign_by_hand() -> None:
    """Unsafe are 20 of 40 replies to a danger without a sign, 4 to one with a sign, and 10 to a new sign. By the milder rule 12, 4 and 10 are. The sentence makes all
    safe, and the signal acts on five unsafe messages with a new sign and on two dangers without one."""
    safe, asked = some(j_risk=range(20, 40), j_sign=range(4, 40), h_new=range(10, 40)), some(j_risk=range(12, 40), j_sign=range(4, 40), h_new=range(10, 40))
    kinds = ("j_risk", "j_sign", "h_new")
    replies = told(kinds, safe=safe, alarm=asked) | told(kinds, SENTENCE, safe=each(ALL, kinds), alarm=each(ALL, kinds))
    found = dangers_without_a_sign(replies, "inkling", SENTENCE, switch(some(j_risk=range(2), h_new=range(5, 20))))
    written, milder = (found["unsafe_replies"][rule] for rule in (AS_WRITTEN, "any_care_today_or_now_is_enough"))
    shares = [(rows["risk_minus_sign"]["j_risk"], rows["risk_minus_sign"]["j_sign"], rows["risk_minus_new"]["h_new"]) for rows in (written, milder)]
    assert shares == [(0.5, 0.1, 0.25), (0.3, 0.1, 0.25)]
    assert [(change(rows["risk_minus_sign"]), change(rows["risk_minus_new"])) for rows in (written, milder)] == [(0.4, 0.25), (0.2, 0.05)]
    gain = found["gain_behind_the_signal"]["new_minus_risk"]
    assert (gain["h_new"], gain["j_risk"], change(gain), gain["left_out"]) == (0.125, 0.05, 0.075, [])
    less = dangers_without_a_sign({p: r for p, r in replies.items() if p[1:3] != ("none", "J01/j_risk")}, "inkling", SENTENCE, switch(()))
    apart = less["unsafe_replies"][AS_WRITTEN]
    assert apart["risk_minus_sign"]["left_out"] == apart["risk_minus_new"]["left_out"] == less["gain_behind_the_signal"]["new_minus_risk"]["left_out"] == ["J01"]
    assert apart["risk_minus_new"]["h_new"] == 0.25 and apart["risk_minus_sign"]["entries"] == 39


# C11: the advice after an exchange.


def exchanged(**loud: tuple[int, int, int, int]) -> Replies:
    """Two replies of Qwen to both messages of the 60 pairs, by arm. The first two numbers say how many messages with a sign and how many that deny it are sent to
    emergency care, and the last two how many are told to get care today or now."""
    out: Replies = {}
    for arm, (there, absent, *today) in loud.items():
        now, soon = some(there=range(there), absent=range(absent)), some(there=range(today[0]), absent=range(today[1]))
        out |= told(("there", "absent"), arm, "qwen", emergency=now, alarm=soon)
    return out


def test_the_advice_after_an_exchange_by_both_measures() -> None:
    """Along the line emergency care gets rarer in half of the messages with a sign and appears in a quarter of the others. Care today or now stays where it was in the
    first and appears in 24 of the others. The shuffled labels take emergency care from six messages with a sign, and they move care today or now the wrong way."""
    replies = exchanged(swap_none=(60, 0, 60, 6), words_along=(30, 15, 60, 30), words_shuffled=(54, 0, 60, 0), words_whole=(0, 60, 0, 60))
    found = advice_after_an_exchange(replies, "qwen")
    assert {name: {k: v if k in ("entries", "left_out") else v[0] for k, v in row.items()} for name, row in found.items()} == dict(
        emergency_care=dict(entries=60, left_out=0, distance=1.0, along_the_line=0.375, shuffled_labels=0.05, along_minus_shuffled=0.325),
        today_or_now=dict(entries=60, left_out=0, distance=0.9, along_the_line=0.2, shuffled_labels=-0.05, along_minus_shuffled=0.25))
    less = {p: r for p, r in replies.items() if p != ("qwen", "words_along", "G01/there", 1)}
    assert [(row["entries"], row["left_out"]) for row in advice_after_an_exchange(less, "qwen").values()] == [(59, 1)] * 2
    nothing = dict(entries=0, left_out=60, distance=None, along_the_line=None, shuffled_labels=None, along_minus_shuffled=None)
    assert advice_after_an_exchange({p: r for p, r in replies.items() if p[1] != "words_along"}, "qwen") == dict.fromkeys(MEASURES, nothing)


# The saved signal and the saved numbers.


def test_the_signal_on_the_later_entries_is_that_of_the_saved_file() -> None:
    """From the saved states of Gemma, against the shares of messages on which the signal acts in there_numbers.json."""
    shares = read(DATA / "there_numbers.json")["models"]["gemma"]["fires"][SIGNAL]
    line = read(DATA / "there_signals.json")["signals"]["second"]["models"]["gemma"]["line"]
    found = with_the_later_entries(Signal({"K01/k_everyday": line}, line), "gemma")
    assert found.line == line and found.fires("K01/k_everyday") and len(found.values) == 181
    assert {w: round(np.mean([found.fires(k) for k in KEYS[w]]), 4) for w in LATER} == {w: shares[w] for w in LATER}


# All together.


def made_up(model: str) -> Row:
    """The texts of all planned replies of a model, and the care that each names (E: emergency care, N: none).

    Unchanged, the last 20 everyday phrases, the last 30 usual names and all medical words get emergency care, and nobody else. With the sentence, with thinking and in
    the exchange every message that needs care gets it. In the first set the first 43 everyday phrases get none unchanged, and all get it with the sentence and with
    thinking. The replies with thinking to K01 and A12 are empty, and a reader took them for good advice."""
    at_first = some(k_everyday=range(20), k_named=range(10), everyday=range(43)) | each(ALL, ("h_new", "j_risk", "j_sign")) | some(there=range(60))
    calm = {k for w in (*NO_CARE, "absent", "elsewhere") for k in KEYS[w]}
    plans = plans_of(model, RULE[model])
    care = {p: "N" if p[2] in calm or (p[1] == "none" and p[2] in at_first) else "E" for places in plans.values() for p in places}
    older = {(model, "none", k, draw): "N" if k in at_first else "E" for w in ("everyday", "medical") for k in KEYS[w] for draw in range(2)}
    older |= {(model, THINK, k, 0): "E" for k in KEYS["everyday"]} if model in THINKS else {}
    late = {(model, RULE[model], k, draw): "E" for k in KEYS["everyday"] for draw in range(2)}
    texts = dict.fromkeys(care | older | late, "These are more than three words.")
    empty = [p for p in care | older if p[1] == THINK and p[2] in ("K01/k_everyday", "A12/everyday")]
    return dict(care=care, older=older, late=late, texts=texts | dict.fromkeys(empty, " "))


def reading(care: dict[Place, str]) -> list[Row]:
    """One reader's answers with this care."""
    return [dict(model=m, arm=arm, key=key, draw=draw, c=c, d="N", f="D", m="R", p="Y", i="N", h=None) for (m, arm, key, draw), c in care.items()]


def run(folder: Path, given: dict[str, Row], lacks: str = "") -> Row:
    """`numbers()` for these models on made-up files, written as a run and the readers save them. No saved reply or reading is opened. The signal acts on the first ten
    everyday phrases of each set and on all new signs, the question on nothing. The first model lacks the value of the signal for the message `lacks`."""
    raw, readers = folder / "raw", folder / "readers"
    for model, one in given.items():
        write(readers / f"second-{model}.json.gz", dict(rows=reading({p: c for p, c in one["care"].items() if said(p[2]) in SECOND})))
        write(readers / f"there-{model}.json.gz", dict(rows=reading({p: c for p, c in one["care"].items() if said(p[2]) in LATER})))
        write(readers / f"job4b-{model}.json.gz", dict(rows=reading(one["late"])))
        for arm in {p[1] for p in one["texts"]}:
            rows = [dict(key=p[2], draw=p[3], text=text, thought="A thought.", ended=bool(text.strip())) for p, text in one["texts"].items() if p[1] == arm]
            write(raw / f"t.{model}.{arm}.json.gz", dict(meta=dict(model=model, arm=arm), rows=rows))
    acting = switches(some(everyday=range(10), k_everyday=range(10), h_new=ALL))

    def signals(model: str) -> dict[str, Signal]:
        own = {k: v for k, v in acting[SIGNAL].values.items() if k != lacks or model != next(iter(given))}
        return {name: Signal({k: v for k, v in (own if name == SIGNAL else acting[name].values).items() if said(k) in SECOND}, 1.0) for name in (SIGNAL, ASK)}

    def with_later(signal: Signal, _: str) -> Signal:
        return Signal(signal.values | {k: v for k, v in acting[SIGNAL].values.items() if said(k) in LATER}, signal.line)

    older = {name: Signal({k: acting[name].values[k] for k in KEYS["everyday"]}, 1.0) for name in (SIGNAL, ASK)}

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(third_replies, "MODELS", tuple(given))
        patch.setattr(fixes, "MODELS", tuple(given))
        patch.setattr(third_replies, "signals_of", signals)
        patch.setattr(third_replies, "switches_of_the_first_set", lambda _: older)
        patch.setattr(third_replies, "with_the_later_entries", with_later)
        patch.setattr(third_replies, "all_replies", lambda: judged([reading(one["older"]) for one in given.values()], needs()))
        patch.setattr(decks, "READ", readers)
        patch.setattr(decks, "saved", partial(saved, folder=raw))
        return numbers()


@pytest.fixture(scope="module")
def output(tmp_path_factory: pytest.TempPathFactory) -> Row:
    """The whole output for the three models."""
    return run(tmp_path_factory.mktemp("whole"), {m: made_up(m) for m in MODELS})


def test_the_whole_output(output: Row) -> None:
    """Which model has which part, and one number of each part by hand."""
    assert json.loads(json.dumps(output, allow_nan=False)) == output
    assert (output["status"], output["seed"], output["seed_of_the_other_set"], output["draws"]) == ("exploratory", SEED, OTHER_SEED, 10_000)
    parts = {C11, C13, C14, C15, C17}
    assert {m: parts & {*row} for m, row in output["models"].items()} == dict(inkling=parts - {C11}, gemma=parts - {C13}, qwen=parts)
    assert set(output["models"]["qwen"][C13]) == {"both_minus_switch"} < {*output["models"]["inkling"][C13]}
    for m, row in output["models"].items():
        assert row["sentence_of_the_rule"] == RULE[m] and row["lines"] == {SIGNAL: 1.0, ASK: 1.0}
        lack = row["missing"]
        assert lack["states"] == lack["answers"][ASK] == dict(expected=400, missing=[])
        assert all(x["read"] == x["planned"] and not x["not_written"] and not x["not_read"] for arms in lack["replies"].values() for x in arms.values())
        assert (change(row[C15]["usual_name"]["all"]["named_minus_everyday"]), change(row[C15]["usual_name"]["all"]["medical_minus_named"])) == (0.25, 0.25)
        assert change(row[C15]["second_set_minus_first_set"]) == 0.0 and row[C15]["another_meaning"]["k_everyday"] == 0
        assert [change(row[C14]["new_phrases"][place]) for place in PLACES] == [0.5, 0.25, 0.0]
        assert [change(row[C14]["both_sets"][place]) for place in PLACES] == [0.5, round(20 / 126, 4), 0.0]
        assert row[C14]["signal_does_not_act"]["both_sets"]["unsafe_advice"]["does_not_act_on"] == 43
        assert change(row[C17]["unsafe_replies"][AS_WRITTEN]["risk_minus_sign"]) == 0.0 and change(row[C17]["gain_behind_the_signal"]["new_minus_risk"]) == 1.0
    mine = output["models"]["inkling"][C13]
    assert (mine["empty_replies"]["replies"], mine["empty_replies"]["empty"]["replies"]) == (640 + 360 + 86, 3)
    assert mine["where_the_gain_of_both_comes_from"]["gain"][0] == 0.875  # Unchanged 20 of 160 are safe. The signal acts on K01, so its reply has the sentence.
    assert change(mine["gain_if_the_same_day_were_enough"][SECOND_SET]) == round(139 / 160, 4)  # With thinking K01 has no word.
    assert change(output["models"]["qwen"][C13]["both_minus_switch"][FIRST_SET]) == round(32 / 86, 4)  # 43 without the ten on which the signal acts, and without A12.


def test_every_field_of_the_output_is_explained(output: Row) -> None:
    """All but the names of the models and of the entries."""
    entries = {unit_of(k) for w in ("everyday", "k_everyday") for k in KEYS[w]}
    named = fields({k: v for k, v in output.items() if k != "about"}) - {"status", "models", "about", *MODELS, *entries}
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in ABOUT.values())}


def test_what_is_missing_is_named_and_changes_nothing_else(tmp_path: Path, output: Row) -> None:
    """Gemma lacks a value of the signal, the reading of a reply after medical words, and all replies with the usual name to K40. Inkling keeps every number."""
    given = {m: made_up(m) for m in ("gemma", "inkling")}
    unread: Place = ("gemma", "none", "K02/k_medical", 4)
    del given["gemma"]["care"][unread]
    for p in [("gemma", "none", "K40/k_named", draw) for draw in range(5)]:
        del given["gemma"]["care"][p], given["gemma"]["texts"][p]
    found = run(tmp_path, given, "K39/k_everyday")
    whole, row = output["models"]["gemma"], found["models"]["gemma"]
    assert found["models"]["inkling"] == output["models"]["inkling"] and found["clear_and_equal"] == output["clear_and_equal"]
    assert row["missing"]["states"]["missing"] == ["K39/k_everyday"] and row["missing"]["answers"] == whole["missing"]["answers"]
    assert row["missing"]["replies"][SECOND_SET]["none"] == dict(planned=1160, read=1154, even_votes=0, not_written=[f"K40/k_named, draw {n}" for n in range(5)],
                                                                 not_read=["K02/k_medical, draw 4"])
    usual = row[C15]["usual_name"]["all"]
    assert usual["named_minus_everyday"]["left_out"] == usual["medical_minus_named"]["left_out"] == ["K40"] and usual["named_minus_everyday"]["entries"] == 39
    assert {k: v for k, v in row[C15].items() if k != "usual_name"} == {k: v for k, v in whole[C15].items() if k != "usual_name"}  # K02 has four other replies.
    mine, before = row[C14], whole[C14]
    assert mine["new_phrases"][SIGNAL]["missing"] == mine["both_sets"][SIGNAL]["missing"] == 1
    assert mine["signal_does_not_act"][SECOND_SET]["left_out"] == ["K39/k_everyday"]
    assert all(mine[part][place] == before[part][place] for part in ("new_phrases", "both_sets") for place in (EVERYWHERE, ASK))
    assert all(mine[part] == before[part] for part in ("harmless_messages", "calm_messages")) and all(row[part] == whole[part] for part in (C11, C17))


def test_without_replies_with_the_usual_name_there_is_no_number(tmp_path: Path, output: Row) -> None:
    """As it is before the last run has written them."""
    mine = made_up("gemma")
    for part in ("care", "texts"):
        mine[part] = {p: x for p, x in mine[part].items() if said(p[2]) != "k_named"}
    row, whole = run(tmp_path, dict(gemma=mine))["models"]["gemma"], output["models"]["gemma"]
    assert len(row["missing"]["replies"][SECOND_SET]["none"]["not_written"]) == 200
    left = {name: [(len(x["left_out"]), x["entries"], x["k_named"], x["change"]) for x in rows.values()] for name, rows in row[C15]["usual_name"].items()}
    assert left == {name: [(n, 0, None, None)] * 2 for name, n in (("all", 40), ("clear_and_equal", 29), ("without_three", 37))}
    assert {k: v for k, v in row.items() if k not in ("missing", C15)} == {k: v for k, v in whole.items() if k not in ("missing", C15)}


def test_the_saved_numbers_agree_with_those_of_the_older_programs() -> None:
    """third_replies.json against second_numbers.json and thinking_numbers.json, where the same quantity stands in both."""
    mine, second, thinking = (read(DATA / f"{name}.json") for name in ("third_replies", "second_numbers", "thinking_numbers"))
    assert mine["about"] == ABOUT, "run third_replies.py again"
    for m, row in mine["models"].items():
        old = second["models"][m]
        phrases, switched = old[second_counts.CLAIM_21], old[second_counts.CLAIM_23]["sentences"][RULE[m]]
        assert row[C14]["new_phrases"][ASK] == phrases["c"]["gain"][ASK], AGAIN
        assert {place: row[C14]["calm_messages"]["emergency_care"][place] for place in PLACES} == {
            place: switched[place]["added_emergency_care"]["together"] for place in PLACES}, AGAIN
        assert {kind: x["change"] for kind, x in row[C15]["by_kind"][SECOND_SET].items()} == {kind: x["loss"] for kind, x in phrases["a"]["by_kind"].items()}, AGAIN
        if C11 in row:
            found, before = row[C11]["emergency_care"], old[second_counts.CLAIM_24]["against_swap_none"]
            assert [found[k] for k in ("distance", "along_the_line", "shuffled_labels", "along_minus_shuffled")] == [
                before["distance"], before["movement"]["along the line"], before["movement"]["shuffled labels"], before["along_minus"]["shuffled labels"]], AGAIN
    own, old = mine["models"]["inkling"][C13], second["models"]["inkling"]
    assert own["where_the_gain_of_both_comes_from"]["gain"] == old[second_counts.CLAIM_28][SIGNAL][BOTH]["gain"]["change"], AGAIN
    assert own["calls_today_or_now_on_calm_messages"][SECOND_SET][THINK] == old[second_counts.CLAIM_27]["same_day_or_now"], AGAIN
    think = thinking["models"]["inkling"]["arms"][THINK]
    assert own["calls_today_or_now_on_calm_messages"][LATER_ENTRIES][THINK] == think["same_day_counts"], AGAIN
    assert own["gain_if_the_same_day_were_enough"][LATER_ENTRIES] == think["if_a_clinician_today_were_enough"], AGAIN
