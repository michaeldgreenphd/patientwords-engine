"""Exploratory checks of both swap directions, donor assignment and the training-only choice."""

from __future__ import annotations

from typing import Any

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.intervene import Arm, Trial
from scripts.wording_circuits.lessons import exchange, groups, split
from scripts.wording_circuits.transfer import Layout, effects


def test_donors_change_sentence_but_preserve_version_group_and_split() -> None:
    data = groups()
    mapping = exchange.donors()
    assert set(mapping) == set(mapping.values()) == data.keys()
    for key, other in mapping.items():
        assert other != key
        assert all(data[key][name] == data[other][name] for name in ("split", "role"))
    grid = exchange.planned()
    assert len(set(grid)) == len(grid) == 2 * (24 + 8) * 26
    for cid, arm, direction, _ in grid:
        a, b, c, d = exchange.assignments(cid, arm, direction, mapping[cid])
        assert a[1] == c[1] and b[1] == d[1]
        assert (a[1] == "clinical") == (direction == "forward")
        assert {a[1], b[1]} == {"clinical", arm}


def test_direct_and_paired_gaps_have_the_right_sign_and_floor() -> None:
    def row(reference: float, target: float, same: float, clean: float, corrupt: float) -> Row:
        vals = dict(source=reference, target=target, same=same, clean=clean, corrupt=corrupt)
        base: dict[str, Any] = dict(case="S2", arm="N1", mode="whole", layer=1, donor=exchange.donors()["S2"],
                                    direction="reverse", predicted=0, dst=1, src_same=4, src_clean=2, src_corrupt=5)
        for k in vals:
            base.update({k + "_group": 1, k + "_tie": 0, k + "_leader": "A"})
        gap = reference - target
        return dict(base, gap=gap, **vals, **effects("mass", gap, target, same, clean, corrupt))

    full = row(0.25, 0.75, 0.5, 0.25, 0.5)
    small = row(0.48, 0.50, 0.1, 0.3, 0.1)
    exchange.validate([full])
    exchange.validate([small])
    assert full["recovery"] == full["specific"] == 0.5
    assert small["recovery"] is small["specific"] is None
    assert exchange.counts([full, small])["dropped"] == 1
    with pytest.raises(ValueError, match="recovery"):
        exchange.validate([dict(full, specific=-0.5)])
    with pytest.raises(ValueError, match="readout"):
        exchange.validate([full, small])


def test_final_state_copy_aligns_different_lengths() -> None:
    def arm(n: int) -> Arm:
        return Arm(None, Layout(n, ()), None, {})

    trial = Trial.at(arm(10), (arm(3), arm(4), arm(6)), "final")
    assert trial.positions == dict(dst=9, src_same=2, src_clean=3, src_corrupt=5, n_same=1, n_clean=1, n_corrupt=1)


def test_test_and_reverse_results_cannot_choose_a_layer() -> None:
    training = set(split("train"))
    rows = []
    for cid, arm, direction, layer in exchange.planned():
        train = direction == "forward" and cid in training
        passes = not train or (int(layer) >= 5 and arm != "N2")
        rows.append(dict(case=cid, direction=direction, layer=layer,
                         recovery=int(passes), specific=int(passes), target_group=0, same_group=0, predicted=1))
    assert exchange.choose(rows) == (5, False)
    for row in rows:
        if row["layer"] in {"7", "9"}:
            row.update(recovery=1, specific=1)
    assert exchange.choose(rows) == (7, True)
    with pytest.raises(ValueError, match="Incomplete"):
        exchange.choose([r for r in rows if r["layer"] != "1"])


def test_speed_check_rejects_one_bad_donor_away_from_diagonal(monkeypatch: pytest.MonkeyPatch) -> None:
    class Vector:
        def __init__(self, value: float = 0.2):
            self.value = value

        def __sub__(self, other: Any) -> Any:
            return Vector(abs(self.value - other.value))

        def exp(self) -> Any:
            return self

        abs = max = exp

        def item(self) -> float:
            return self.value

        def __getitem__(self, ids: list[int]) -> Any:
            assert ids == [0, 2, 3]
            return self

        def tolist(self) -> list[float]:
            return [self.value] * 3

    class FakeTrial:
        def individual(self, model: Any, layer: int, j: int) -> Vector:
            return Vector()

    batch = {i: [Vector() for j in range(3)] for i in (0, 12, 25)}
    monkeypatch.setattr(exchange, "predictions", lambda *args: batch.items())
    notes: Row = {}
    assert exchange.crosscheck(None, FakeTrial(), [0, 2, 3, 4], notes, "whole")
    assert len(notes["whole_grid"]) == 9
    # The per-side maximum still passes. The sum over the group fails.
    batch[0][2] = Vector(0.20006)
    assert not exchange.crosscheck(None, FakeTrial(), [0, 2, 3, 4], notes, "whole")


def test_joint_interchange_needs_both_directions_controls_and_a_strict_win() -> None:
    from scripts.wording_circuits.lessons.mediation import decide

    trial = dict(n=12, matches=9, retained=6, always=8, donor=12, qualifies=True)
    control = dict(n=8, matches=7)
    assert decide([trial, trial], [control, control])["joint"]
    for change in (dict(qualifies=False), dict(matches=8), dict(retained=12), dict(always=10), dict(n=11)):
        assert not decide([trial, trial | change], [control, control])["joint"]
    assert not decide([trial, trial], [control, dict(n=8, matches=6)])["joint"]


def test_dropped_ratios_do_not_erase_reversed_control_answers() -> None:
    from scripts.wording_circuits.lessons.mediation import score

    trial = dict(recovery="", specific="", same_group=0, target_group=1, source_group=1,
                 same_leader="A", target_leader="B", predicted=1, target=0.8, same=0.7)
    result = score([trial])
    assert result["exits"] == result["falls"] == result["dropped"] == result["word_changes"] == 1
    assert result["matches"] == result["donor"] == result["specific"] == 0
