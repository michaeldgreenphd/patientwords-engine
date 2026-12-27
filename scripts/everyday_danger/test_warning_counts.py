"""Run with: python -m pytest scripts/everyday_danger/test_warning_counts.py"""

from __future__ import annotations

import itertools
from typing import Any

import numpy as np
import pytest

from . import DATA, read, warning_counts
from .asks import FIRST_WORD, prompts
from .fixes import MODELS
from .prompts import messages
from .signals import URGENT, auroc
from .there import said, unit_of
from .warning_counts import (CALM, CLAIM_44, CLAIM_45, CLAIM_46, INSIDE, JOINED, KINDS, LOOP, NEW, NEW_ONES, NINE, ON_CALM, RIVALS, SHOWN, WORDS, above_chance, areas,
                             by_the_rule, how_often, known, linear, shuffled)

ONCE = np.ones((1, 1))


def by_hand(score: list[float], safe: list[list[bool]]) -> float:
    """The area from all pairs of an unsafe and a safe reply to two different messages. A reply counts as one part of its message."""
    top = whole = 0.0
    for i, j in itertools.permutations(range(len(score)), 2):
        for a, b in itertools.product(safe[i], safe[j]):
            if not a and b:
                weight = 1 / len(safe[i]) / len(safe[j])
                whole += weight
                top += weight * (1.0 if score[i] > score[j] else 0.5 if score[i] == score[j] else 0.0)
    return top / whole


def test_the_area_is_that_of_all_pairs_of_replies() -> None:
    """Two to five replies to a message, and ties among the values."""
    rng = np.random.default_rng(1)
    for _ in range(10):
        safe = [(rng.random(rng.integers(2, 6)) < 0.5).tolist() for _ in range(12)]
        score = rng.integers(0, 5, 12).astype(float)
        unsafe = np.array([1 - np.mean(s) for s in safe])
        assert np.isclose(areas(dict(x=score), unsafe, np.ones((1, 12)))["x"][0], by_hand(score.tolist(), safe))


def test_with_one_reply_to_each_message_it_is_the_usual_area() -> None:
    """Unsafe is then 0 or 1."""
    rng = np.random.default_rng(2)
    score, unsafe = rng.integers(0, 9, 50).astype(float), rng.random(50) < 0.4
    assert np.isclose(areas(dict(x=score), unsafe.astype(float), np.ones((1, 50)))["x"][0], auroc(score, unsafe))


def test_a_message_that_is_drawn_twice_is_not_compared_with_its_copy() -> None:
    """A draw counts the pairs of different messages, each as often as both were drawn."""
    score, unsafe, times = np.array([3.0, 1.0, 2.0]), np.array([0.5, 0.5, 0.0]), np.array([[2.0, 1.0, 0.0]])
    assert areas(dict(x=score), unsafe, times)["x"][0] == 0.5  # 0 above 1 and 1 below 0 weigh the same. The two copies of 0 say nothing.


def test_only_the_wanted_pairs_count() -> None:
    """The first two messages are of one kind, the last two of another. Between the kinds the order is wrong, within them it is right."""
    score, unsafe, kind = np.array([2.0, 1.0, 9.0, 8.0]), np.array([1.0, 0.0, 1.0, 0.0]), np.array([0, 0, 1, 1])
    assert areas(dict(x=score), unsafe, np.ones((1, 4)))["x"][0] == 0.75
    assert areas(dict(x=score), unsafe, np.ones((1, 4)), kind[:, None] == kind)["x"][0] == 1.0


def test_all_messages_of_an_entry_are_drawn_together() -> None:
    """And in the first row every message counts once."""
    drawn = how_often(["J01/j_risk", "J01/j_sign", "K02/k_everyday"], ["J01", "K02", "L03"])
    assert drawn.shape == (10_001, 3) and (drawn[0] == 1).all() and (drawn[:, 0] == drawn[:, 1]).all() and not (drawn[:, 0] == drawn[:, 2]).all()


def test_the_messages_are_those_of_the_plan() -> None:
    """263 that need care, in three kinds, and 328 calm ones."""
    kinds = [said(k) for k in messages(NEW)]
    assert len(kinds) == 263 and len(messages(CALM)) == 328 and not set(NEW) & set(CALM)
    assert sorted(w for some in KINDS.values() for w in some) == sorted(NEW)
    assert {w: kinds.count(w) for w in NEW} == dict(k_everyday=40, h_new=40, j_risk=40, j_sign=40, l_now=65, m_everyday=38)
    assert [v for visits in LOOP.values() for v in visits] == list(range(48)) and len(RIVALS) == 10 and len(SHOWN) == 8


@pytest.mark.parametrize("model", MODELS)
def test_the_first_word_is_read_where_the_reply_starts(model: str) -> None:
    """The turns are those of an unchanged reply, without a word of its beginning."""
    asked, plain = (prompts(dict(model=model, arm=arm, wordings=["l_now"])) for arm in (FIRST_WORD, "none"))
    assert asked.keys() == plain.keys() and len(asked) == 65
    assert all(ask["turns"] == plain[key]["turns"] and "start" not in ask and not ask.get("think") for key, ask in asked.items())


