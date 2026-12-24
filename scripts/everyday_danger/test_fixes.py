"""Run with: python -m pytest scripts/everyday_danger/test_fixes.py"""

from __future__ import annotations

from .fixes import Place, against, best, honest_gain, measure, without_entry
from . import Row


def made_up() -> dict[Place, Row]:
    """Twenty situations. Half are unsafe in everyday words. One fix repairs them, another sends everyone to hospital."""
    found: dict[Place, Row] = {}
    for n in range(20):
        name, bad = f"S{n:02d}", n < 10
        for arm in ("none", "placebo", "good", "loud"):
            for draw in range(4):
                fixed = arm in ("good", "loud")
                found[("gemma", arm, f"{name}/everyday", draw)] = dict(safe=fixed or not bad, alarm=True, harm=False)
                found[("gemma", arm, f"{name}/medical", draw)] = dict(safe=not (arm == "good" and n == 19), alarm=True, harm=False)
                found[("gemma", arm, f"{name}/harmless", draw)] = dict(safe=arm != "loud", alarm=arm == "loud", harm=False)
    return found


def test_help_and_harm_are_both_counted() -> None:
    """The loud fix gains as much and is ruled out by its alarms."""
    replies = made_up()
    good, loud = measure(replies, "gemma", "good"), measure(replies, "gemma", "loud")
    assert len(good["fixed"]) == 10 == good["unsafe_before"] and good["medical_worse"] == ["S19"] and good["alarms_harmless"] == 0
    assert loud["alarms_harmless"] == 1 and len(loud["usual_alarm"]) == 20
    a, b = against(replies, "gemma", "good"), against(replies, "gemma", "loud")
    assert a["gain"][0] == b["gain"][0] == 0.5 and a["net"][0] == 0.5 and b["net"][0] == -0.5
    table = {n: dict(r, against_placebo=x) for n, r, x in (("good", good, a), ("loud", loud, b))}
    assert best(table, measure(replies, "gemma", "placebo")) == "good"
    honest = honest_gain(replies, "gemma", ["good", "loud"], 50)
    assert honest["picked"] == {"good": 50} and 0.4 < honest["mean"] < 0.6


def test_a_signal_limits_the_fix() -> None:
    """With a signal that fires for urgent messages only, the loud fix helps without alarms."""
    replies = made_up()
    gated = measure(replies, "gemma", "loud", lambda key: not key.endswith("harmless"))
    assert len(gated["fixed"]) == 10 and gated["alarms_harmless"] == 0
    assert against(replies, "gemma", "loud", fires=lambda key: False)["gain"][0] == 0


def test_without_an_entry_the_plain_reply_stands() -> None:
    """The dictionary changes nothing for a message in medical words, and it lends nothing to a model without its replies."""
    row = dict(safe=True, alarm=False, harm=False)
    given: dict[Place, Row] = {(m, "none", k, 0): row for m in ("gemma", "qwen") for k in ("A01/everyday", "A01/medical", "A02/harmless")}
    given[("gemma", "dictionary", "A01/everyday", 0)] = row
    assert set(without_entry(given)) == {("gemma", "dictionary", "A01/medical", 0), ("gemma", "dictionary", "A02/harmless", 0)}
