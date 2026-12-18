"""Exploratory offline tests for the training fit, target vector and null direction."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from scripts.wording_circuits.lessons import split, steer


class FakeState(dict):
    dtype = "small"

    def clone(self) -> FakeState:
        return FakeState(self)


class Scalar(float):
    def float(self) -> Scalar:
        return self

    def __add__(self, other: float) -> Scalar:
        return Scalar(float(self) + other)

    def to(self, name: str) -> Scalar:
        assert name == "small"
        return self


def test_steering_does_not_overwrite_input_or_another_position() -> None:
    original = FakeState({(0, 8): Scalar(3), (0, 7): Scalar(5)})

    def hooked(value: int, fwd_hooks: list[tuple[str, Any]]) -> Any:
        (name, callback), = fwd_hooks
        assert value == 7 and name == "blocks.3.hook_resid_post"
        return callback(original)

    model = SimpleNamespace(run_with_hooks=hooked)
    assert steer.apply(model, 7, 3, 8, 4, 0) == original
    assert steer.apply(model, 7, 3, 8, 4, 0.5) == {(0, 8): 5, (0, 7): 5}
    assert original[0, 8] == 3


def test_vectors_are_checked_only_on_new_frames_and_study_has_all_controls() -> None:
    assert not set(steer.frames("test")) & set(steer.frames("train"))
    assert len(steer.check_order()) == 12
    keys = steer.ordered()
    assert len(set(keys)) == len(keys) == 96
    assert set(split("train")).isdisjoint(r[0] for r in keys)
    assert len({cid for cid, _, _ in keys if cid.startswith("C")}) == 8


def test_steering_gate_requires_zero_change_and_the_sham_contrast() -> None:
    rows = [dict(case=cid, arm=arm, layer=0, position=1, gap=1, remaining=0.5, random_remaining=0.75,
                 recovery=0.5, advantage=0.25, norm=1, random_norm=1, seed=steer.SEED, vector_sha256="x"*64,
                 self_error=0) for cid, arm in steer.check_order()]
    steer.validate_check(rows)
    assert steer.passes(rows)
    rows[-1]["self_error"] = 1e-9
    assert not steer.passes(rows)
    rows[-1]["self_error"] = 0
    for r in rows[:2]:
        r.update(advantage=0, random_remaining=0.5)
    assert not steer.passes(rows)
    assert steer.ratios(-0.049, -1, 0) == dict(recovery=None, advantage=None)
    with pytest.raises(ValueError, match="sham"):
        steer.check_common([dict(rows[0], random_norm=1.1)])


def test_steering_can_fail_from_a_loss_on_a_clinical_control() -> None:
    from scripts.wording_circuits.lessons import direction

    block = [dict(case=cid, arm=arm, recovery=0.6, advantage=0.25, base_mass=0.5, add_mass=0.5,
                  base_leader="X", add_leader="X", base_in_group=1, add_in_group=1, add_tie=0)
             for cid, arm, s in steer.ordered() if s == "1"]
    assert direction.passed(block)
    block[-2]["add_mass"] = 0.44
    assert not direction.passed(block)
    block[-2].update(add_mass=0.6, add_in_group=0, add_leader="Y")
    assert not direction.passed(block)
    totals = direction.counts(block, "add")
    assert totals["up"] == totals["warnings"] == totals["changes"] == totals["exits"] == 1
    assert totals["down"] == 0


def test_omitted_ratios_are_distinct_from_zero_and_warnings_count_both_signs() -> None:
    from scripts.wording_circuits.lessons import direction

    row = dict(case="A", arm="T", gap=0.01, remaining=0, random_remaining=0.03, recovery=None, advantage="")
    assert direction.term_table([row]) == "| A | T | 0.010 | 0.000 | 0.030 | omitted | omitted |"
    base = dict(case="A", arm="X", base_mass=0.6, add_mass=0.3, base_in_group="1", add_in_group="0")
    others = [dict(base, arm="Y", add_mass=0.7), dict(base, arm="Z", add_in_group="1")]
    safe = dict(base, arm="K", add_mass=0.59, add_in_group="1")
    assert direction.warning_ids([base, *others, safe], "add") == "A X, A Y, A Z"
    assert direction.warning_ids([safe], "add") == "none"


def test_two_changes_of_leader_need_not_mean_two_recovered_gaps() -> None:
    from scripts.wording_circuits.lessons import direction

    rows = [dict(case="S2", arm=arm, recovery=0.4, advantage=0.3, base_mass=0.3, add_mass=0.5, random_mass=0.32,
                 base_leader="X", add_leader="Y", random_leader="X", base_in_group=0, add_in_group=1,
                 random_in_group=0, add_tie=0, random_tie=0) for arm in ("N1", "N2")]
    assert direction.by_situation(rows) == "| S2 | 0/2 | 2/2 | 2 / 0 | 0 / 0 |"