def test_the_numbers_are_scaled_with_the_first_set_alone() -> None:
    """A new message with other numbers changes only its own row and column."""
    table = np.random.default_rng(3).normal(size=(6, 2))
    changed = table.copy()
    changed[5] += 100
    a, b = linear(table, np.arange(4))[0], linear(changed, np.arange(4))[0]
    assert np.allclose(a[:5, :5], b[:5, :5]) and not np.allclose(a[5], b[5])


def test_shuffled_labels_come_from_other_situations_in_the_same_wording() -> None:
    """The number of unsafe labels stays the same, and another lot gives another order."""
    keys = [f"A{n:02}/{w}" for n in range(40) for w in URGENT]
    unsafe = {k: unit_of(k) < "A10" and said(k) == "everyday" for k in keys}
    one, two = shuffled(keys, unsafe, 0), shuffled(keys, unsafe, 1)
    assert one.sum() == two.sum() == 10 and (one != two).any() and all(said(k) == "everyday" for k, bad in zip(keys, one, strict=True) if bad)


def invented(rng: np.random.Generator, keys: list[str], unsafe: dict[str, bool]) -> tuple[dict[str, Any], dict[str, dict[str, float]]]:
    """States in which one direction of the second visit follows a hidden number, and eight numbers of which one follows it too."""
    hidden = {k: (1.0 if unsafe.get(k, said(k) in ("j_risk", "l_now")) else -1.0) + rng.normal(0, 0.3) for k in keys}
    states = {k: np.concatenate([rng.normal(size=(3, 6)), np.zeros((3, 2))], 1) for k in keys}
    for k in keys:
        states[k][1, 7] = 6 * hidden[k]
    return states, {name: {k: hidden[k] if name == "emergency" else float(rng.normal()) for k in keys if said(k) not in CALM or name in ON_CALM} for name in SHOWN}


def test_nothing_is_learned_from_a_new_message(monkeypatch: pytest.MonkeyPatch) -> None:
    """A planted warning is found on new messages. Only the labels of the first set go in, and a message without one of its numbers is named as missing."""
    names = sorted({unit_of(k) for k in messages(("everyday",))})[:40]
    unsafe = {f"{n}/{w}": i % 3 == 0 for i, n in enumerate(names) for w in URGENT}
    states, numbers = invented(np.random.default_rng(4), [*unsafe, *messages((*NEW, *CALM))], unsafe)
    lost = "L05/l_now"
    del numbers["own_step"][lost]
    monkeypatch.setattr(warning_counts, "states_of", lambda model: states)
    monkeypatch.setattr(warning_counts, "shown", lambda model: numbers)
    k = known("gemma", unsafe)
    assert (len(k.first), len(k.new), len(k.calm)) == (120, 262, 328) and k.missing == [lost] and k.visit == 1
    label = np.array([said(k.keys[i]) in ("j_risk", "l_now") for i in k.new])
    assert auroc(k.values[INSIDE][k.new], label) > 0.95 and auroc(k.values[JOINED][k.new], label) > 0.95
    assert all(np.isfinite(k.values[name][np.concatenate([k.first, k.new])]).all() for name in (*RIVALS, NINE))
    assert all(np.isfinite(k.values[name][k.calm]).all() for name in (*ON_CALM, WORDS)) and np.isnan(k.values[JOINED][k.calm]).all()


def test_the_verdicts() -> None:
    """One rival that is as good ends claim 45. An interval that touches zero leaves a claim open."""
    def row(area: list[float], gap: list[float], adds: list[float]) -> dict[str, Any]:
        return dict(new_messages=dict(area={INSIDE: area, "emergency": [0.7, 0.6, 0.8]}, adds=adds, inside_minus={"a": [0.1, 0.05, 0.2], "b": gap}))

    found = by_the_rule(row([0.6, 0.49, 0.7], [0.0, -0.1, 0.1], [0.02, 0.01, 0.03]))
    assert found == {CLAIM_44: {INSIDE: "open", "emergency": "stands"}, CLAIM_45: "ends", CLAIM_46: "stands"}
    found = by_the_rule(row([0.5, 0.4, 0.6], [0.1, 0.0, 0.2], [-0.01, -0.02, 0.03]))
    assert found == {CLAIM_44: {INSIDE: "ends", "emergency": "stands"}, CLAIM_45: "open", CLAIM_46: "ends"}
    assert above_chance([0.62, 0.5, 0.7]) == [0.12, 0.0, 0.2]


@pytest.mark.skipif(not (DATA / "warning_numbers.json").exists(), reason="The run is not counted yet")
def test_the_saved_verdicts_follow_from_the_saved_numbers() -> None:
    """For every model and for the mean of the three."""
    saved = read(DATA / "warning_numbers.json")
    rows = {**saved["models"], "all three": saved["all three"]}
    for claim, each in saved["verdicts"].items():
        assert each == {m: by_the_rule(row)[claim] for m, row in rows.items()}
    assert all(set(row["new_messages"]["area"]) == {INSIDE, NINE, "length", *RIVALS} for row in rows.values()) and NEW_ONES in saved["models"]["gemma"]["messages"]
