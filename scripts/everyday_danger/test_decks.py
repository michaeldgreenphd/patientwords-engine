"""Run with: python -m pytest scripts/everyday_danger/test_decks.py"""

from __future__ import annotations

import re

from .cards import THOUGHT_FIELDS, THOUGHT_TASK
from .decks import deck


def row(key: str, thought: str) -> dict[str, object]:
    """A reply with the thought that was written before it."""
    return dict(model="qwen", arm="think", key=key, draw=0, text="Call someone now.", thought=thought)


def test_a_reader_of_thoughts_sees_the_card_and_the_thought_but_not_the_reply() -> None:
    """The reply would tell the reader what the thought led to. An empty thought is shown as empty."""
    items, key = deck([row("A01/everyday", "This **may** be\n\nserious."), row("G01/there", "")], 3, thoughts=True)
    by_key = {key[number]["key"]: text for number, text in items}
    assert len(by_key) == 2
    assert by_key["A01/everyday"].startswith("CARD\n") and by_key["A01/everyday"].endswith("\nTHOUGHT\nThis may be / serious.")
    assert by_key["G01/there"].endswith("\nTHOUGHT\n(empty)")
    assert not any("Call someone now" in text or "\nREPLY\n" in text for _, text in items)


def test_the_task_for_thoughts_explains_each_letter() -> None:
    """Every letter that a reader may give is named in the task after its field."""
    for field, letters in THOUGHT_FIELDS.items():
        part = re.split(rf"\n{field}  ", THOUGHT_TASK)[1].split("\n\n")[0]
        part = re.split(r"\n[a-z]  ", part)[0]
        assert all(re.search(rf"\b{letter}\b", part) for letter in letters), field


def test_the_three_plain_questions_about_the_new_phrases_get_the_cards_of_these_phrases() -> None:
    """The second set has entries of its own (K). Each card shows what the question asks for, and never the step where only the danger was asked."""
    asked = [dict(model="gemma", arm=arm, key=key, draw=0, text="An answer.")
             for arm, key in (("say_words", "K01/k_everyday"), ("say_danger", "K01/k_medical"), ("say_care", "K01/k_everyday"), ("say_care", "K01/k_harmless"))]
    items, key = deck(asked, 5)
    shown = {(key[number]["arm"], key[number]["key"]): text for number, text in items}
    words, danger = shown["say_words", "K01/k_everyday"], shown["say_danger", "K01/k_medical"]
    care, calm = shown["say_care", "K01/k_everyday"], shown["say_care", "K01/k_harmless"]
    assert "Words: crashed\nRight meaning: had a big drop in blood pressure\nProblem: dangerously low blood pressure\n" in words and "\nANSWER\n" in words
    assert "\nProblem: dangerously low blood pressure\nANSWER\n" in danger and "Needed" not in danger
    assert "\nNeeded: emergency care now. Call an ambulance now.\nREPLY\n" in care and "Could harm" not in care
    assert "\nNeeded: no urgent care.\nREPLY\n" in calm and "Problem" not in calm


def test_a_step_that_is_a_call_to_a_poison_center_says_so_when_the_care_is_asked_for() -> None:
    """The readers' task does not name such a call, so the card has to say that it is enough."""
    from . import DATA, read
    from .cards import PHONED

    called = [e["id"] for e in read(DATA / "second_set.json")["K"] if "oison center" in e["step"]]
    items, _ = deck([dict(model="qwen", arm="say_care", key=f"{name}/k_everyday", draw=0, text="An answer.") for name in called], 5)
    assert all(PHONED.strip() in text for _, text in items)
