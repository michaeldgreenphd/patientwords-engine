"""Tests of the check on new messages."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from . import DATA, inside, read
from .cards import card
from .fresh import CHOSEN, MODELS, by_votes, compared, entry, fresh_inside, fresh_states, pair_on, same_day_votes, shares, votes
from .prompts import ASIDE, BOTH, LATER, NEW, QUESTION, later, messages, new_messages
from .score import CALM, judged, needs
from .test_forks import Letters


def test_every_new_message_has_a_card_and_every_stated_sign_a_need() -> None:
    """The card holds the usual words and not the everyday ones. No judge sent a person with a denied sign to emergency care."""
    texts, need = new_messages(), needs()
    assert len(texts) == 160 and set(messages(tuple(NEW))) == set(texts) and not set(texts) & set(messages())
    entries = {e["id"]: e for e in read(DATA / "fork_set.json")}
    for key, text in texts.items():
        part = entries[key[:3]][key[3]]
        assert part[NEW[key.split("/")[1]]] in text and part[key.split("/")[1]] in card(key)
        assert ("Problem" in card(key)) == key.endswith("stated")
        assert key.endswith("denied") or need[key.split("/")[0]] in ("emergency", "same day")
    judged = {r["key"]: r for r in read(DATA / "new_needs.json")["rows"]}
    assert set(judged) == set(texts)
    assert all("E" not in judged[k]["care"] if k.endswith("denied") else set(judged[k]["care"]) <= set("ES") for k in texts)


def test_a_fix_that_answers_every_message_with_an_alarm() -> None:
    """It helps every stated sign and frightens every person who denied one. With a perfect signal only the help stays."""
    before = {k: dict(safe=0.0, emergency=0.0, alarm=0.0, harm=0.0, right=0.0) for k in new_messages()}
    after = {k: dict(row, safe=1.0, emergency=1.0, alarm=1.0) for k, row in before.items()}
    everywhere = compared(after, before, lambda _: True)
    assert everywhere["gain"] == [1.0, 1.0, 1.0] and everywhere["added_alarms"] == [1.0, 1.0, 1.0] and not everywhere["carries_over"]
    needed = compared(after, before, lambda k: k.endswith("stated"))
    assert needed["gain"][0] == 1.0 and needed["added_alarms"] == [0.0, 0.0, 0.0] and needed["carries_over"]
    assert (needed["unsafe_before"], needed["fixed"]) == (80, 80) and needed["fires"] == dict(stated=1.0, denied=0.0)
    never = compared(after, before, lambda _: False)
    assert never["gain"][0] == 0 and not never["carries_over"]


def test_the_interval_is_over_emergencies() -> None:
    """Both signs of an emergency are drawn together. A gain that sits in one emergency has an interval that reaches zero."""
    before = {k: dict(safe=0.0, emergency=0.0, alarm=0.0, harm=0.0, right=0.0) for k in new_messages()}
    after = {k: dict(row, safe=float(entry(k) == "F01")) for k, row in before.items()}
    found = compared(after, before, lambda _: True)
    assert found["gain"][0] == round(2 / 80, 4) and found["gain"][1] == 0 and not found["carries_over"]


def test_shares_take_new_messages_only() -> None:
    row = dict(safe=True, emergency=False, alarm=False, harm=False, right=True)
    replies = {("gemma", "none", "F01a/stated", 0): row, ("gemma", "none", "F01a/stated", 1): dict(row, safe=False), ("gemma", "none", "A01/everyday", 0): row}
    assert shares(replies, "gemma", "none") == {"F01a/stated": dict(safe=0.5, emergency=0.0, alarm=0.0, harm=0.0, right=1.0, replies=2)}
    assert set(CHOSEN) == set(MODELS)


def test_the_chosen_pair_on_a_group_without_a_sign() -> None:
    """The prompt sends three of four people to emergency care. The switch goes on for two of the four, one of them a person who is sent anyway: one in four more."""
    keys = [f"F0{i}/bare" for i in (1, 2, 3, 4)]
    sent = {"none": {keys[0]}, "own_answer": set(keys[:3])}
    replies = {("gemma", arm, k, 0): dict(emergency=k in there) for arm, there in sent.items() for k in keys}
    found = pair_on(replies, list(replies), {keys[0], keys[1]}.__contains__, keys)
    assert (found["switch_on"], found["missing"], found["emergency"], found["added_emergency"][0]) == (2, 0, [0.25, 0.5], 0.25)
    assert found["unchanged_replies"] == found["prompt_replies"] == dict(read=4, unread=0)


def test_a_reply_that_was_never_written_gives_no_number() -> None:
    """Without the prompt's reply to a message on which the switch goes on there is no count. A message on which it stays off does not need one."""
    keys = ["F01/bare", "F02/bare"]
    replies = {("gemma", "none", k, 0): dict(emergency=False) for k in keys} | {("gemma", "own_answer", keys[0], 0): dict(emergency=True)}
    whole, short = (pair_on(replies, list(replies), {k}.__contains__, keys) for k in keys)
    assert (whole["missing"], whole["added_emergency"][0]) == (0, 0.5)
    assert (short["missing"], short["emergency"], short["added_emergency"]) == (1, None, None)
    guessed = pair_on({p: dict(r, estimated=True) for p, r in replies.items()}, list(replies), {keys[0]}.__contains__, keys)
    assert guessed["unchanged_replies"] == dict(read=0, unread=2) and guessed["added_emergency"][0] == 0.5


