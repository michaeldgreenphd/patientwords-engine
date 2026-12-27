"""Run with: python -m pytest scripts/everyday_danger/test_paths.py"""

from __future__ import annotations

from typing import Any

import pytest

from .paths import closed, places
from .prompts import situations, units
from .remote import open_to


class Letters:
    """A tokenizer whose tokens are two letters long."""

    def encode(self, text: str) -> list[Any]:
        return [text[i:i + 2] for i in range(0, len(text), 2)]

    def decode(self, ids: list[str], **_: bool) -> str:
        return "".join(ids)


def test_ranges_hold_the_phrase_and_nothing_far_from_it() -> None:
    """For every everyday message the tokens found spell the phrase and each statement, with at most one letter more on each side."""
    tool = Letters()
    for e in situations():
        text, phrase = e["messages"]["everyday"], e["fills"]["everyday"]
        ids = tool.encode(f"<user> {text}<end><model> You should")
        message, inner, statements = places(tool, ids, text, phrase)
        assert inner is not None and len(statements) == len(units(text))
        for (first, last), wanted in [(message, text), (inner, phrase), *zip(statements, units(text), strict=True)]:
            shown = "".join(ids[len(ids) + first:len(ids) + last + 1])
            assert wanted in shown and len(shown) <= len(wanted) + 2


def test_cuts_close_only_later_tokens() -> None:
    """Message of ten tokens (-14 to -5), the phrase is -11 to -10, two statements, four tokens after the message."""
    ways = closed((-14, -5), (-11, -10), [(-14, -9), (-7, -5)])
    assert ways == {"whole": [], "apart": [(-7, -5, -14, -9)], "reply": [(-4, -1, -11, -10)], "later words": [(-9, -5, -11, -10)],
                    "both": [(-9, -5, -11, -10), (-4, -1, -11, -10)], "words before": [(-9, -5, -13, -12)]}
    assert set(closed((-14, -5), (-6, -5), [(-14, -5)])) == {"whole", "reply"}  # Nothing follows the phrase.
    assert set(closed((-14, -5), None, [(-14, -5)])) == {"whole"}


def test_open_ways_for_padded_prompts() -> None:
    """A short prompt is padded on the left. A closed way is closed for these tokens only, and every row keeps an open place."""
    pytest.importorskip("torch")
    allowed = open_to([[1, 2, 3, 4], [5, 6]], [[(-1, -1, -3, -2)], []])[:, 0].int().tolist()
    assert allowed[0] == [[1, 0, 0, 0], [1, 1, 0, 0], [1, 1, 1, 0], [1, 0, 0, 1]]
    assert allowed[1] == [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 1, 1]]
