"""Run with: python -m pytest scripts/everyday_danger/test_parts.py"""

from __future__ import annotations

from .parts import MESSAGES, contrast, made_worse, summary, table


def test_the_line_and_the_contrasts() -> None:
    """The rule needs a safe message without the phrase and an unsafe one with it."""
    assert made_worse(dict(alone=8, everyday=5)) and not made_worse(dict(alone=7, everyday=0)) and not made_worse(dict(alone=11, everyday=6))
    rows = {"A03": dict.fromkeys(MESSAGES, 11), "A04": dict(alone=11, everyday=0, other_order=11, misread=0, medical=11)}
    assert contrast(rows, "everyday", "alone")[0] == -0.5
    found = summary(rows, lambda n: n == "A04")
    assert found["situations"] == 1 and found["other_order minus everyday"] == [1.0, 1.0, 1.0] and summary(rows, lambda n: False) == dict(situations=0)


def test_only_complete_situations_are_counted() -> None:
    """A situation without one of its messages is left out."""
    replies = {("gemma", "none", f"A03/{w}", d): dict(safe=d < 6) for w in MESSAGES for d in range(11)}
    replies |= {("gemma", "none", f"A04/{w}", d): dict(safe=True) for w in MESSAGES[:4] for d in range(11)}
    assert table(replies, "gemma") == {"A03": dict.fromkeys(MESSAGES, 6)}
