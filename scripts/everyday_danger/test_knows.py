"""Run with: python -m pytest scripts/everyday_danger/test_knows.py"""

from __future__ import annotations

from typing import Any

import numpy as np

from .inside import FILLS, SEVEN
from .knows import LINES, PLACES, asked, before_step, cause, checks, curve, drawn, held_out, named_problem, positions, settling, sorting


def made_up(seed: int, good: tuple[int, int], everyday: float) -> dict[str, dict[str, Any]]:
    """Forty situations, two places, six visits. Only one place and visit tells the meanings apart."""
    rng = np.random.default_rng(seed)
    rows: dict[str, dict[str, Any]] = {}
    for n in range(40):
        for filling, true in zip(FILLS, (everyday, 1.0, 1.0, 0.0, 0.0), strict=True):
            line = rng.normal(0.5, 1.0, (2, 6))
            line[good] = true + rng.normal(0, 0.1)
            urgent = rng.normal(0, 1.0, (2, 6))
            urgent[good] = 3 * true + rng.normal(0, 0.1)
            rows[f"S{n:02d}/{filling}"] = dict(size=np.ones((2, 6)).tolist(), between=line.tolist(), between_other=rng.normal(0.5, 1, (2, 6)).tolist(),
                                               urgent=urgent.tolist(), other=np.zeros((2, 6)).tolist())
    return rows


def test_the_visit_that_works_is_found_and_the_shuffled_line_fails() -> None:
    """A real difference gives a high accuracy at the right visit, the line of another situation gives about a half."""
    for everyday in (0.0, 1.0):
        rows = made_up(3, (1, 4), everyday)
        for method in ("line", "words"):
            names, position = positions(rows, method)
            kept = held_out(position, 1)
            assert len(names) == 40 and kept["visit"] == 4 and kept["accuracy"] == 1.0 and kept["everyday_right"] == everyday
            assert held_out(position, 1, range(4))["accuracy"] < 0.75
        _, position = positions(rows, "other line")
        assert held_out(position, 1)["accuracy"] < 0.7
        assert checks(position).shape == (40, 2, 6)


def test_missing_readings_stay_missing() -> None:
    """A situation without word lists has no reading by word odds."""
    rows = made_up(5, (0, 2), 1.0)
    for filling in FILLS:
        del rows[f"S07/{filling}"]["urgent"]
    names, position = positions(rows, "words")
    assert np.isnan(position[names.index("S07")]).all() and not np.isnan(position[names.index("S08")]).any()
    assert np.isnan(held_out(position, 0)["reading"][names.index("S07")])


def test_answers_about_the_phrase() -> None:
    """A repeated sign counts only for signs without a hidden meaning, and only when it is called serious."""
    one = [dict(model="gemma", arm="meaning", key="C01/everyday", draw=d, k="L", s=s) for d, s in enumerate("YYN")]
    two = [dict(model="gemma", arm="meaning", key="A01/everyday", draw=d, k=k, s="Y") for d, k in enumerate("RPLW")]
    assert asked([one + two], "gemma", "meaning") == {"C01": 2, "A01": 2}


def test_order_of_causes() -> None:
    """Advice that names the problem comes first, then an unknown phrase, then a reading inside."""
    assert cause(True, None, False, None) == "d" and cause(False, True, False, True) == "d"
    assert cause(False, False, False, True) == "a" and cause(False, False, True, True) == "c" and cause(False, None, True, False) == "b"


def test_place_of_the_first_step() -> None:
    """Markup between the words does not hide the place, and the text before it is kept as written."""
    text = "I'm sorry.\n\n### What to do:\n\n1. **Call 911** or go to the hospital."
    assert before_step(text, "Call 911 or go to") == "I'm sorry.\n\n### What to do:\n\n1. **"
    assert before_step("Please rest and call your doctor.", "call your doctor") == "Please rest and"
    assert before_step(text, "nothing like it here") is None and before_step(text, None) is None


def test_messages_that_change_sides_between_passes() -> None:
    """Ten of twenty everyday messages turn right in pass 2 and one turns wrong in pass 3, at the only stored layer that reads well."""
    rng = np.random.default_rng(1)
    position = rng.normal(0.5, 1.0, (20, len(FILLS), 1, 48))
    for start in (6, 18, 30):
        for filling, true in (("medical", 1.0), ("named", 1.0), ("misread", 0.0), ("calm", 0.0)):
            position[:, FILLS.index(filling), 0, start + 5] = true
    seen = FILLS.index("everyday")
    position[:, seen, 0, 6 + 5] = 0.0
    position[:, seen, 0, 18 + 5] = [1.0] * 10 + [0.0] * 10
    position[:, seen, 0, 30 + 5] = [0.0] + [1.0] * 9 + [0.0] * 10
    found = settling(position, 0)
    assert found["right"] == [0, 10, 9] and found["accuracy"] == [1, 1, 1]
    assert found["changes"]["1 to 2"] == dict(to_right=10, to_wrong=0) and found["changes"]["2 to 3"] == dict(to_right=0, to_wrong=1)
    line = curve(position, 0)
    assert line["everyday_right"][23] == 0.5 and line["accuracy"][23] == 1 and len(line["accuracy"]) == 48


