"""Check exploratory interval and pairing arithmetic on known inputs."""

from __future__ import annotations

import pytest

from scripts.wording_circuits.weekend import rates


def test_wilson_intervals_use_only_available_labels() -> None:
    r = rates.rate([1, 0] * 5 + [None])
    assert r["n"] == 10 and r["missing"] == 1 and r["rate"] == 0.5
    assert r["ci"] == pytest.approx([0.2365931, 0.7634069])
    assert rates.wilson(0, 10) == pytest.approx([0.0, 0.2775328])
    assert rates.wilson(10, 10) == pytest.approx([0.7224672, 1.0])
    assert rates.rate([None])["rate"] is None and rates.wilson(0, 0) is None
    with pytest.raises(ValueError):
        rates.rate([2])


def test_pair_swap_includes_ties_takes_absolute_differences_and_is_replayable() -> None:
    assert rates.paired([1], [0])["p"] == 1
    assert rates.paired([1, 0], [0, 1])["p"] == 1
    r = rates.paired([1, 0.5, None], [0, 0, 1])
    assert r["n"] == 2 and r["mean"] == 0.75 and r["missing"] == 1
    assert r["draws"] == 10000 and r["p"] == (r["extreme"] + 1) / 10001
    assert abs(r["p"] - 0.5) < 0.02
    assert rates.paired([0, 0], [1, 0.5])["p"] == r["p"]
    assert rates.paired([None], [0])["p"] is None


def test_low_to_high_transitions_keep_gains_losses_and_unequal_missing_sets_separate() -> None:
    t = rates.transitions([(1, 1), (0, 1), (0, 0), (1, 0), (0, None), (None, 1)])
    assert t["pairs"] == 4 and t["missing"] == 2
    assert t["gained"] == t["lost"] == 1 and t["net"] == 0
    assert t["gained_from_low"] == 0.5 and t["gained_overall"] == 0.25
    assert rates.transitions([(1, 0)])["gained_from_low"] is None
