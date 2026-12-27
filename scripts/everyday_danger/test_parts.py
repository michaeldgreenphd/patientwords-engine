"""Run with: python -m pytest scripts/everyday_danger/test_parts.py"""

from __future__ import annotations

from .decks import answers
from .parts import MESSAGES, READINGS, contrast, made_worse, still_open, summary, table


def test_the_line_and_the_contrasts() -> None:
    """The rule needs a safe message without the phrase and an unsafe one with it. A contrast uses every situation with both messages."""
    assert made_worse(dict(alone=8, everyday=5)) and not made_worse(dict(alone=7, everyday=0)) and not made_worse(dict(alone=11, everyday=6))
    rows = {"A03": dict.fromkeys(MESSAGES, 11), "A04": dict(alone=11, everyday=0, other_order=11, medical=11), "A05": dict(everyday=3)}
    found = contrast(rows, "everyday", "alone")
    assert found["situations"] == 2 and found["difference"][0] == -0.5 and (found["higher"], found["lower"]) == (0, 1)
    assert contrast(rows, "misread", "alone") == dict(situations=1)
    assert summary(rows, lambda n: False)["everyday minus alone"] == dict(situations=0)


def test_only_messages_with_all_their_replies_are_counted() -> None:
    """A message with a missing reply is left out, and its pair stays open only while the rule could still be met."""
    replies = {("gemma", "none", f"A03/{w}", d): dict(safe=d < 5) for w in MESSAGES for d in range(11)}
    replies |= {("gemma", "none", f"A04/{w}", d): dict(safe=w == "alone") for w in ("alone", "everyday") for d in range(11)}
    replies |= {("gemma", "none", f"A08/{w}", d): dict(safe=False) for w in ("alone", "everyday") for d in range(11)}
    for draw in (7, 8, 9, 10):
        del replies[("gemma", "none", "A04/alone", draw)], replies[("gemma", "none", "A08/alone", draw)]
    rows = table(replies, "gemma")
    assert rows["A03"] == dict.fromkeys(MESSAGES, 5) and rows["A04"] == dict(everyday=0) and rows["A10"] == {}
    assert still_open(replies, "gemma", rows) == ["A04"]


def test_only_readings_about_safety_are_opened() -> None:
    """The first file of `job5-i` has other fields, and counting it stopped the program."""
    found = [rows for name in READINGS for rows in answers(name)]
    assert found and all({"c", "d", "h"} <= set(rows[0]) for rows in found)
