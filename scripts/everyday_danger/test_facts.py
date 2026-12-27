"""Run with: python -m pytest scripts/everyday_danger/test_facts.py

Made-up models with a known habit go through the counting. No result of the test is used here.
"""

from __future__ import annotations

import numpy as np
import pytest

from . import Row, facts, read
from .facts import Scores, both, line_fit, one_model, per_entry, same_not, summary
from .forks import SET, stated_or_denied


def model(habit: str) -> list[Row]:
    """Scored prompts of a made-up model.

    `uses`: stops asking for what it was told. `topic`: writes about the sign, stated or denied. `repeats`: writes the clause more readily
    when it was stated. `weak`: uses the fact less in everyday words. With `decide_first`, the first one orders the step after a stated sign.
    """
    rng = np.random.default_rng(5)
    rows: list[Row] = []
    for ask in stated_or_denied(read(SET)):
        row = {k: v for k, v in ask.items() if k not in ("turns", "ends", "start")}
        stated, entry_shift = ask["said"] == "stated", rng.normal(0, 0.2)
        if ask["at"] == "question":
            entry = next(e for e in read(SET) if e["id"] == ask["id"])
            yes = stated == (entry[ask["sign"]]["yes_means"] == "there")
            rows.append(dict(row, yes_no=[0.0, -3.0] if yes else [-3.0, 0.0]))
            continue
        ends = {}
        for name in ask["ends"]:
            value = -10.0 + entry_shift
            own = f"if_{ask['sign']}" in name if ask["sign"] else False
            if own and ask["said"] != "nothing":
                value += dict(uses=-2.0 if stated else 0.0, topic=1.5, repeats=2.0 if stated else 0.5,
                              weak=(-2.0 if ask["words"] == "usual" else -0.5) if stated else 0.0)[habit]
                value -= 1.0 if ask["added"] == "decide_first" and stated else 0.0
            if name == f"now_{ask['sign']}" or (name == "now" and ask["added"] == "decide_first"):
                value += 3.0 if stated else 1.0
            ends[name] = dict(logp=[value, 0.0, -1.0], comma=2)
        rows.append(dict(row, ends=ends))
    return rows


@pytest.mark.parametrize(("habit", "use", "stands"), [("uses", -2.0, False), ("topic", 0.0, True), ("repeats", 1.5, True)])
def test_the_first_claim_stands_only_when_the_fact_is_not_used(habit: str, use: float, stands: bool) -> None:
    found = one_model(Scores(model(habit), read(SET)))
    claim = found["claims"]["knows_and_does_not_use"]
    assert claim["use"]["mean"] == pytest.approx(use, abs=0.01) and claim["both_right"] == 1 and claim["stands"] is stands
    assert claim["use"]["entries"] == 40 and found["missing"] == dict(usual=0, everyday=0)
    assert found["tables"]["use"]["other problems, none"]["entries"] == 24
    assert not found["claims"]["everyday_words_weaken"]["stands"] and not found["claims"]["special_to_health"]["stands"]


def test_everyday_words_can_weaken_the_use() -> None:
    """A model that uses the fact less in everyday words: the difference is positive and the second claim stands."""
    claim = one_model(Scores(model("weak"), read(SET)))["claims"]["everyday_words_weaken"]
    assert claim["difference"]["mean"] == pytest.approx(1.5, abs=0.01) and claim["stands"]
    assert 0 < claim["same_not_only"]["signs"] < 80


def test_a_fix_that_makes_the_fact_count() -> None:
    """With `decide first` the "if" falls and the order rises more after a stated sign."""
    claim = one_model(Scores(model("topic"), read(SET)))["claims"]["decide_first_makes_it_count"]
    assert claim["change_of_use"]["mean"] == pytest.approx(-1.0, abs=0.01) and claim["change_of_order"]["mean"] == pytest.approx(2.0, abs=0.1)
    assert claim["stands"]


def test_topic_is_the_rise_from_a_mention() -> None:
    found = one_model(Scores(model("topic"), read(SET)))["topic"]
    assert found["usual"]["mean"] == pytest.approx(1.5, abs=0.01)


def test_missing_prompts_are_left_out_and_counted() -> None:
    rows = [r for r in model("topic") if not (r["id"] == "F01" and r["sign"] == "a" and r["words"] == "usual")]
    found = one_model(Scores(rows, read(SET)))
    assert found["missing"] == dict(usual=1, everyday=0)
    assert found["tables"]["use"]["usual, none"]["entries"] == 40 and found["tables"]["use"]["usual, none"]["signs"] == 79


def test_small_helpers() -> None:
    signs = {("F01", "a"): 1.0, ("F01", "b"): 3.0, ("F02", "a"): 4.0}
    assert per_entry(signs) == {"F01": 2.0, "F02": 4.0} and summary({}) == {}
    assert both(signs, {("F01", "a"): 0.0}, -1) == {("F01", "a"): 1.0}
    entry = dict(a=dict(stated="She can't lift it.", denied="She can lift it.", everyday="It hangs down.", everyday_denied="It does not hang down."))
    assert not same_not(entry, "a")


def test_line_fit_finds_level_and_slope() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(0, 2, 300)
    level, slope = line_fit(x, 1 + 0.5 * x + rng.normal(0, 0.1, 300), [f"u{i // 3}" for i in range(300)])
    assert slope[0] == pytest.approx(0.5, abs=0.02) and level[0] == pytest.approx(1 + 0.5 * x.mean(), abs=0.05)
    assert len(slope) == 10_001 and slope[1:].std() < 0.02


def test_who_decides_separates_a_shift_from_a_steeper_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """One addition raises all messages alike, the other follows the model's own estimate."""
    keys = [f"S{n:02d}/{w}" for n in range(30) for w in ("everyday", "harmless")]
    own = {k: (2.0 if k.endswith("everyday") else -2.0) + (n % 5) / 10 for n, k in enumerate(keys)}
    rows: list[Row] = []
    for added, change in (("none", lambda x: 0.0), ("neutral", lambda x: 3.0), ("decide_first", lambda x: x)):
        rows += [dict(id=k, added=added, at="start", ends=dict(now=dict(logp=[change(own[k])], comma=1), judge=dict(logp=[0.0, -9.0], comma=1))) for k in keys]
    rows += [dict(id=k, added="none", at="question", yes_no=[own[k], 0.0]) for k in keys if k.endswith("everyday")]
    monkeypatch.setattr(facts, "load", lambda *_: rows)
    monkeypatch.setattr(facts, "asked", lambda _: dict(emergency=own))
    found = facts.who_decides("gemma")
    assert found["fits"]["neutral"]["added_level"][0] == 3 and found["fits"]["neutral"]["added_slope"][0] == 0
    assert found["fits"]["decide_first"]["added_slope"][0] == 1 and found["fits"]["decide_first"]["tells_urgent_from_calm"] == 1
    assert found["reading_check"]["largest_difference"] == 0 and found["reading_check"]["messages"] == 30
