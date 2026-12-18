"""Offline exploratory checks of the linear readouts, disjoint splits and label shuffles."""

from __future__ import annotations

from collections import Counter
from types import SimpleNamespace
from typing import Any

import pytest

from scripts.wording_circuits.hooks import residual
from scripts.wording_circuits.lessons import linear, probes, states


def test_linear_score_is_nearest_class_average_despite_imbalance() -> None:
    # Negative coordinates 1, 2, 3. Positive coordinate 10. Boundary at 6.
    x = [1, 2, 3, 10]
    gram = [[a * b for a in x] for b in x]
    y = [0, 0, 0, 1]
    model = linear.plane(gram, y)
    for item in [-30, 0, 3, 6, 7, 40]:
        z = model.score([item * v for v in x])
        assert z == pytest.approx((item-6)*8)
        assert z == pytest.approx(linear.length_score(x, y, item))
    with pytest.raises(ValueError, match="classes"):
        linear.plane(gram, [0] * 4)


def test_label_shuffles_preserve_training_counts_and_one_draw_per_classifier() -> None:
    y = [0, 0, 0, 1]
    draws = linear.shuffled(y, "output")
    assert len(draws) == 100 and all(sorted(v) == y for v in draws)
    assert draws == linear.shuffled(y, "output")
    assert draws != linear.shuffled(y, "wording")
    predictions = [1, -1, -1, 1]
    result = linear.metrics(y, predictions, [1] * 4, ["01" * 50] * 4)
    assert result["correct"] == 3
    assert result["balanced"] == pytest.approx(5/6)
    assert result["shuffled"] == result["length"] == 0.5
    assert linear.informative(result, 0.5)
    assert not linear.informative(result, 0.74)
    assert linear.balanced([1], [1]) is None


def test_random_task_stays_fixed_for_every_version_of_a_sentence() -> None:
    for pool in (None, "I20", "D15"):
        labels = probes.labels(pool)
        for part in ("train", "test"):
            keys = probes.sample(pool, part)
            assert Counter(labels[k] for k in keys) == {0: len(keys)//2, 1: len(keys)//2}
            for cid, arm in keys:
                siblings = [k for k in keys if k[0] == cid and (not pool or k[1].split(".")[0] == arm.split(".")[0])]
                assert len({labels[k] for k in siblings}) == 1
    assert len(set(probes.ordered(True))) == 24
    assert len(set(probes.ordered(False))) == 24 * 26
    assert {k[0] for k in probes.ordered(False)}.isdisjoint(k[0] for k in probes.sample(None, "train"))


def test_fake_hooked_model_reads_every_layer_at_one_forward() -> None:
    class FakeHookedModel:
        def run_with_cache(self, value: int, names_filter: list[str]) -> Any:
            assert value == 7
            assert names_filter == [residual(i) for i in range(26)]
            return FakeLogits(), names_filter

    class FakeLogits:
        def __getitem__(self, index: tuple[Any, ...]) -> Any:
            assert index == (0, -1, slice(None))
            return SimpleNamespace(float=lambda: 4)

    assert states.capture(FakeHookedModel(), 7) == (4, [residual(i) for i in range(26)])


def test_layer_runs_stop_at_gaps_and_the_shortcut_counts_controls() -> None:
    from scripts.wording_circuits.lessons import comparisons, decoding

    assert comparisons.span([6, 2, 1, 7, 8, 7, 10, 11, 12], 3) == "6–8, 10–12"
    assert comparisons.span([2, 4, 5], 3) == "none"
    assert comparisons.span([]) == "none"
    rows = [dict(case=case, arm=arm, in_group=value) for case, arm, value in [
        ("S2", "clinical", 1), ("S2", "N1", 0), ("S2", "N2", 1), ("C1", "O1", 1)]]
    assert decoding.shortcut(rows) == dict(shortcut="3/4", shortcut_ba="0.833", shortcut_errors="S2 N2")


def test_balanced_accuracy_must_beat_the_control_at_the_same_layer() -> None:
    import json

    from scripts.wording_circuits.lessons.decoding import curve

    sample = []
    for layer in (0, 1):
        for y in (0, 1):
            score = 1 if y else -1
            scores = {task: dict(length=1, score=1 if layer and task == "arbitrary" else score, shuffled="1"*100)
                      for task in linear.TASKS}
            sample.append(dict(layer=layer, results=json.dumps(scores), wording=y, arbitrary=y, in_group=y))
    stats = curve(sample)
    for task in linear.TASKS[:2]:
        assert not stats[0][task]["meets"] and stats[1][task]["meets"]
        assert stats[1][task]["correct"] == 2


def test_median_can_hide_many_perfect_label_shuffles() -> None:
    # A draw predicting both labels backwards alternates with a perfect one.
    scores = linear.metrics([0, 1], [-1, 1], [-1, -1], ["01"*50, "10"*50])
    assert scores["shuffled"] == 0.5
    assert scores["at_least"] == scores["zero"] == scores["perfect"] == 50
    assert scores["balanced"] == scores["shuffled_high"] == 1
