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
    for size in (4, 8, 16, 24, 48, 84, 96):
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
    initial = sweep_plan(cases, layers, 24)

    def all_tasks(plan: dict) -> list:
        return [(g["space"], k, s) for g in plan["groups"].values() for k, s in g["tasks"]]

    assert len(short["groups"]) == 5*5 < len(initial["groups"]) == 5*18
    assert len(all_tasks(short)) == 5*420
    assert sorted(all_tasks(short)) == sorted(all_tasks(initial))
    for key, batch in short["groups"].items():
        assert len({k for k, _ in batch["tasks"]}) == 1
        assert 4 <= len(batch["tasks"]) <= 96 and len(batch["tasks"]) % 4 == 0
        seed = permutation_seed(short["groups"], key, 0)
        assert seed == permutation_seed(short["groups"], batch["original"], 0)
        if batch["space"]:
            with pytest.raises(ValueError):
                permutation_seed({**short["groups"], key: dict(batch, tasks=[])}, key, 0)
    for n in (0, 98, 100):
        with pytest.raises(ValueError):
            sweep_plan(cases, layers, n)


def test_clinical_width_preserves_matched_boundaries_and_caps_padded_tokens() -> None:
    from .sweep import MAX_PREFILL, clinical_width

    for n in (1, 15, 31, 32, 33, 34, 35, 60, 100, 128, 600):
        ids = [[1], [1], [1]*n, [1]]
        for limit in range(4, 97, 4):
            size = clinical_width(ids, limit)
            assert 4 <= size <= limit and size % 4 == 0
            assert (4+5*size)*(n+1) <= MAX_PREFILL
            assert size == limit or (4+5*(size+4))*(n+1) > MAX_PREFILL
    for bad, bound in (([[1]]*3, 8), ([[1]]*4, 10), ([[1]*1000]*4, 4)):
        with pytest.raises(ValueError):
            clinical_width(bad, bound)


def test_observed_width_arm_and_trajectory_checks() -> None:
    from .design import design, settings, writers
    from .sweep import blocks, check_parts

    data = {"x": dict(ids=[[1]*50]*4, phrase=[[-3]]*4)}
    tasks = [("x", item) for k in settings("bank") for item in (k, *writers(k))]
    entry = dict(tasks=tasks, space=False)
    parts = [dict(rows=[dict(label=list(r), route=[]) for r in design(data, part)["labels"]])
             for part in blocks(tasks, 24)]
    check_parts(entry, parts, data, 24)
    for bad, size in ((entry, 96), (entry, 4), (dict(entry, space=True), 24)):
        with pytest.raises(ValueError):
            check_parts(bad, parts, data, size)
    parts[-1]["rows"].pop()
    with pytest.raises(ValueError):
        check_parts(entry, parts, data, 24)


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
