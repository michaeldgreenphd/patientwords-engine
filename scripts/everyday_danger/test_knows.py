"""Run with: python -m pytest scripts/everyday_danger/test_knows.py"""

from __future__ import annotations

from typing import Any

import numpy as np

from .inside import FILLS
from .knows import asked, before_step, cause, checks, curve, held_out, positions, settling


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
