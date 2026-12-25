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
