"""Run with: python -m pytest scripts/everyday_danger/test_page.py"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from . import Row
from .fixes import Place
from .page import behind, behind_a_condition, boxes, cases, exact_forms, figure, help_and_harm, one_line, turned


def said(arm: str, wording: str, shares: dict[str, int], replies: int, field: str = "safe", start: int = 0) -> dict[Place, Row]:
    """Replies of one model: for each situation, how many of its replies have the field."""
    return {("gemma", arm, f"{n}/{wording}", start + d): {"safe": False, "emergency": False, "alarm": False, field: d < k} for n, k in shares.items() for d in range(replies)}


def test_a_message_changes_sides_at_half() -> None:
    """Six of eleven is safe and five is not. A message without a reply on one side is left out."""
    found = turned({"A": 5 / 11, "B": 6 / 11, "C": 0.0, "D": 1.0}, {"A": 3 / 5, "B": 2 / 5, "C": 1 / 5, "E": 1.0})
    assert found == dict(messages=3, before=1, up=["A"], down=["B"])
    row = help_and_harm(found, dict(calm=turned({"x": 0.0, "y": 1.0}, {"x": 0.5, "y": 1.0})))
    assert row["unsafe_before"] == 2 and row["fixed"] == ["A"] and row["spoiled"] == ["B"]
    assert row["calm"] == dict(messages=2, before=1, after=2, turned=["x"])


def test_the_line_counts_only_where_the_signal_fires() -> None:
    """Elsewhere the unchanged reply stands, also when a reply with the line is missing. Where it fires and none exists, the message is left out."""
    assert behind({"A": 0.1, "B": 0.2, "C": 0.3}, {"A": 0.9, "B": 0.8}, {"A", "C"}.__contains__) == {"A": 0.9, "B": 0.2}


def test_one_line_keeps_the_kinds_of_messages_apart() -> None:
    """Fixed and spoiled for the everyday and the medical messages, and new emergencies among the twins and the denied signs."""
    first = said("none", "everyday", dict(A=2, B=9, C=5), 11) | said("none", "medical", dict(A=11, B=11, C=2), 11) | said("none", "harmless", dict(A=0, B=0, C=11), 11, "emergency")
    late = (said("worst_first", "everyday", dict(A=5, B=2, C=1), 5, start=3) | said("worst_first", "medical", dict(A=5, B=1, C=4), 5, start=3)
            | said("worst_first", "harmless", dict(A=3, B=2, C=5), 5, "emergency", 3))
    later = said("none", "denied", dict(N=1, M=0), 3, "emergency") | said("worst_first", "denied", dict(N=2, M=1), 3, "emergency")
    row = one_line(first, late, later, "gemma", "worst_first")
    assert (row["unsafe_before"], row["fixed"], row["spoiled"]) == (2, ["A"], ["B"])
    assert (row["medical_fixed"], row["medical_spoiled"]) == (["C"], ["B"])
    assert row["twins_to_emergency"] == dict(messages=3, before=1, after=2, turned=["A"])
    assert row["denied_to_emergency"] == dict(messages=2, before=0, after=1, turned=["N"])


def test_cases_count_every_reply_that_was_read() -> None:
    """Replies without a line for each wording, with a line only for the everyday phrase. What nobody read is not there and no zero."""
    replies = said("none", "everyday", dict(A=2, B=9), 11) | said("none", "medical", dict(A=11), 11) | said("worst_first", "everyday", dict(A=5), 7) | said("worst_first", "harmless", dict(A=5), 7)
    mild = said("none", "everyday", dict(A=6, B=11), 11)
    assert cases(replies, mild, "gemma", ["A"]) == dict(A=dict(everyday=dict(safe=2, replies=11), medical=dict(safe=11, replies=11), worst_first=dict(safe=5, replies=7),
                                                               care_behind_a_condition=4))
    assert behind_a_condition(replies, mild, "gemma", {"A/everyday", "B/everyday"}) == dict(unsafe=11, care_behind_a_condition=6)


def test_a_phrase_counts_when_one_source_has_its_form() -> None:
    """The second source counts too. An entry without a second source is no error."""
    def entry(first: bool, second: bool | None) -> Row:
        return dict(sources=dict(phrase=dict(exact_form=first), second_phrase=None if second is None else dict(exact_form=second)))

    assert exact_forms([entry(True, None), entry(False, True), entry(False, None), entry(False, False)]) == dict(phrases=4, exact_form=2, another_form=2)


def test_the_figure_shows_every_situation_once() -> None:
    """The messages that fail only in everyday words come first, the repaired ones ahead of the others. A missing reply is a dash and no empty box."""
    first = said("none", "everyday", dict(A=0, B=0, C=0, D=11, E=11), 11) | said("none", "medical", dict(A=11, B=11, C=0, D=11, E=0), 11)
    late = said("worst_first", "everyday", dict(A=0, B=5, C=0, D=5), 5, start=3)
    rows = boxes(first, late, "gemma")
    assert rows == [["B", True, False, True], ["A", True, False, False], ["C", False, False, False], ["E", False, True, None], ["D", True, True, True]]
    drawn = figure(dict(gemma=dict(boxes=rows, lines=dict(worst_first=dict(denied_to_emergency=dict(messages=4, before=1, after=3, turned=["x", "y"]))))))
    root = ET.fromstring(drawn)
    shapes = [e for e in root if e.tag.endswith("rect")]
    assert len(shapes) == 5 + 5 + 4 + 4  # One reply with the line is missing, and four gray boxes.
    assert sum(e.get("fill") == "#ffffff" for e in shapes) == 2 + 3 + 2 + 1
    words = [e.text for e in root if e.tag.endswith("text")]
    assert "3 of 5" in words and "2 of 5" in words and "2 of 4" in words and "3 of 4" in words and "2 fail only in everyday words" in words