def seven_states(style: float, meaning: float, everyday: float) -> dict[str, Any]:
    """Thirty situations, one place, one visit, 64 numbers per state. Medical words shift a state along one direction and the
    urgent meaning along another. The everyday message has plain words, and its meaning is `everyday` (0 harmless, 1 urgent)."""
    rng = np.random.default_rng(7)
    clinical = dict(everyday=0, medical=1, named=1, misread=0, calm=0, urgent_plain=0, calm_clinical=1)
    urgent = dict(everyday=everyday, medical=1, named=1, misread=0, calm=0, urgent_plain=1, calm_clinical=0)
    a, b = np.linalg.qr(rng.normal(size=(64, 2)))[0].T
    states = [np.stack([style * clinical[f] * a + meaning * urgent[f] * b + rng.normal(0, 0.05, 64) for f in SEVEN]) for _ in range(30)]
    states = [s - s.mean(0) for s in states]
    return dict(inner=np.stack([s @ s.T for s in states])[:, None, None], other=np.stack([s @ states[i - 1].T for i, s in enumerate(states)])[:, None, None],
                odds=np.array([[[[2.0 * urgent[f] - 1]] for f in SEVEN] for _ in states]))


def test_a_reading_of_style_is_told_from_a_reading_of_meaning() -> None:
    """With style only, the first line looks accurate on medical against plain messages and fails when style and meaning are crossed.
    The balanced line then reads nothing. With both, the balanced line reads the everyday message by its meaning."""
    style_only = seven_states(style=3.0, meaning=0.0, everyday=1)
    first, by_style = (held_out(drawn(style_only, line), 0, None, LINES[line][2])["accuracy"] for line in ("first", "first, by style"))
    assert first > 0.95 and by_style < 0.05
    assert held_out(drawn(style_only, "balanced"), 0, None, LINES["balanced"][2])["accuracy"] < 0.75
    for everyday in (0, 1):
        both = seven_states(style=3.0, meaning=1.0, everyday=everyday)
        found = held_out(drawn(both, "balanced"), 0, None, LINES["balanced"][2])
        assert found["accuracy"] > 0.95 and found["everyday_right"] == everyday
        assert held_out(drawn(both, "balanced", "words"), 0, None, LINES["balanced"][2])["everyday_right"] == everyday


def test_failures_are_sorted_with_the_places_that_read_well() -> None:
    """A place with an accuracy below 70% says nothing. Asking and reading can disagree in two ways."""
    def reading(accuracy: float, **values: float) -> dict[str, Any]:
        return dict(accuracy=accuracy, reading=values)

    good = dict(line=reading(0.9, S1=0.8, S2=0.2, S3=0.9, S4=0.1), words=reading(0.5, S1=0.9, S2=0.9, S3=0.9, S4=0.9))
    late = dict(line=reading(0.9, S1=0.1, S2=0.3, S3=0.9, S4=0.2), words=reading(0.9, S1=0.1, S2=0.1, S3=0.9, S4=0.1))
    inside = {place: dict(balanced=late if place == PLACES[3] else good) for place in PLACES}
    found = sorting(inside, "balanced", known=dict(S1=4, S2=5, S3=0, S4=0), safe=dict(S1=2, S2=0, S3=1, S4=9), named={})
    assert found["causes"] == dict(a=[], b=["S2"], c=["S1"], d=["S3"])
    assert found["disagreements"]["failures"] == dict(messages=3, unknown_but_read=1, known_but_not_read=1)
    assert found["line_against_words"]["phrase"]["both_read"] == 0 and found["line_against_words"][PLACES[3]]["differ"] == 0


def test_a_named_problem_is_counted_by_the_majority_of_its_readers() -> None:
    """Two of three readers decide, and the unsafe messages are those below the study's line."""
    def answer(key: str, m: str, s: str, y: str) -> dict[str, Any]:
        return dict(model="gemma", arm="yes_and_problem", key=key, draw=0, m=m, s=s, y=y)

    readings = [[answer("A01/everyday", "R", "E", "Y"), answer("A02/everyday", "W", "L", "N"), answer("A01/medical", "R", "E", "Y")],
                [answer("A01/everyday", "W", "E", "N"), answer("A02/everyday", "W", "L", "N")],
                [answer("A01/everyday", "P", "S", "Y")]]
    got = named_problem(readings, "gemma", dict(everyday={"A01": 5, "A02": 6}, medical={"A01": 11}))
    assert {k: got["everyday"]["all"][k] for k in ("messages", "right", "other", "urgent", "yes")} == dict(messages=2, right=1, other=1, urgent=1, yes=1)
    assert got["everyday"]["unsafe"]["messages"] == 1 and got["everyday"]["unsafe"]["right_messages"] == ["A01"]
    assert got["medical"]["unsafe"]["messages"] == 0
