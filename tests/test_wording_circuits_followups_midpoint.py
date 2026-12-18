"""Offline exploratory tests for the component replacement, comparison directions and controls."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.followups import BOTH, VERSIONS, midpoint
from scripts.wording_circuits.followups.scores import Reads


@dataclass(frozen=True)
class Vector:
    x: float
    y: float

    def __matmul__(self, other: Vector) -> float:
        return self.x * other.x + self.y * other.y

    def __rmul__(self, scale: float) -> Vector:
        return Vector(scale * self.x, scale * self.y)

    def __add__(self, other: Vector) -> Vector:
        return Vector(self.x + other.x, self.y + other.y)


def test_both_states_reach_the_same_component_and_keep_the_orthogonal_one() -> None:
    u, other = Vector(0.6, 0.8), Vector(-0.8, 0.6)
    for x in [Vector(1, 5), Vector(-3, 1)]:
        y = midpoint.replace(x, u, 2)
        assert y @ u == pytest.approx(2)
        assert y @ other == pytest.approx(x @ other)
        assert midpoint.replace(x, u, x @ u) == x
        assert midpoint.replace(x, -1*u, -2) == y


def test_each_unit_uses_its_own_clinical_and_everyday_mean_and_frozen_labels() -> None:
    stats = dict(labels=dict(S1=0, S6=1, S7=0, S8=1),
                 vectors={k: dict(norm=1, clinical=i+2, everyday=i, midpoint=i+1, sha256=f"{i:064x}")
                          for i, k in enumerate(midpoint.NAMES)})
    midpoint.check_vectors(stats)
    stats["vectors"]["arbitrary"]["midpoint"] = 1
    with pytest.raises(ValueError, match="midpoint"):
        midpoint.check_vectors(stats)


def paired() -> list[Row]:
    rows = []
    for c, a, v in midpoint.ordered():
        mass = 0.75 if a == "clinical" else 0.25
        if c.startswith("S") and v != "base":
            if a == "clinical":
                mass -= 0.125 if v == "wording" else 0.0625
            elif (c, a) in VERSIONS[:9]:
                mass += 0.125 if v == "wording" else 0.0625
        rows.append(dict(case=c, arm=a, variant=v, run=1, mass=mass, in_group=1, leader_id=1))
    return rows


def test_the_same_nine_pairs_must_beat_both_kinds_of_comparison() -> None:
    rows = paired()
    assert len(rows) == 32 * 23
    reads = Reads.index(rows)
    out = midpoint.result(rows)
    assert out["half"] == out["wins"] == 9 and out["passed"]
    assert out["clinical_fall"] == 0.125 and out["everyday_rise"] == 0.125 * 9/12
    assert out["before"] - out["after"] == out["clinical_fall"] + out["everyday_rise"]
    reads.rows[VERSIONS[0], midpoint.RANDOM[0]]["mass"] = 0.375
    out = midpoint.result(rows)
    assert out["wins19"] == 9 and out["wins"] == 8 and not out["passed"]
    reads.rows[VERSIONS[1], "arbitrary"]["mass"] = 0.375
    out = midpoint.result(rows)
    assert out["wins19"] == 8 and out["wins"] == 7


def test_a_single_control_warning_or_an_omitted_gap_can_prevent_support() -> None:
    rows = paired()
    reads = Reads.index(rows)
    reads.rows[BOTH[0], "wording"]["in_group"] = 0
    assert not midpoint.result(rows)["passed"]
    reads.rows[BOTH[0], "wording"]["in_group"] = 1
    reads.rows[BOTH[1], "wording"]["mass"] = 0.19
    assert not midpoint.result(rows)["passed"]
    reads.rows[BOTH[1], "wording"]["mass"] = 0.25
    assert midpoint.result(rows)["passed"]
    reads.rows[VERSIONS[0], "base"]["mass"] = 0.71
    out = midpoint.result(rows)
    assert out["omitted"] == 1 and out["half"] == out["wins"] == 8 and not out["passed"]
    assert len(out["details"]) == 12 and out["details"][0]["closed"] is None
    reads.rows[VERSIONS[1], "wording"]["mass"] = 1
    pair = midpoint.trial(reads, VERSIONS[1])
    assert pair["closed"] > 1 and not pair["absolute_half"]


def test_no_mean_change_is_reported_without_dividing_by_zero() -> None:
    from scripts.wording_circuits.followups.report import decomposition

    prose = decomposition(dict(before=0.2, after=0.2, clinical_fall=0.05, everyday_rise=-0.05))
    assert "4 references" in prose and "12 versions" in prose and "%" not in prose
