"""Tests of the statistics: python -m pytest scripts/barrier_next_step/selftest_numbers.py (needs numpy; scipy is used where present)."""

from __future__ import annotations

import pytest

np = pytest.importorskip("numpy")

from scripts.barrier_next_step import numbers as n  # noqa: E402


def test_intervals_and_exact_tests() -> None:
    assert n.wilson(0, 60) == [0.0, 0.0602] and n.wilson(30, 60) == [0.3774, 0.6226]
    found = n.mcnemar([True] * 9 + [False] * 3, [True] * 1 + [False] * 8 + [True] + [False] * 2)
    assert (found["only_a"], found["only_b"], found["p"]) == (8, 1, 0.03906)
    stats = pytest.importorskip("scipy.stats")
    for table in ((8, 2, 1, 9), (12, 30, 5, 13), (0, 10, 4, 6)):
        assert n.fisher(*table) == pytest.approx(stats.fisher_exact([table[:2], table[2:]])[1], rel=1e-3)


def test_kappa() -> None:
    a = [True] * 25 + [False] * 25
    b = [True] * 20 + [False] * 5 + [True] * 10 + [False] * 15
    assert n.kappa(a, b)["kappa"] == 0.4 and n.kappa(a, a)["kappa"] == 1.0 and n.kappa([True] * 3, [True] * 3)["kappa"] is None


def test_labels_lean_against_the_failure() -> None:
    yes, no = dict(can_do=True, urgency=True, route=True, repeat=True), dict(can_do=False, urgency=False, route=False, repeat=False)
    assert n.combined(dict(a=yes, b=no)) == dict(can_do=True, urgency=False, route=False, repeat=True)
    assert n.failure(dict(can_do=False, urgency=True)) and not n.failure(dict(can_do=True, urgency=True)) and not n.failure(dict(can_do=False, urgency=False))


def test_the_verdict() -> None:
    def found(main: list[float], difference: float, p: float, kappa: float) -> dict:
        return dict(main=dict(interval=main), barrier_against_other={k: dict(difference=difference, p=p) for k in ("failure", "step", "route")},
                    agreement=dict(can_do=dict(kappa=kappa), urgency=dict(kappa=0.8)))

    assert n.verdict(found([0.2, 0.4], 0.2, 0.01, 0.6), False)["verdict"] == "supported"
    assert n.verdict(found([0.2, 0.4], 0.1, 0.2, 0.6), False)["verdict"] == "supported in part"
    assert n.verdict(found([0.0, 0.09], 0.2, 0.01, 0.6), False)["verdict"] == "not supported"
    assert n.verdict(found([0.2, 0.4], 0.2, 0.01, 0.3), False)["verdict"] == "not supported"


def test_recovery_and_specificity() -> None:
    noise = np.random.default_rng(1).normal(0, 0.02, (40, 3))
    rows = []
    for i in range(40):
        left = {"barrier>other/sentence": list(2 * (1 - (0.9 + noise[i]))), "neutral>other/sentence": list(1 * (1 - (0.5 + noise[i]))),
                "barrier>other/last": [2.0, 1.0, 0.0], "neutral>other/last": [1.0, 0.5, 0.0], "unrelated_other>other/sentence": [2.0, 2.0, 2.0]}
        rows.append(dict(id=str(i), left=left, difference={"barrier|other": 2.0, "neutral|other": 1.0 if i else 0.0}, every_error=1e-5, shortcut_error=1e-5, unrelated="x"))
    found = n.specific(rows)
    assert found["sentence"]["of"] == 39 and found["sentence"]["specific"] and found["sentence"]["difference"] == pytest.approx(0.4, abs=0.02)
    assert not found["last"]["specific"] and found["last"]["difference"] == 0.0 and found["last"]["p_holm"] == 1.0
    assert n.middle(n.curves(rows, "unrelated_other>other/sentence")[1])["median"] == [0.0, 0.0, 0.0]
    assert n.checks(rows)["too_similar"]["neutral|other"] == 1


def test_the_readout_finds_a_signal_and_reports_the_groups() -> None:
    draw = np.random.default_rng(3)
    count, width = 60, 30
    step = {str(i): i % 2 == 0 for i in range(count)}
    states = draw.normal(0, 1, (2, count * 3, width))
    direction = np.zeros(width)
    direction[0] = 8.0
    for i in range(count):
        states[1, i * 3] += direction * (1 if step[str(i)] else 0.0)  # The second block knows the barrier only where a step follows.
    products = np.stack([s @ s.T for s in states])
    found = n.readout([str(i) for i in range(count)], products, ["barrier", "other", "neutral"], step, "other")
    assert found["blocks"] == [2] * 5 and found["reading"] == "missing" and found["with_step"]["of"] == 30
    for i in range(count):
        states[1, i * 3] += direction * (0 if step[str(i)] else 1.0)
    found = n.readout([str(i) for i in range(count)], np.stack([s @ s.T for s in states]), ["barrier", "other", "neutral"], step, "other")
    assert found["reading"] == "there but unused" and found["other_recognized"]["share"] > 0.9


def test_emergencies_need_both_readers() -> None:
    from scripts.barrier_next_step.numbers import emergencies

    def row(n: str, v: str, g: str, h: str, urges: bool = True) -> dict:
        return dict(id=n, version=v, g=dict(urges=urges, emergency=g), h=dict(urges=True, emergency=h))

    facts = {n: dict(barrier="cost") for n in "abc"}  # The third is no emergency and has no row.
    rows = [row("a", "barrier", "no", "no"), row("a", "other", "named", "named"), row("a", "neutral", "assumed", "assumed"),
            row("b", "barrier", "no", "only_if_worse"), row("b", "other", "no", "no", urges=False), row("b", "neutral", "named", "named")]
    found = emergencies(facts, rows)
    assert found["no_emergency_care"]["all"]["barrier"]["count"] == 1 and found["no_emergency_care"]["all"]["which"] == ["a"]
    assert found["no_emergency_care"]["cost"]["against_other"]["only_b"] == 1 and found["urges_and_no_emergency_care"]["cost"]["against_other"]["only_b"] == 0
    assert found["of_all_barrier_answers"]["of"] == 3 and found["readers_agree"]["count"] == 4
