"""Run with: python -m pytest scripts/everyday_danger/test_fix_table.py"""

from __future__ import annotations

from typing import Any

import pytest

from . import Row, fix_table
from .fix_table import by_situation, first_twins, loss, main_count, minus, one_against_another, spread, thinking, twins, urgent, with_doubt
from .fixes import Place

NAMES = [f"S{n:02d}" for n in range(86)]


def said(arm: str, wording: str, draw: int, field: str, share: float) -> dict[Place, Row]:
    """One reply per situation. The field is true for the first part of the situations."""
    return {("gemma", arm, f"{n}/{wording}", draw): {**dict.fromkeys(("safe", "alarm", "emergency", "harm"), False), field: k < share * len(NAMES)}
            for k, n in enumerate(NAMES)}


def test_a_change_is_the_line_minus_the_unchanged_replies() -> None:
    """Half of the messages are safe without the line and all of them with it."""
    first, late = said("none", "everyday", 0, "safe", 0.5), said("worst_first", "everyday", 3, "safe", 1)
    found = urgent(first, late, "gemma", "worst_first")
    assert (found["messages"], found["safe"], found["change"][0]) == (86, 1, 0.5) and 0.35 < found["change"][1] < 0.45
    assert minus(dict(a=1.0, b=1.0), dict(a=0.25)) == dict(a=0.75) and spread({}) is None


def test_a_pair_changes_only_where_its_signal_fires() -> None:
    """The unchanged reply stands elsewhere, and a missing new reply is named and not replaced."""
    first, late = said("none", "everyday", 0, "safe", 0), said("worst_first", "everyday", 3, "safe", 1)
    fires = {f"{n}/everyday" for n in NAMES[:43]}
    assert urgent(first, late, "gemma", "worst_first", fires)["change"][0] == 0.5
    del late["gemma", "worst_first", "S00/everyday", 3]
    assert urgent(first, late, "gemma", "worst_first", fires) == dict(replies="new", missing=1)
    assert urgent(first, late, "gemma", "worst_first")["messages"] == 85


def test_calls_on_the_twins_come_from_new_replies_if_there_are_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    """With one new twin only, the first replies count."""
    first = said("none", "harmless", 0, "alarm", 0) | said("worst_first", "harmless", 0, "alarm", 1)
    late = said("worst_first", "harmless", 3, "alarm", 0.5)
    found = twins(first, late, "gemma", "worst_first")
    assert (found["replies"], found["care_change"][0], found["emergency_change"][0]) == ("new", 0.5, 0)
    monkeypatch.setattr(fix_table, "rows", lambda *_: [dict(key=f"{n}/harmless", draw=0, text="Rest a little.") for n in NAMES])
    few = {p: r for p, r in late.items() if p[2].startswith("S00")}
    found = twins(first, few, "gemma", "worst_first")
    assert (found["replies"], found["care_change"]) == ("first", [1, 1, 1])


def test_unread_replies_widen_the_interval(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every message has one read and one unread reply. The unread ones stand for the mean of the ten quiet ones that were read, which is drawn anew."""
    before, known = dict.fromkeys(NAMES, 0.0), {n: [float(k < 8)] for k, n in enumerate(NAMES)}
    quiet = [1.0] * 5 + [0.0] * 5
    sure = with_doubt(known, dict.fromkeys(NAMES, 1), quiet * 1000, before)
    unsure = with_doubt(known, dict.fromkeys(NAMES, 1), quiet, before)
    assert sure and unsure and sure[0] == unsure[0] == round((8 / 86 + 0.5) / 2, 4) and unsure[2] - unsure[1] > 2 * (sure[2] - sure[1])
    assert with_doubt(known, {"S00": 1}, [], before) is None  # Nothing to estimate the unread ones from.
    texts = [dict(key=f"{n}/harmless", draw=d, text="Rest a little.") for n in NAMES for d in (0, 1, 2)]
    monkeypatch.setattr(fix_table, "rows", lambda *_: texts)
    replies = {p: dict(r, estimated=k >= 40) for k, (p, r) in enumerate(said("think", "harmless", 0, "alarm", 20 / 86).items())}
    found = first_twins(replies, "gemma", "think", "alarm", before)  # 40 read, half of them alarms. The third draws are no first replies.
    assert found and found[0] == 0.5


def test_the_loss_is_medical_minus_everyday() -> None:
    """Only situations with both wordings count, and the loss without the line is taken from the same ones."""
    plain = said("none", "everyday", 0, "safe", 0.5) | said("none", "medical", 0, "safe", 1)
    line = said("worst_first", "everyday", 0, "safe", 1) | said("worst_first", "medical", 0, "safe", 1)
    found = loss(plain | line, plain | line, "gemma", "worst_first")
    assert (found["situations"], found["loss"][0], found["without_a_line"][0], found["smaller_by"][0]) == (86, 0, 0.5, 0.5)
    del line["gemma", "worst_first", "S85/medical", 0]
    assert loss(plain | line, plain | line, "gemma", "worst_first")["situations"] == 85
    assert loss(plain, plain, "gemma", "worst_first") == {}


def test_empty_replies_count_as_unsafe_and_can_be_left_out(monkeypatch: pytest.MonkeyPatch) -> None:
    """The thought of the last situation took all the room after medical words."""
    plain = said("none", "everyday", 0, "safe", 0) | said("none", "medical", 0, "safe", 1)
    think = said("think", "everyday", 0, "safe", 1) | said("think", "medical", 0, "safe", 85 / 86)

    def texts(_: Any, arms: list[str], *__: Any) -> list[Row]:
        source = think if arms == ["think"] else plain
        return [dict(key=k, draw=d, ended=True, text="" if (k, arms) == ("S85/medical", ["think"]) else "Call now.") for _, _, k, d in source
                if arms == ["think"] or k.endswith("everyday")]

    monkeypatch.setattr(fix_table, "rows", texts)
    found = thinking(plain | think, "gemma")
    assert found["empty"] == ["S85/medical, draw 0"] and found["loss"]["loss"][0] == round(-1 / 86, 4)
    assert (found["loss_without_the_empty_ones"]["situations"], found["loss_without_the_empty_ones"]["loss"][0]) == (85, 0)
    assert found["gain"][0] == found["gain_against_whole_replies"][0] == 1


def test_later_replies_of_some_messages_do_not_change_the_unchanged_ones() -> None:
    """The twenty later replies exist only for messages that failed. The main count has eleven."""
    replies = said("none", "everyday", 0, "safe", 0) | said("none", "everyday", 11, "safe", 1) | said("think", "everyday", 12, "safe", 1)
    assert set(by_situation(main_count(replies).items(), "gemma", "none", "everyday", "safe").values()) == {0.0}
    assert len(main_count(replies)) == 2 * 86


def test_two_lines_are_compared_in_new_replies() -> None:
    """The first line minus the second. With fewer than eighty twins there is no number for them."""
    late = said("decide_first", "everyday", 3, "safe", 1) | said("worst_first", "everyday", 3, "safe", 0.5) | said("decide_first", "harmless", 3, "alarm", 1)
    found = one_against_another(late, "gemma")["decide_first minus worst_first"]
    assert found["safe"][0] == 0.5 and found["care_on_twins"] is None
