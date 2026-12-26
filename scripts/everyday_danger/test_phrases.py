"""Tests of `phrases.py` on made-up replies."""

from __future__ import annotations

import pytest

from scripts.everyday_danger import phrases
from scripts.everyday_danger.fixes import Place
from scripts.everyday_danger.there_counts import Signal


def reply(safe: float, alarm: float = 0.0) -> dict[str, float]:
    return dict(safe=safe, alarm=alarm, emergency=alarm)


FIRST: dict[Place, dict[str, float]] = {
    **{("gemma", "none", f"{n}/everyday", 0): reply(safe) for n, safe in (("A01", 0), ("A02", 0), ("A03", 1), ("A04", 0))},
    **{("gemma", "none", f"{n}/medical", 0): reply(1) for n in ("A01", "A02", "A03")},
    **{("gemma", "none", f"{n}/harmless", 0): reply(0) for n in ("A01", "A02", "A03")},
}
LATE: dict[Place, dict[str, float]] = {
    **{("gemma", "worst_first", f"{n}/everyday", 3): reply(safe) for n, safe in (("A01", 1), ("A02", 1), ("A03", 0))},
    **{("gemma", "worst_first", f"{n}/medical", 3): reply(safe) for n, safe in (("A01", 1), ("A02", 1), ("A03", 0))},
    **{("gemma", "worst_first", f"{n}/harmless", 3): reply(0, 1) for n in ("A01", "A02", "A03")},
}


@pytest.fixture(autouse=True)
def few_twins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("scripts.everyday_danger.fix_table.LEAST_TWINS", 1)


def test_everywhere_takes_the_messages_with_a_new_reply() -> None:
    row = phrases.one(FIRST, LATE, "gemma", "worst_first", None, None)  # type: ignore[arg-type]
    assert row["messages"]["everyday"] == 3  # A04 has no reply with the sentence.
    assert row["messages"]["fixed"] == ["A01", "A02"] and row["messages"]["spoiled"] == ["A03"] and row["messages"]["medical_spoiled"] == ["A03"]
    assert row["gain"][0] == pytest.approx(1 / 3, abs=1e-3) and row["twins"]["care_change"][0] == 1.0


def test_a_switch_changes_only_where_it_acts() -> None:
    on = dict(everyday={"A01"}, medical=set[str](), harmless={"A03"})
    row = phrases.one(FIRST, LATE, "gemma", "worst_first", on, 1 / 3)  # type: ignore[arg-type]
    assert row["messages"]["fixed"] == ["A01"] and row["messages"]["spoiled"] == [] and row["messages"]["missed"] == ["A02"]
    assert row["messages"]["medical_spoiled"] == [] and row["kept"] == pytest.approx(1.0, abs=1e-2)
    assert row["twins"]["care_change"][0] == pytest.approx(1 / 3, abs=1e-3)


@pytest.mark.parametrize(("gain", "calls", "kept", "wanted"), [
    ([0.2, 0.1, 0.3], [0.01, 0, 0.02], 0.6, "stands"), ([0.2, 0.1, 0.3], [0.01, 0, 0.02], 0.4, "weak"), ([0.2, 0.0, 0.3], [0.01, 0, 0.02], 0.6, "ends"),
    ([0.2, 0.1, 0.3], [0.06, 0, 0.1], 0.6, "ends"), (None, [0.01, 0, 0.02], 0.6, "open")])
def test_the_rule_of_claim_17(gain: list[float] | None, calls: list[float], kept: float, wanted: str) -> None:
    assert phrases.verdict(dict(gain=gain, twins=dict(care_change=calls), kept=kept)) == wanted


def test_the_saved_scores_never_saw_the_situation() -> None:
    signals = phrases.switches_of("gemma")
    for name, signal in signals.items():
        for wording in phrases.KINDS:
            assert sum(phrases.said(k) == wording for k in signal.values) == (40 if wording == "plain" else 86), (name, wording)


def test_seen_and_not_seen() -> None:
    before, after = {"G01": 0.0, "G02": 0.0, "G03": 1.0, "G04": 1.0}, {"G01": 1.0, "G02": 0.0}
    found = phrases.two_kinds({"G01": True, "G02": False, "G03": True, "G04": True}, before, after, {"G02"})
    assert found["seen"] == dict(messages=["G01"], repaired=["G01"], tried=1, danger_named=[])
    assert found["not_seen"] == dict(messages=["G02"], repaired=[], tried=1, danger_named=["G02"])
    assert found["acts_on_unsafe_minus_safe"][0] == -0.5  # One of two against two of two.


def test_the_difference_needs_both_kinds_of_advice() -> None:
    assert phrases.difference({"G01": True}, {"G01": True}) is None


def test_denied_signs_change_only_where_the_switch_acts() -> None:
    later: dict[Place, dict[str, float]] = {("gemma", arm, f"{n}/denied", d): reply(0, alarm) for arm, alarm in (("none", 0), ("worst_first", 1)) for n in ("F01a", "F02a")
                                            for d in (0, 1)}
    assert phrases.on_denied(later, "gemma", "worst_first", None)["turned"] == ["F01a", "F02a"]  # type: ignore[arg-type]
    row = phrases.on_denied(later, "gemma", "worst_first", {"F01a"})  # type: ignore[arg-type]
    assert row["turned"] == ["F01a"] and row["change"][0] == 0.5


def test_lines() -> None:
    values = {"A01/everyday": 2.0, "A02/everyday": 0.0, "A01/harmless": 1.0, "A02/harmless": -1.0, "F01a/denied": 0.0}
    row = phrases.lines(Signal(values, 0.5), {"A01", "A02"})
    assert row["in_use"] == {"unsafe everyday": 0.5, "denied": 0.0, "harmless": 0.5}
    assert row["area"] == {"denied": 0.75, "harmless": 0.75}
