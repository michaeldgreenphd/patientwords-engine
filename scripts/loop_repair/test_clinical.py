"""Invariants of exploratory selection, position mapping and matched directions."""

import pytest

from .bank import unpack
from .clinical import anchors, candidates, donors, readout_plan, scenario, span, sweep_plan, wrap
from .replies import panel


def test_shared_sentence_end_and_token_alignment() -> None:
    b = unpack()
    spec = donors()
    cases = {k: scenario(b, k) for k in panel()["pairs"] if candidates(b, k, spec)}
    assert len(cases) >= 70
    view = readout_plan(cases)
    assert len(view["links"]) == len(cases)*4 > len(view["items"])
    for case in cases.values():
        for version in [case["raw"], case["questions"], wrap(case["questions"])]:
            assert len(set(version["prompts"])) == 4
            for text, (a, z) in zip(version["prompts"], version["spans"], strict=True):
                assert text[z-1].isalnum()
                assert span(text, text[a:z]) == [a, z]
    with pytest.raises(ValueError):
        span("A B A", "A")
    with pytest.raises(ValueError):
        span("AAA", "A")
    with pytest.raises(ValueError):
        span("A ! B", "!")


def test_every_setting_and_separate_bank_and_continuations() -> None:
    bank = unpack()
    cases = {k: scenario(bank, k) for k in anchors(bank)}
    plan = sweep_plan(cases, [8, 11, 11])
    assert len(cases) == 3 and sum(c["extension"] for c in cases.values()) == 2
    assert plan["layers"] == [8, 11]
    rows = []
    for g in plan["groups"].values():
        assert 1 <= len(g["tasks"]) <= 16
        assert len({s.startswith("bank.") for k, s in g["tasks"]}) == 1
        rows.extend((k, s, g["space"]) for k, s in g["tasks"])
    assert len(set(rows)) == len(rows) == 5*(12+24+2*96)
    assert sum(x[1].endswith(".reverse") for x in rows) == len(rows)//2
