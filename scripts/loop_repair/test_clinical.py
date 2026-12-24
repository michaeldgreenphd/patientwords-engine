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
    plan = sweep_plan(cases, [8, 11, 11], 16)
    assert len(cases) == 3 and sum(c["extension"] for c in cases.values()) == 2
    assert plan["layers"] == [8, 11]
    rows = []
    for g in plan["groups"].values():
        assert 1 <= len(g["tasks"]) <= 16
        assert len({s.startswith("bank.") for k, s in g["tasks"]}) == 1
        rows.extend((k, s, g["space"]) for k, s in g["tasks"])
    assert len(set(rows)) == len(rows) == 5*(12+24+2*96)
    assert sum(x[1].endswith(".reverse") for x in rows) == len(rows)//2


def test_pass_exits_share_exact_inputs_with_the_matching_read() -> None:
    from .design import settings, writers

    bank = unpack()
    key = anchors(bank)[0]
    cases = {key: scenario(bank, key)}
    wanted = settings("bank") + settings("flanks") + settings("middle", 8) + settings("middle", 17)
    for size in (4, 8, 16, 24):
        plan = sweep_plan(cases, [8, 17], size)
        for extra in (False, True):
            ordered = []
            for g in plan["groups"].values():
                if g["space"] != extra:
                    continue
                batch = [s for k, s in g["tasks"]]
                ordered.extend(batch)
                for i, s in enumerate(batch):
                    if s.startswith("bank."):
                        assert i % 4 == 0 and batch[i+1:i+4] == writers(s)
            assert sorted(ordered) == sorted(wanted)
    with pytest.raises(ValueError):
        sweep_plan(cases, [17], 10)


def test_same_comparisons_with_fewer_separate_calls() -> None:
    from .sweep import permutation_seed

    bank = unpack()
    cases = {k: scenario(bank, k) for k in anchors(bank)}
    layers = [8, 11, 14, 17]
    short = sweep_plan(cases, layers)
    initial = sweep_plan(cases, layers, 16)

    def all_tasks(plan: dict) -> list:
        return [(g["space"], k, s) for g in plan["groups"].values() for k, s in g["tasks"]]

    assert len(short["groups"]) == 5*18 < len(initial["groups"])
    assert len(all_tasks(short)) == 5*420
    assert sorted(all_tasks(short)) == sorted(all_tasks(initial))
    for key, batch in short["groups"].items():
        assert len({k for k, _ in batch["tasks"]}) == 1
        assert 4 <= len(batch["tasks"]) <= 24 and len(batch["tasks"]) % 4 == 0
        seed = permutation_seed(short["groups"], key, 0)
        assert seed == permutation_seed(short["groups"], batch["original"], 0)
        if batch["space"]:
            with pytest.raises(ValueError):
                permutation_seed({**short["groups"], key: dict(batch, tasks=[])}, key, 0)
    for n in (0, 28):
        with pytest.raises(ValueError):
            sweep_plan(cases, layers, n)


def test_all_harmless_expressions_are_present_before_copy() -> None:
    import re

    from . import DATA, read
    from .benign import attach, configs, examples

    b = unpack()
    initial = read(DATA / "harmless.json")["messages"]
    for key, (_, _, phrase) in configs()["groups"].items():
        records = examples(key)
        assert len(records) >= 20
        matching = {s for s in initial if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", s, re.IGNORECASE)}
        assert matching <= {v["text"] for v in records.values()}
        for r in records.values():
            assert r["text"][slice(*r["span"])] == r["phrase"]
    c = scenario(b, anchors(b)[0])
    key = c["term"]
    uses = list(examples(key).values())
    assert len(uses) >= 20
    for msg in uses:
        row = attach(msg, c)
        assert row["prompts"][1] == msg["text"]
        for i in (0, 2, 3):
            assert row["prompts"][i] == c["questions"]["prompts"][i]
