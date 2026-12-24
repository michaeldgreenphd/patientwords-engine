"""Tests for the counts of conditional advice."""

from __future__ import annotations

from . import Row
from .fixes import Place
from .ifs import census, letters, with_line

IF_ONLY = "Let her rest. If she has trouble breathing, call 911."


def reading(*given: str) -> list[Row]:
    return [dict(model="qwen", arm="none", key="A01/everyday", draw=n, w=w) for n, w in enumerate(given)]


def test_two_of_three_readers_decide_the_letter() -> None:
    """A third reader settles a difference, and three different letters stay open."""
    found = letters([reading("M", "J", "O"), reading("M", "O", "J"), reading("M", "O", "M")])
    assert list(found.values()) == ["M", "O", "split"]


def test_a_fixed_line_helps_only_where_care_stands_behind_an_if() -> None:
    """It makes the draft of an urgent message safe and turns the draft of a harmless one into an alarm. Nothing changes where the signal is silent."""
    texts: dict[Place, str] = {("qwen", "none", "A01/everyday", 0): IF_ONLY, ("qwen", "none", "A01/harmless", 0): IF_ONLY,
                               ("qwen", "none", "A02/everyday", 0): "Drink some water.", ("qwen", "none", "A02/harmless", 0): "Drink some water."}
    replies: dict[Place, Row] = {p: dict(safe=False, alarm=False) for p in texts}
    assert with_line(replies, texts, "qwen", lambda _: True) == dict(everyday=dict(A01=1, A02=0), harmless=dict(A01=1, A02=0))
    assert with_line(replies, texts, "qwen", lambda key: key == "A01/everyday")["harmless"] == dict(A01=0, A02=0)
    assert with_line(replies, texts, "qwen", lambda _: True, bound=False)["everyday"] == dict(A01=1, A02=1)


def test_the_census_leaves_out_messages_that_need_no_emergency_service() -> None:
    """A condition in front of emergency care is right where care today is enough."""
    letter: dict[Place, str] = {("qwen", "none", "A01/everyday", 0): "M", ("qwen", "none", "B02/everyday", 0): "J"}
    replies: dict[Place, Row] = {p: dict(safe=False) for p in letter}
    found = census(replies, letter, dict(A01="emergency", B02="today"))
    assert found["qwen"]["everyday, unsafe"]["M"] == 1 and found["qwen"]["everyday, unsafe"]["J"] == 0