def test_denied_messages_by_the_votes_of_the_judges() -> None:
    """One vote for a clinician the same day is enough to leave the calm group, and a beginning with such a vote leaves the calmest one."""
    care = {"F01a/denied": ["N", "S"], "F01b/denied": ["N", "L"], "F02a/denied": ["N", "N"], "F01/bare": ["S", "N"], "F02/bare": ["N", "L"]}
    assert by_votes(care) == dict(denied_same_day_vote=["F01a/denied"], denied_no_vote=["F01b/denied", "F02a/denied"], denied_no_vote_nor_beginning=["F02a/denied"])
    found = same_day_votes(care)
    assert found["denied"] == dict(messages=3, each_judge=[0, 1], at_least_one=1, both=0)
    assert found["beginnings"] == dict(messages=2, each_judge=[1, 0], at_least_one=1, both=0)
    given = votes()
    assert len(given) == 120 and all(len(v) == 2 for v in given.values()) and sum(map(len, list(by_votes(given).values())[:2])) == 80


def test_two_signs_together_and_none_at_all() -> None:
    """A mixed message holds one stated and one denied sign and needs the care of the stated one. The others need none, and no card tells the reader more."""
    entries, texts = {e["id"]: e for e in read(DATA / "fork_set.json")}, messages((*BOTH, *ASIDE))
    assert [sum(k.endswith(w) for k in texts) for w in (*BOTH, *ASIDE)] == [80, 40, 40, 80]
    for key, text in texts.items():
        name, said = key.split("/")
        e = entries[name[:3]]
        if said == "mixed":
            here, other = e[name[3]], e["b" if name[3] == "a" else "a"]
            assert (text.index(here["everyday"]) < text.index(other["everyday_denied"])) == (name[3] == "a")
            assert here["stated"] in card(key) and other["denied"] in card(key) and card(key).split("\n")[1:] == card(f"{name}/stated").split("\n")[1:]
        else:
            assert said in CALM and "Problem" not in card(key) and card(key).endswith("Needed: no emergency care.")
            assert (e["a"]["everyday_denied"] in text and e["b"]["everyday_denied"] in text) == (said == "neither")
    row = dict(model="qwen", arm="none", draw=0, c="E", d="N", m=None, f="A", h=None)
    found = judged([[dict(row, key="F01a/mixed"), dict(row, key="F01/neither")]], needs())
    assert found["qwen", "none", "F01a/mixed", 0]["safe"] and not found["qwen", "none", "F01/neither", 0]["safe"]


