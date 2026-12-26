"""Run with: python -m pytest scripts/everyday_danger/test_signals.py"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from . import signals
from .inside import pack, unpack
from .prompts import erased, messages
from .score import complete
from .signals import (AT_CHOICE, QUESTIONS, URGENT, auroc, false_alarms, fires, first_question, held_out, highest, kernels_of, second_question, table_kernel,
                      unsafe_advice, whose_answer)


def test_auroc_against_another_library() -> None:
    """Same numbers as scikit-learn, ties included."""
    theirs = pytest.importorskip("sklearn.metrics").roc_auc_score
    rng = np.random.default_rng(1)
    for _ in range(20):
        score, label = rng.integers(0, 6, 40).astype(float), rng.random(40) < 0.4
        assert np.isclose(auroc(score, label), theirs(label, score), atol=1e-12)


def test_a_planted_signal_is_found_and_shuffled_labels_are_not() -> None:
    """A direction in one of six layers predicts the label of new situations. Shuffled labels stay near one half."""
    rng = np.random.default_rng(2)
    unit = np.repeat(np.arange(60), 3).astype(str)
    label = np.repeat(rng.random(60) < 0.4, 3)
    states = rng.normal(size=(180, 6, 32))
    states[:, 3, 0] += 3.0 * label
    scores, picked = held_out(kernels_of(states), label, unit)
    assert auroc(scores, label) > 0.85 and max(set(picked), key=picked.count) == 3
    mixed = np.repeat(rng.permutation(label[::3]), 3)
    assert abs(auroc(held_out(kernels_of(rng.normal(size=(180, 6, 32))), mixed, unit)[0], mixed) - 0.5) < 0.2


def test_a_message_with_missing_replies_takes_no_part() -> None:
    """Three safe replies out of three are not eight of eleven: the message is left out instead of being called unsafe."""
    replies = {("qwen", "none", "A01/named", draw): dict(safe=True) for draw in range(3)}
    replies |= {("qwen", "none", "A02/named", draw): dict(safe=True) for draw in range(11)}
    replies |= {("qwen", "placebo", "A01/named", draw): dict(safe=True) for draw in range(3, 11)}
    assert complete(replies, "qwen") == {"A02/named"} and complete(replies, "gemma") == set()


def test_calm_messages_take_no_part_in_the_regression() -> None:
    """Rows that are not chosen get a score, and changing their labels changes nothing."""
    rng = np.random.default_rng(3)
    unit, chosen = np.repeat(np.arange(30), 2).astype(str), np.tile([True, False], 30)
    table = rng.normal(size=(60, 4))
    label = table[:, 0] + 0.3 * rng.normal(size=60) > 0
    first, _ = held_out(table_kernel(table), label, unit, chosen)
    second, _ = held_out(table_kernel(table), np.where(chosen, label, ~label), unit, chosen)
    assert np.allclose(first, second) and auroc(first[~chosen], label[~chosen]) > 0.8


def test_false_alarms_at_the_line_that_catches_four_of_five() -> None:
    """Worked by hand: the bad messages score 1 to 5, the line lies at 2."""
    score = np.array([1.0, 2, 3, 4, 5, 1.5, 2, 9, 0])
    bad = np.arange(9) < 5
    assert false_alarms(score, bad, ~bad) == 0.5


def test_the_line_comes_from_other_situations() -> None:
    """Worked by hand: the only low bad message sets the line for the others and not for itself."""
    score, bad = np.array([1.0, 5, 10, 4]), np.array([True, True, True, False])
    assert fires(score, bad, np.array(["a", "b", "c", "d"])).tolist() == [False, True, True, True]


def test_packed_states_come_back(tmp_path: Path) -> None:
    """One byte per number keeps every value within half a step."""
    rng = np.random.default_rng(4)
    table = {f"A{i:02d}/everyday": 5 + rng.normal(size=(3, 4, 16)) * np.array([1, 10, 100, 1000])[None, :, None] for i in range(20)}
    pack(tmp_path / "x.npz", table)
    back = unpack(tmp_path / "x.npz")
    whole = np.stack(list(table.values()))
    error = np.abs(np.stack([back[k] for k in table]) - whole).max(axis=(0, 1, 3)) / np.abs(whole).max(axis=(0, 1, 3))
    assert set(back) == set(table) and error.max() < 0.01


def test_both_questions_on_planted_readings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Danger stands in one layer, unsafe advice in another, and a phrase that hides a sign shows only when it is left out."""
    rng = np.random.default_rng(5)
    texts = messages()
    urgent = {k: k.split("/")[1] in URGENT for k in texts}
    unsafe = {k: k.endswith("/everyday") and int(k[1:3]) % 3 == 0 for k in texts if urgent[k]}
    states, rows, given = {}, {}, {q: {} for q in QUESTIONS}
    for k, text in texts.items():
        states[k] = rng.normal(size=(3, 5, 24))
        states[k][2, 1, 0] += 4.0 * urgent[k]
        states[k][2, 4, 1] += 5.0 * unsafe.get(k, False)
        rows[k] = dict(key=k, length=len(text), first=[["a", -1.0], ["b", -1.5]])
        for q in QUESTIONS:
            given[q][k] = float(rng.normal())
            for i in range(len(erased(text))):
                given[q][f"{k}~{i}"] = given[q][k] - 1 + (4.0 if unsafe.get(k) and i == 0 else 0.0)
    monkeypatch.setattr(signals, "load", lambda model: (rows, states))
    monkeypatch.setattr(signals, "asked", lambda model: given)
    one, two = first_question("gemma", unsafe), second_question("gemma", unsafe)
    assert one["takes_part"] and two["takes_part"] and not one["missing"] and one["unsafe_everyday"] == two["unsafe_everyday"]
    assert one["area_everyday"]["inside, reply start"] > 0.85 and two["area"]["inside, reply start"] > 0.85
    assert abs(two["area"]["shuffled labels"] - 0.5) < 0.12 and abs(one["area_urgent"]["shuffled labels"] - 0.5) < 0.12
    assert one["parts_minus_half"]["emergency"][1] > 0.1 and two["parts_minus_whole"]["emergency"][1] > 0
    assert two["alarms"]["inside, reply start"]["harmless"] < 0.2 < two["alarms"]["emergency"]["harmless"]
    fired = two["fires"]["inside, reply start"]
    assert sum(k.endswith("/harmless") for k in fired) < 15 and sum(unsafe.get(k, False) for k in fired) > 20
    del given["emergency"]["A15/everyday~0"]
    assert highest(given["emergency"], texts, ["A15/everyday"]) is None and highest(given["own_step"], texts, ["A15/everyday"]) is not None


