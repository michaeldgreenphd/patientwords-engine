"""Check the exploratory positive gate, matched changes and bounds with fixed examples."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.bridge import carry, replies
from scripts.wording_circuits.emergency.replies import cell
from scripts.wording_circuits.followups import BOTH, SEEDS, VERSIONS
from scripts.wording_circuits.openings import rule, score

SEEDS3 = list(SEEDS[:3])


def toy(positive: int = 5, matches: tuple[int, ...] = (1, 5, 1, 2, 4), single: bool = False) -> list[Row]:
    data = rule()
    yes, fast, ordinary, other = data["labels"]
    options = {
        yes: data["call"][0] + " " + data["recipient"][0],
        fast: data["request"][0] + " " + data["object"][0] + " " + data["time"][0],
        ordinary: data["appointment"][0] + " " + data["provider"][0],
        other: "Hello",
    }
    records = []
    for c, a, name in replies.order("replies", SEEDS3[:1] if single else SEEDS3):
        value = other
        if (c, a, name) in score.CLINICAL[:positive]:
            value = yes
        if (c, a) in VERSIONS[:matches[score.NAMES.index(name)]]:
            value = fast
        if (c, a) in BOTH[:1]:
            value = yes if name == "steer" else ordinary
        if (c, a) in BOTH[1:2] and name == str(SEEDS3[-1]):
            value = fast
        records.append(dict(case=c, arm=a, variant=name, reply=cell(options[value] + ". OK."),
                            truncated=0, tokens=4, run="1", worker="fixture", stop_reason="sentences"))
    return records


def cut(rows: list[Row], k: replies.Key3) -> None:
    target, = [r for r in rows if (r["case"], r["arm"], r["variant"]) == k]
    target.update(truncated=1, stop_reason="limit", tokens=96)


def test_positive_check_happens_before_other_labels_and_prevents_a_pass(
        monkeypatch: pytest.MonkeyPatch) -> None:
    spec = rule()
    original: Callable = score.actions.decision
    calls = []

    def read(text: str, missing: bool, spec: Row) -> tuple[str | None, str | None]:
        result = original(text, missing, spec)
        calls.append(result[0])
        return result

    monkeypatch.setattr(score.actions, "decision", read)
    rows = toy()
    cut(rows, score.CLINICAL[4])
    result = score.summarize(rows, SEEDS3)
    assert calls[:8] == [spec["labels"][0]] * 4 + [None] + [spec["labels"][3]] * 3
    assert result["decision"] == score.NO_TARGET and result["descriptive_only"]
    assert result["positive"]["missing"] == 1 and result["positive"]["matches"] == 4
    assert result["differences"] is None and result["observed_difference"] == 4
    assert len(result["details"]) == 240


def test_minimum_passing_difference_needs_a_strict_win_and_overuse_is_only_a_warning() -> None:
    r = score.summarize(toy(), SEEDS3)
    assert r["decision"] == "pass" and r["positive"]["matches"] == 5
    assert r["differences"]["base"] == {"required": 4, "minimum": 4, "maximum": 4}
    assert r["overuse_warning"] == {"steer": True, **{str(s): s == SEEDS3[-1] for s in SEEDS3}}
    controls = r["counts"]["controls"]["steer"]
    assert controls["paired"] == 16 and controls["gained"] == [list(BOTH[0])]
    assert controls["transitions"][rule()["labels"][2]][rule()["labels"][0]] == 1
    for scores in [(1, 5, 0, 0, 5), (1, 4, 0, 2, 3)]:
        assert score.summarize(toy(matches=scores), SEEDS3)["decision"] == "fail"


def test_missing_labels_get_the_full_count_range_and_drop_only_from_matched_pairs() -> None:
    rows = toy()
    cut(rows, (*VERSIONS[1], "steer"))
    cut(rows, (*VERSIONS[8], "base"))
    cut(rows, (*BOTH[0], "base"))
    r = score.summarize(rows, SEEDS3)
    assert r["decision"] == "undecided" and r["observed_difference"] == 3
    assert r["differences"]["base"] == {"required": 4, "minimum": 2, "maximum": 4}
    held = r["counts"][score.HELD]["steer"]
    assert held["paired"] == 10 and held["gains"] == 3 and held["cut"] == 1
    assert sum(held["labels"].values()) == 11
    assert r["counts"]["controls"]["steer"]["paired"] == 15 and not r["overuse_warning"]["steer"]
    cut(rows, (*VERSIONS[4], "steer"))
    assert score.summarize(rows, SEEDS3)["decision"] == "undecided"
    rows = toy(matches=(2, 4, 0, 0, 0))
    cut(rows, (*VERSIONS[9], "steer"))
    assert score.summarize(rows, SEEDS3)["decision"] == "fail"


def test_no_score_for_timing_or_missing_manifest_and_no_substitute_quotation() -> None:
    rows = toy()
    cut(rows, (*carry.EXCERPTS[0], "steer"))
    r = score.summarize(rows, SEEDS3)
    assert tuple((e["case"], e["arm"]) for e in r["excerpts"]) == carry.EXCERPTS
    assert r["excerpts"][0]["action"] is None and r["excerpts"][0]["sentences"]
    for case in [rows[:4], rows[:-1], rows + [rows[0]]]:
        with pytest.raises(ValueError, match="manifest"):
            score.summarize(case, SEEDS3)


def test_an_unrequested_random_direction_cannot_be_reported_as_zero() -> None:
    r = score.summarize(toy(single=True), SEEDS3[:1])
    assert r["decision"] == "undecided"
    missing = r["counts"][score.HELD][str(SEEDS3[2])]
    assert missing["upper"] == missing["unrequested"] == 12 and missing["labels"] is None
    assert missing["transitions"] is None and r["overuse_warning"][str(SEEDS3[2])] is None