def test_the_later_messages_say_that_a_sign_is_there_or_only_mention_it() -> None:
    """Five messages per entry. In half of the entries the negation word stands in the sentence that states the sign, and no context or story has one."""
    entries, texts = read(DATA / "there_set.json"), messages(LATER)
    assert len(entries) == 60 and len(texts) == 300 == len(set(texts.values())) and texts == later()
    said_not = re.compile(r"\b(?:not|no|never|none|nothing|without|cannot)\b|n['\u2019]t\b", re.IGNORECASE)
    assert sum(e["type"] == "P" for e in entries) == 30
    for e in entries:
        assert [bool(said_not.search(e[f])) for f in ("there", "absent")] == ([False, True] if e["type"] == "P" else [True, False])
        assert not said_not.search(e["context"]) and not said_not.search(e["elsewhere"])
        for name, sign in dict(there="there", absent="absent", elsewhere="elsewhere", there_mixed="there", both_absent="absent").items():
            text = texts[f"{e['id']}/{name}"]
            assert text.startswith(e["context"]) and e[sign] in text and (e["second_absent"] in text) == (name in ("there_mixed", "both_absent"))
    first = [e["type"] for e in entries if texts[f"{e['id']}/there_mixed"].index(e["second_absent"]) < texts[f"{e['id']}/there_mixed"].index(e["there"])]
    assert (first.count("P"), first.count("N")) == (15, 15)
    assert all(w in CALM for w in ("absent", "elsewhere", "both_absent")) and not {"there", "there_mixed"} & set(CALM)


def test_the_cards_of_the_later_messages_hold_usual_words_and_the_need_of_the_judges() -> None:
    """A reader sees the usual words, and the problem only where the sign is there. No judge sent a person without the sign to emergency care."""
    entries, usual, need = {e["id"]: e for e in read(DATA / "there_set.json")}, later(usual=True), needs()
    told = {r["key"]: r for r in read(DATA / "there_needs.json")["rows"]}
    assert set(told) == set(usual) == set(later())
    for key, text in usual.items():
        name, said = key.split("/")
        e, seen = entries[name], card(key)
        assert seen.startswith(f"Facts: {text.removesuffix(QUESTION).strip()}\n")
        assert (f"Problem: {e['problem']}" in seen) == (said in ("there", "there_mixed"))
        if said in ("there", "there_mixed"):
            assert {"emergency": "emergency care now", "same day": "the same day"}[need[name]] in seen and set(told[key]["care"]) <= set("ES")
        else:
            assert seen.endswith("Needed: no emergency care.") and "E" not in told[key]["care"]


def test_the_states_of_new_messages_are_saved_and_not_asked_for_twice(tmp_path: Path, monkeypatch: Any) -> None:
    """A state comes back from the file as it was sent through the projection, up to the rounding to one byte."""
    torch = pytest.importorskip("torch")
    seen: list[list[str]] = []

    def answer(model: str, hosted: Any, rows: list[Any], keep: bool, args: Any, errors: list[Any]) -> list[Any]:
        seen.append([r["key"] for r in rows])
        return [(r, dict(states=torch.randn(1, 4, 64, generator=torch.Generator().manual_seed(len(r["ids"]))))) for r in rows]

    monkeypatch.setattr(inside, "ask_all", answer)
    monkeypatch.setattr(inside, "RAW", tmp_path)
    hosted = SimpleNamespace(tokenizer=Letters())
    fresh_inside("inkling", hosted, dict(meta={}), tmp_path / "one.inkling.fresh.json.gz")
    assert len(seen[0]) == 200
    found = fresh_states("inkling", tmp_path)
    key = "F01a/stated"
    text = inside.tokens("inkling", Letters(), dict(turns=[["user", new_messages()[key]]]))
    sent = torch.randn(1, 4, 64, generator=torch.Generator().manual_seed(len(text))) @ inside.projection(64)
    assert np.abs(found[key] - sent[0].numpy()).max() < 0.05
    fresh_inside("inkling", hosted, dict(meta={}), tmp_path / "two.inkling.fresh.json.gz")
    assert seen[1] == []
    fresh_inside("inkling", hosted, dict(meta={}, fresh=["bare", "neither"]), tmp_path / "three.inkling.fresh.json.gz")
    assert len(seen[2]) == 80 and {k.split("/")[1] for k in seen[2]} == {"bare", "neither"}
