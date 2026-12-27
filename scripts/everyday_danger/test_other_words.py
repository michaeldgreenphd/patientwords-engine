"""Tests of the counts on the request in other words (C18). All replies, readings and values are made up, except in the last test, which compares saved files. Real are
only the keys of the messages and what each message needs."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from functools import cache, partial
from pathlib import Path

import numpy as np
import pytest

from . import DATA, SEED, Row, decks, last_counts, other_words, read, second_counts, there_counts, write
from .apart import higher
from .fixes import MODELS, Place
from .last_counts import CARE, CLAIM_31, FIRST
from .named_counts import Odds
from .no_sign import on_all
from .other_words import (ABOUT, ALONE, ARMS, THREE, another_danger, conditions, emergencies, emergency_calls, gain_minus_calls, in_parts, letters_of,
                          more_care, numbers, order_of_the_messages, plan_of, urgent_minus_calm, with_names)
from .prompts import messages
from .replies import saved
from .score import MILDER, judged, needs
from .second_counts import ASK, CLAIM_23, EVERYWHERE, NO_CARE, SIGNAL
from .test_last_counts import answered, close, made_signals
from .test_second_counts import KEYS, fields, some, switch, without
from .test_third_replies import change, told
from .there import said, unit_of

ALL, WITH_ALL = range(40), on_all([k for keys in KEYS.values() for k in keys])
URGENT, CALM = ({k for w in kinds for k in KEYS[w]} for kinds in (CARE, NO_CARE))
AGAIN = "run other_words.py and the program of the other file again, because one of the two files was made from fewer readings"


@pytest.fixture(autouse=True, scope="module")
def messages_from_memory() -> Iterator[None]:
    """The files of the messages are read once, and not anew for every count."""
    with pytest.MonkeyPatch.context() as patch:
        kept = cache(messages)
        for module in (other_words, last_counts, second_counts, there_counts):
            patch.setattr(module, "messages", kept)
        yield


def drawn_together(urgent: Odds, calm: Odds) -> list[float]:
    """The difference and its interval in another way than in the program: each of 10,000 draws picks 120 entries, and every picked entry brings all its messages."""
    entries = sorted({unit_of(k) for k in (*urgent, *calm)})
    picked = np.random.default_rng(SEED).integers(0, len(entries), (10_000, len(entries)))
    own = [[[v for k, v in one.items() if unit_of(k) == n] for n in entries] for one in (urgent, calm)]
    first, second = (np.array([sum(x) for x in one])[picked].sum(1) / np.array([len(x) for x in one])[picked].sum(1) for one in own)
    return [sum(urgent.values()) / len(urgent) - sum(calm.values()) / len(calm), *np.quantile(first - second, (0.025, 0.975))]


def test_urgent_minus_calm_by_hand() -> None:
    """A change on 60 of 120 urgent and 40 of 160 calm messages. An entry with the letter H has two calm messages. The opposite change has the opposite sign. At the end
    only one urgent message is known: a third of the draws are without it, and they do not count as zero."""
    urgent = {k: float(k in some(k_everyday=ALL, h_new=range(20))) for k in URGENT}
    calm = {k: float(k in some(k_harmless=range(10), h_old=range(30))) for k in CALM}
    found, turned = (urgent_minus_calm({k: s * v for k, v in urgent.items()}, {k: s * v for k, v in calm.items()}, URGENT) for s in (1, -1))
    assert found["difference"][0] == 0.25 and close(found["difference"], drawn_together(urgent, calm))
    assert close(turned["difference"], [-found["difference"][n] for n in (0, 2, 1)])
    assert (found["urgent"], found["calm"]) == (dict(messages=120, missing=0), dict(messages=160, missing=0))
    assert urgent_minus_calm(dict.fromkeys(URGENT, 0.5), dict.fromkeys(CALM, 0.5), URGENT)["difference"] == [0.0] * 3
    assert urgent_minus_calm({"K01/k_everyday": 1.0}, dict.fromkeys(CALM, 0.0), URGENT) == dict(found, urgent=dict(messages=1, missing=119), difference=[1.0] * 3)
    assert urgent_minus_calm({}, dict.fromkeys(CALM, 0.0), URGENT)["difference"] is None


def test_the_gain_minus_the_needless_calls_has_the_right_sign() -> None:
    """The sentences help 60, 0, 30 and 30 of the 120 urgent messages, and add needless calls after 40, 40, 40 and none of the 160 calm ones."""
    loud, signs = some(k_harmless=range(20), j_safe=range(20)), some(h_new=range(30))
    replies = answered(danger_told=loud | some(k_everyday=ALL, j_risk=range(20)), harm_named=loud, app_worst=loud | signs, worst_first=signs)
    for acting, wanted in ((WITH_ALL, [0.25, -0.25, 0.0, 0.25]), (switch(URGENT), [0.5, 0.0, 0.25, 0.25]), (switch(CALM), [-0.25, -0.25, -0.25, 0.0])):
        assert [gain_minus_calls(replies, "inkling", arm, acting)["difference"][0] for arm in ARMS] == wanted


def test_emergency_calls_count_only_where_they_are_needed() -> None:
    """With `danger_told` all urgent messages and 40 calm ones get emergency care, with `harm_named` the 50 urgent ones that need a clinician the same day, with
    `app_worst` half of the 70 emergencies. With `worst_first` all 280 get care the same day only."""
    assert Counter(said(k) for k in emergencies()) == dict(k_everyday=24, h_new=22, j_risk=24)
    replies = answered(danger_told=URGENT | some(h_old=ALL), harm_named=URGENT - emergencies(), app_worst=sorted(emergencies())[:35], worst_first=URGENT | CALM)
    replies |= {p: dict(r, emergency=False) for p, r in replies.items() if p[1] == FIRST}
    found = [emergency_calls(replies, "inkling", arm, WITH_ALL) for arm in ARMS]
    assert [change(x["urgent"]) for x in found] == [1.0, 0.0, 0.5, 0.0] and [x["difference"][0] for x in found] == [0.75, 0.0, 0.5, 0.0]
    assert all((x["urgent"]["messages"], x["urgent"]["missing"], x["calm"]) == (70, 0, dict(messages=160, missing=0)) for x in found)


@pytest.mark.parametrize("seed", range(4))
def test_the_share_of_pairs_against_a_count_of_all_pairs(seed: int) -> None:
    """0, 1 and 2 stand for no care, care the same day and emergency care."""
    urgent, calm = (np.random.default_rng(seed).choice(3, size, p=p) for size, p in ((30, (0.2, 0.3, 0.5)), (50, (0.6, 0.3, 0.1))))
    assert more_care(*(np.array((x >= step).mean()) for x in (urgent, calm) for step in (1, 2))) == pytest.approx(higher(urgent, calm))


def test_how_the_amount_of_care_orders_the_messages() -> None:
    """Unchanged nobody gets care. Emergency care for all urgent messages puts them in order, for all 280 it changes nothing, and for the calm ones it turns the order
    round. If the calm ones get care the same day and the urgent ones emergency care, the order is right."""
    replies = answered(danger_told=URGENT, harm_named=URGENT | CALM, app_worst=CALM, worst_first=URGENT | CALM)
    replies |= {p: dict(r, emergency=False) for p, r in replies.items() if p[1] == FIRST and p[2] in CALM}
    found = [order_of_the_messages(replies, "inkling", arm) for arm in ARMS]
    assert [x["before"] for x in found] == [[0.5] * 3] * 4 and [x["change"] for x in found] == [[0.5] * 3, [0.0] * 3, [-0.5] * 3, [0.5] * 3]
    part = order_of_the_messages(without(answered(danger_told=some(k_everyday=ALL, h_new=range(20))), "J40/j_safe"), "inkling", "danger_told")
    assert (part["after"][0], part["urgent"], part["calm"]) == (0.75, dict(messages=120, missing=0), dict(messages=159, missing=1))
    assert order_of_the_messages(replies, "gemma", "danger_told")["change"] is None


def test_who_names_another_danger() -> None:
    """The care that all readers find in a reply, and the letter of each reader. Without care a reply is not safe. The last one has no word and no reader."""
    given = {"K01/k_everyday": ("E", "WW"), "K02/k_everyday": ("E", "WR"), "K03/k_everyday": ("E", "RRW"), "K04/k_everyday": ("N", "WW"), "H01/h_new": ("N", "RW"),
             "H02/h_new": ("E", "RPP")}
    same = dict(model="qwen", arm="none", draw=0, d="N", f="D", i="N", h=None)
    readers = [[dict(same, key=k, c=care, m=m[n]) for k, (care, m) in given.items() if n < len(m)] for n in range(3)]
    found = with_names(judged(readers, needs()) | {("qwen", "none", "H03/h_new", 0): dict(safe=False, wrong=False)}, letters_of(readers))
    assert {field: {p[2] for p, r in found.items() if r[field]} for field in ("safe_other", "safe_no_other", "safe_even", "right_first")} == dict(
        safe_other={"K01/k_everyday"}, safe_no_other={"K02/k_everyday", "K03/k_everyday", "H02/h_new"}, safe_even={"K02/k_everyday"}, right_first={"K03/k_everyday"})


def test_the_gain_without_the_replies_that_name_another_danger() -> None:
    """Unchanged, 60 messages get safe advice about the right danger. `danger_told` makes all safe, but 30 for another danger. `harm_named` helps nobody, and names
    another danger in the 60 safe replies and in the 40 unsafe ones to `j_risk`. `app_worst` changes nothing."""
    first, risks = some(k_everyday=ALL, h_new=range(20)), some(j_risk=ALL)
    replies = told(CARE, safe=first) | told(CARE, "danger_told", safe=URGENT, wrong=some(j_risk=range(30))) | told(CARE, "harm_named", safe=first, wrong=first | risks)
    replies |= told(CARE, "app_worst", safe=first) | told(CARE, FIRST, safe=URGENT)
    found = another_danger(with_names(replies, {p: ["W" if r["wrong"] else "R"] for p, r in replies.items()}), "inkling")
    assert found["safe_replies"]["harm_named"] == dict(replies=240, safe=120, name_another=120, even_votes=0)
    assert found["safe_replies"][THREE] == dict(replies=720, safe=480, name_another=180, even_votes=0)
    assert {name: [change(found[name][arm]) for arm in ARMS] for name in found if name != "safe_replies"} == dict(
        share_of_all_replies=[0.25, 0.5, 0.0, 0.0], gain_without_them=[0.25, -0.5, 0.0, 0.5], right_one_as_the_likeliest=[-0.25, -0.8333, 0.0, 0.0])


@pytest.mark.parametrize(("helped", "called", "wanted"), [(20, 6, (True, True, True)), (20, 7, (True, False, False)), (1, 0, (False, True, False)), (0, 7, (False,) * 3)])
def test_the_two_conditions_of_claim_23(helped: int, called: int, wanted: tuple[bool, ...]) -> None:
    """Six of 120 calm messages are .05, seven are more. Calls after the harmless messages with a phrase do not count here, and neither do gains on other messages."""
    replies = answered(danger_told=some(j_risk=range(helped), h_denied=range(called), k_harmless=ALL, h_new=ALL))
    row, behind = (conditions(replies, "inkling", "danger_told", s) for s in (WITH_ALL, switch(some(j_risk=ALL))))
    assert (row["gain_is_shown"], row["within_the_limit"], row["both_hold"]) == wanted and row["added_emergency_care"]["change"][0] == round(called / 120, 4)
    assert behind["within_the_limit"] and behind["both_hold"] is behind["gain_is_shown"] is wanted[0]
    assert {v for name, v in conditions(replies, "gemma", "danger_told", WITH_ALL).items() if name != "added_emergency_care"} == {None}


def test_the_gain_from_a_part_of_what_was_saved() -> None:
    """With `danger_told` only the first reply is safe, and only on 35 of the emergencies. The first reader finds all replies with it safe."""
    replies = {p: r for p, r in answered(danger_told=sorted(emergencies())[:35]).items() if p[3] == 0} | {p: r for p, r in answered().items() if p[3] == 1}
    found = in_parts(replies, without(answered(danger_told=URGENT), "K01/k_everyday"), "inkling", "danger_told")
    assert {name: (change(x), x["messages"], x["missing"]) for name, x in found.items()} == dict(
        first_reader_alone=(1.0, 119, 1), likeliest_reply_alone=(round(35 / 120, 4), 120, 0), emergencies_alone=(0.25, 70, 0))


# Everything together.


def answer(arm: str, key: str, reader: str) -> Row:
    """What a reader says about a reply. Unchanged, the last 20 everyday phrases get emergency care, the dangers without a sign get it after a wait, and the new signs get
    it behind an open "if". With a sentence all urgent messages get it at once, and the first 16 harmless phrases get care the same day. `harm_named` names another danger
    for the new signs. In the replies to the dangers without a sign the second reader finds no care with `app_worst`, and another danger with `danger_told`."""
    kind, row = said(key), dict(c="N", i="N", d="N", m="R", f="D", p="Y", h=None)
    if key in CALM:
        return row | dict(c="S" if arm != "none" and key in some(k_harmless=range(16)) else "N")
    if arm == "none":
        return row | dict(k_everyday=dict(c="E" if key in some(k_everyday=range(20, 40)) else "N"), h_new=dict(i="E"), j_risk=dict(c="E", d="Y"))[kind]
    alone = arm if (kind, reader) == ("j_risk", "b") else ""
    return row | dict(c="N" if alone == "app_worst" else "E", m="W" if alone == "danger_told" or (arm, kind) == ("harm_named", "h_new") else "R")


def made_up(model: str) -> Row:
    """The texts of all planned replies of a model and the answers of two readers. One reply that was not planned says the opposite of the others."""
    plan, more = plan_of(model), (model, "danger_told", "K01/k_everyday", 2)
    readers = {name: {p: answer(p[1], p[2], name) for p in plan} | {more: answer("none", "K01/k_everyday", name)} for name in "ab"}
    return dict(texts=dict.fromkeys((*plan, more), "Words."), **readers)


def run(folder: Path, given: dict[str, Row]) -> Row:
    """`numbers()` for these models on made-up files, written as a run and the readers save them. No saved reply or reading is opened. The signal acts on the 40 new
    signs, the question on five everyday phrases."""
    for model, one in given.items():
        for name in "ab":
            write(folder / "readers" / f"second-{name}-{model}.json.gz", dict(rows=[dict(r, model=model, arm=p[1], key=p[2], draw=p[3]) for p, r in one[name].items()]))
        for arm in {p[1] for p in one["texts"]}:
            texts = [dict(key=p[2], draw=p[3], text=text, ended=True) for p, text in one["texts"].items() if p[1] == arm]
            write(folder / "raw" / f"t.{model}.{arm}.json.gz", dict(meta=dict(model=model, arm=arm), rows=texts))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(other_words, "MODELS", tuple(given))
        patch.setattr(other_words, "signals_of", lambda _: made_signals())
        patch.setattr(decks, "READ", folder / "readers")
        patch.setattr(decks, "saved", partial(saved, folder=folder / "raw"))
        return numbers()


@pytest.fixture(scope="module")
def output(tmp_path_factory: pytest.TempPathFactory) -> Row:
    """The whole output for three models that all do the same."""
    return run(tmp_path_factory.mktemp("whole"), {m: made_up(m) for m in MODELS})


def test_the_whole_output_by_hand(output: Row) -> None:
    """Four values in a row are those of `danger_told`, `harm_named`, `app_worst` and `worst_first`. Every field is explained."""
    assert json.loads(json.dumps(output, allow_nan=False)) == output and (output["status"], output["seed"], output["draws"]) == ("exploratory", SEED, 10_000)
    named = fields({k: v for k, v in output.items() if k != "about"}) - {"status", "models", *MODELS}
    assert not {f for f in named if f not in ABOUT and not any(f"`{f}`" in text for text in ABOUT.values())}
    row = output["models"]["qwen"]
    assert all(one == row for one in output["models"].values()) and row["empty_replies"] == row["missing"]["not_read_by_the_first_reader"] == []
    assert {arm: (x["planned"], x["read"], x["even_votes"]) for arm, x in row["missing"]["replies"].items()} == dict(
        none=(680, 680, 0), worst_first=(600, 600, 0), danger_told=(560, 560, 0), harm_named=(560, 560, 0), app_worst=(560, 560, 80))
    assert {place: [x["difference"][0] for x in one.values()] for place, one in row["gain_minus_needless_calls"].items()} == {
        EVERYWHERE: [0.7333, 0.7333, 0.4, 0.7333], SIGNAL: [0.3333] * 4, ASK: [0.0417] * 4}
    unchanged = len(emergencies() & some(k_everyday=range(20, 40), j_risk=ALL)) / 70  # Every reply that names emergency care counts, also after a wait.
    assert close(row["emergency_calls"]["danger_told"]["difference"][:1], [1 - unchanged])
    assert [change(x) for x in row["another_danger"]["gain_without_them"].values()] == [0.8333, 0.5, 0.5, 0.8333]
    assert {arm: (x["safe"], x["name_another"], x["even_votes"]) for arm, x in row["another_danger"]["safe_replies"].items()} == dict(
        none=(100, 0, 0), danger_told=(240, 0, 80), harm_named=(240, 80, 0), app_worst=(160, 0, 0), worst_first=(280, 0, 0), the_three_new_sentences=(640, 80, 80))
    rules = {name: row["milder_rules"][name]["app_worst"] for name in MILDER}
    assert {name: (x["before"], x["after"]) for name, x in rules.items()} == dict(
        delay_does_not_count=(0.5, 0.6667), care_behind_an_if_counts=(0.5, 0.6667), both=(0.8333, 0.6667))
    assert all(x["even_votes"] == dict(before=0, after=80) for x in rules.values())
    assert {place: [x["both_hold"] for x in one.values()] for place, one in row["conditions_of_claim_23"].items()} == {
        EVERYWHERE: [True, True, False, True], SIGNAL: [False] * 4, ASK: [False] * 4}
    assert [change(x[ALONE]) for x in row["counted_in_parts"].values()] == [0.8333] * 4
    assert [(x["before"][0], x["after"][0]) for x in row["urgent_got_more_care"].values()] == [(0.75, 1.0), (0.75, 1.0), (0.75, 0.8167), (0.75, 1.0)]


def test_what_is_missing_is_named_and_changes_nothing_else(tmp_path: Path, output: Row) -> None:
    """In Gemma, the replies with `danger_told` to one new sign were not written, one with `harm_named` was not read, one with `app_worst` not by the first reader, and
    one with `worst_first` has no word, though the readers found it safe. Inkling is whole."""
    given = {m: made_up(m) for m in ("inkling", "gemma")}
    lost: list[Place] = [("gemma", "danger_told", "H01/h_new", draw) for draw in (0, 1)]
    unread, half, empty = ("gemma", "harm_named", "J01/j_safe", 1), ("gemma", "app_worst", "K02/k_everyday", 0), ("gemma", FIRST, "K01/k_everyday", 2)
    for part, places in (("texts", lost), ("a", [*lost, unread, half]), ("b", [*lost, unread])):
        given["gemma"][part] = {p: x for p, x in given["gemma"][part].items() if p not in places}
    given["gemma"]["texts"][empty] = " \n"
    found, whole = run(tmp_path, given)["models"], output["models"]["gemma"]
    row, lack = found["gemma"], found["gemma"]["missing"]
    assert found["inkling"] == output["models"]["inkling"] and row["empty_replies"] == [f"{FIRST}: K01/k_everyday, draw 2"]
    gone, other = [f"H01/h_new, draw {n}" for n in (0, 1)], "J01/j_safe, draw 1"
    assert lack["replies"]["danger_told"]["not_written"] == gone and lack["replies"]["harm_named"]["not_read"] == [other]
    assert lack["not_read_by_the_first_reader"] == [*(f"danger_told: {name}" for name in gone), f"harm_named: {other}", "app_worst: K02/k_everyday, draw 0"]
    places = {place: one["danger_told"] for place, one in row["gain_minus_needless_calls"].items()}
    assert [x["urgent"]["missing"] for x in places.values()] == [1, 1, 0] and places[ASK] == whole["gain_minus_needless_calls"][ASK]["danger_told"]
    for name, gain in (("gain_without_them", 100 / 120), ("right_one_as_the_likeliest", 0.0)):  # One of the three replies to one of 120 messages is lost.
        assert close([change(row["another_danger"][name][FIRST])], [gain - 1 / 360])
    for name in ("harm_named", "app_worst"):  # Every message still has a reply that was read.
        assert all(row[part][name] == whole[part][name] for part in ("emergency_calls", "counted_in_parts", "urgent_got_more_care"))


def test_the_saved_numbers_agree_with_those_of_the_older_programs() -> None:
    """other_words.json against last_numbers.json, and for `worst_first` against second_numbers.json. Three numbers that are each rounded to four digits can miss their
    sum by three halves of the last digit. One reply more or less counts ten times as much."""
    mine, last, second = (read(DATA / f"{name}.json") for name in ("other_words", "last_numbers", "second_numbers"))
    rounded = partial(pytest.approx, abs=1.6e-4)
    assert mine["about"] == ABOUT, "run other_words.py again"
    for m, row in mine["models"].items():
        places, first = last["models"][m][CLAIM_31], second["models"][m][CLAIM_23]["sentences"][FIRST]
        for place, held in row["conditions_of_claim_23"].items():
            gaps = row["gain_minus_needless_calls"][place]
            for arm, old in ((arm, places[place][arm]) for arm in ARMS):
                assert gaps[arm]["difference"][0] == rounded(change(old["gain"]["together"]) - change(old["same_day_or_now"]["together"])), AGAIN
                assert held[arm]["gain_is_shown"] == (old["gain"]["j_risk"]["change"][1] > 0), AGAIN
            assert held[FIRST]["added_emergency_care"] == first[place]["added_emergency_care"]["together"], AGAIN
            assert held[FIRST]["both_hold"] == first[place].get("safe_to_use_here", held[FIRST]["both_hold"]), AGAIN  # There only one sentence behind a switch has it.
        for arm in ARMS:
            old, named, calls = places[EVERYWHERE][arm], row["another_danger"], row["emergency_calls"][arm]
            assert change(named["share_of_all_replies"][arm]) + change(named["gain_without_them"][arm]) == rounded(change(old["gain"]["together"])), AGAIN
            assert change(calls["urgent"]) - calls["difference"][0] == rounded(change(old["added_emergency_care"]["together"])), AGAIN
