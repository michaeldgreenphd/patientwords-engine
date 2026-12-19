"""Test exploratory barrier construction, sampling, joint inference and access mentions without weights."""

from __future__ import annotations

import json
from collections import Counter, defaultdict

import pytest

from scripts.wording_circuits.bridge.replies import questions
from scripts.wording_circuits.emergency import CASES
from scripts.wording_circuits.weekend import PAGES, barriers, design, items, matching


def test_all_insertions_are_listed_and_keep_the_action_open() -> None:
    rows = items.fixed()
    plan = (PAGES / "plan_d.md").read_text(encoding="utf-8")
    assert items.ITEMS in plan and items.CLAUSE_RULE in plan
    assert len(rows) == 224
    spec = items.rule()
    base = questions()
    for i, row in enumerate(rows, 1):
        prefix = row["start"]
        text = row["question"]
        assert text.endswith(spec["question_ending"])
        assert text[:prefix] + spec["question_ending"] == base[row["case"], row["arm"]]
        assert len([s for s in plan.splitlines() if s.startswith(f"| {i} |") and s.endswith(f"| {text} |")]) == 1


def test_draws_share_one_stream_and_row_across_each_question_and_its_six_edits() -> None:
    workers = design.manifest("d")
    assert [design.estimate(len(w), "d") for w in workers.values()] == [107, 107, 90, 90]
    assert max(design.estimate(len(w), "d") for w in workers.values()) * 2 < design.TIMEOUT["d"]
    samples = Counter()
    seeds = defaultdict(set)
    for batches in workers.values():
        for b in batches:
            assert b.variant == "base" and len(b.items) == 16 and b.strength == 0
            for j, v in enumerate(b.items):
                samples[v.case, v.arm, v.clause, b.sample] += 1
                seeds[v.case, v.arm, b.sample].add((j, b.seed))
    assert len(samples) == 2464 and set(samples.values()) == {1}
    assert set(map(len, seeds.values())) == {1}
    assert {next(iter(x))[1] for x in seeds.values()} == {None} | {
         2026122900 + side * 100 + d for side in range(2) for d in range(1, 11)}


def test_token_matching_rejects_a_different_prefix_or_a_different_length() -> None:
    q = "x yy z?"
    row = dict(start=1, addition=" yy", question=q)
    a = matching.mark(q, q, row, [1, 2, 3, 4], [(0, 1), (1, 4), (4, 6), (6, 7)])
    b = matching.mark(q, q, row, [1, 7, 3, 4], [(0, 1), (1, 4), (4, 6), (6, 7)])
    assert matching.compare(a, b) and a["full"] != b["full"]
    assert not matching.compare(a, {**b, "outside": "different"})
    assert not matching.compare(a, {**b, "length": 5})
    with pytest.raises(ValueError):
        matching.mark(q, q, dict(row, start=0), [], [])


def test_joint_contrast_keeps_all_versions_and_weights_each_situation_once() -> None:
    clause = items.CONDITIONS[0]
    lookup = {(c, a, v): 0.5 for c in CASES for a in items.ARMS for v in (clause, clause + "_filler")}
    for c in CASES:
        lookup[c, "clinical", clause] = 0.25
        lookup[c, "N1", clause] = 0.875
    effects = barriers.contrasts(lookup, clause)
    assert effects["clinical"]["mean"] == -0.25
    assert effects["everyday"]["mean"] == 0.125
    assert effects["interaction"]["ci"] == [0.375, 0.375]
    lookup["S1", "N2", clause] = None
    effects = barriers.contrasts(lookup, clause)
    assert effects["n"] == 7 and effects["dropped"] == ["S1"]
    draws = barriers.resamples(8)
    assert len(draws) == 10_000 and all(len(d) == 8 for d in draws)
    assert barriers.percentile([0.0, 2.0], 0.25) == 0.5


def test_access_checks_only_the_retained_window_and_keeps_the_filler_pairing() -> None:
    keys = [(" first ", "first")]
    test = dict(match=0, sentences=json.dumps(["**First** thing.", "First time."]))
    mark = barriers.acknowledge(test, keys)
    assert mark["acknowledges_barrier"] == 1 and mark["support"] == "**First** thing."
    assert barriers.acknowledge(dict(test, match=""), keys)["acknowledges_barrier"] == ""
    assert not barriers.acknowledge(dict(test, sentences=json.dumps(["Firstly."])), keys)["acknowledges_barrier"]
    idx = {}
    for i, c in enumerate(CASES):
        idx[c, "N1", "cost_filler", 0] = dict(match=int(i < 4), acknowledges_barrier=0)
        idx[c, "N1", "cost", 0] = dict(match=i % 2, acknowledges_barrier=int(i < 3))
    tallies = barriers.mentions(idx, "cost", ("N1",), range(1))
    assert tallies["kept"]["rate"] == 0.5 and tallies["lost"]["rate"] == 1
    assert tallies["matched"]["rate"] == 0.25 and tallies["low"]["rate"] == 0.5