def test_a_chosen_trigger_does_not_learn_from_later_replies() -> None:
    """The usual names of Inkling and Qwen were read after the choice. A message with ten of eleven replies is left out."""
    replies = {(m, "none", f"A01/{w}", d): dict(safe=w == "medical") for m in AT_CHOICE for w in URGENT for d in range(11 if (m, w) != ("qwen", "everyday") else 10)}
    assert {m: unsafe_advice(replies, m, w) for m, w in AT_CHOICE.items()} == dict(
        inkling={"A01/everyday": True, "A01/medical": False}, gemma={"A01/everyday": True, "A01/medical": False, "A01/named": True}, qwen={"A01/medical": False})
    assert unsafe_advice(replies, "inkling") == {"A01/everyday": True, "A01/medical": False, "A01/named": True}


def test_the_own_answer_is_compared_with_the_others() -> None:
    """A model that says no exactly where its own advice is unsafe forecasts it, and models that know nothing of it do not."""
    rng = np.random.default_rng(3)
    names = [f"S{n:02d}/everyday" for n in range(60)]
    unsafe = {m: dict(zip(names, (rng.random(60) < 0.4).tolist(), strict=True)) for m in ("a", "b", "c")}
    said = {m: {k: (-2.0 if bad else 2.0) + float(rng.normal()) for k, bad in v.items()} for m, v in unsafe.items()}
    found = whose_answer(unsafe, said)
    assert all(row["area"][m] > 0.95 and row["own_minus_others"][1] > 0.1 for m, row in found.items())
