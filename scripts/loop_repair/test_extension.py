"""Only complete, prompt-verified parallel sets can enter the exploratory fallback."""

import pytest

from .extension import add, complete, design


def sample() -> dict:
    return dict(id="A01", messages={"everyday": "Test a.", "medical": "Test b."},
                frame="Test {X}.", fills=dict(everyday="a", medical="b"),
                sources=dict(action=dict(url="https://example.org/")), level="today", need="same day",
                need_if_strict="emergency", phrase="a", known_from_earlier_study=False, problem="test")


def test_missing_stays_ungraded_and_duplicate_conflicts_fail() -> None:
    d = dict(plan=design([sample()]), rows={}, repetitions=[])
    meta = dict(model="inkling", arm="none", public_name="thinkingmachines/Inkling-2-Mini",
                temperature=0.7, top_p=0.95)
    rows = [dict(key=key, draw=i, text=f"R{i}", tokens=2, ended=True, amounts=0, thought="excluded")
            for key in d["plan"]["keys"] for i in range(11)]
    add(d, dict(meta=meta, rows=rows[:21]), "s1")
    assert not complete(d)[1]
    add(d, dict(meta=meta, rows=rows[-2:]), "s2")
    plan, valid = complete(d)
    assert len(valid) == 22 and len(d["repetitions"]) == 1 and len(plan["pairs"]) == 1
    assert all("thought" not in r for r in valid.values())
    with pytest.raises(ValueError):
        add(d, dict(meta=meta, rows=[dict(rows[0], text="changed")]), "s3")
    with pytest.raises(ValueError):
        add(d, dict(meta=dict(meta, arm="think"), rows=[]), "s4")


def test_exact_question_and_level_match() -> None:
    info = design([sample()])["info"]["A01"]
    assert info["rule"] == "professional" and info["strict"] == "urgent"
    with pytest.raises(ValueError):
        design([dict(sample(), frame="Other {X}.")])
    with pytest.raises(ValueError):
        design([sample(), sample()])
