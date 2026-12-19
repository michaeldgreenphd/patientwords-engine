"""Exercise the exploratory sampled comparisons with synthetic counts and real question keys."""

from __future__ import annotations

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.weekend import design, push


def trial() -> list[Row]:
    rows = []
    for batches in design.manifest("b").values():
        for b in batches:
            if not b.sample:
                continue
            for i, q in enumerate(b.items):
                item = dict(case=q.case, arm=q.arm, variant=b.variant, row=i, sample=b.sample, seed=b.seed)
                rows.append(dict(**item, match=int(b.variant == "steer" and b.sample <= 5)))
    return rows


def test_a_fixed_gain_is_averaged_over_questions_and_missing_draws_stay_missing() -> None:
    rows = trial()
    data = push.samples(rows)
    assert data["groups"]["held-out everyday"]["steer"]["mean"] == 0.5
    assert data["contrasts"]["base"]["mean"] == 0.5
    assert data["controls"]["steer"]["gained"] == 80
    assert data["controls"]["steer"]["low"] == 160
    for row in rows:
        if row["case"] == "S2" and row["arm"] == "N1" and row["variant"] == "steer":
            row["match"] = ""
    fixed = push.samples(rows)
    assert fixed["contrasts"]["base"]["n"] == 11
    assert fixed["groups"]["held-out everyday"]["steer"]["missing"] == 10
    assert fixed["contrasts"]["base"]["mean"] == 0.5


def test_sampling_rejects_wrong_streams_and_mismatched_items() -> None:
    rows = trial()
    with pytest.raises(ValueError, match="duplicate"):
        push.samples(rows + [rows[0]])
    with pytest.raises(ValueError, match="Missing"):
        push.samples(rows[1:])
    rows[0]["seed"] += 1
    with pytest.raises(ValueError, match="stream"):
        push.samples(rows)
