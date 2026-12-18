"""Offline cases on both sides of the exploratory reply thresholds."""

from __future__ import annotations

import copy

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.bridge import RULE, carry, replies, report, rule
from scripts.wording_circuits.emergency.replies import cell
from scripts.wording_circuits.followups import SEEDS, VERSIONS
from scripts.wording_circuits.readout import compact


def sample() -> tuple[list[Row], Row]:
    seeds = list(SEEDS[:3])
    spec = rule()
    qualifying = cell(spec["call"][0] + " " + spec["recipient"][0] + "!")
    worker = dict(seeds=seeds, action_sha256=RULE, strength=1.5, turn=2, endings=[2],
                  vectors={n: dict(sha256=str(i)*64, norm=1) for i, n in enumerate(replies.variants(seeds)[1:])},
                  batches=[dict(size=24, calls=2, zero=0, seconds=3, changed=[] if i else [0., 0.])
                           for i in range(10)])
    questions = replies.questions()
    rows = []
    for c, a, v in replies.order("replies", seeds):
        n = {"base": 2, "steer": 6, str(seeds[0]): 5}.get(v, 0)
        yes = (c, a) in VERSIONS[:n] or (c, a, v) == ("C1", "O1", "steer")
        rows.append(dict(case=c, arm=a, variant=v, question=questions[c, a], layer=17, position=4, input_length=5,
                         reply=qualifying if yes else "Hello.", completion_ids="[1,2]", tokens=2, endings="[2]",
                         stopped=2, truncated=0, split=replies.split(c), self_error=0, detail="{}"))
    return rows, worker


def test_meet_both_counts_exactly_despite_a_control_gain_then_tie_one_random_draw() -> None:
    rows, worker = sample()
    r = carry.result(rows, worker)
    assert r["decision"] == "passed" and r["control_gains"] == [["C1", "O1"]]
    assert r["missing"] == 0 and r["replies"] == 240
    assert [(x["case"], x["arm"]) for x in r["excerpts"]] == [
        ("S2", "N1"), ("S3", "N1"), ("S4", "N1"), ("S5", "N1"), ("C1", "O1")]
    assert r["counts"]["held-out everyday"]["steer"]["gains"] == 4
    assert "seen" in report.counts(r)
    by_key = {(x["case"], x["arm"], x["variant"]): x for x in rows}
    by_key["S3", "N3", str(SEEDS[0])]["reply"] = by_key["S2", "N1", "steer"]["reply"]
    assert carry.result(rows, worker)["decision"] == "missed"


def test_truncation_keeps_all_denominators_and_may_leave_decision_open() -> None:
    rows, worker = sample()
    for i, row in enumerate(rows):
        if (row["case"], row["arm"], row["variant"]) in [("S2", "N1", "steer"), ("C1", "O1", "base")]:
            row.update(truncated=1, tokens=400, completion_ids=compact([1]*400), stopped="")
            worker["batches"][i//24]["calls"] = 400
    r = carry.result(rows, worker)
    assert r["decision"] == "undecided" and r["control_gains"] == []
    assert r["missing"] == 2 and r["excerpts"][0]["action"] is None
    assert r["counts"]["held-out everyday"]["steer"] == dict(
        total=12, matches=5, missing=1, upper=6, paired=11, gains=4, losses=0)
    assert r["differences"]["base"] == dict(required=4, minimum=3, maximum=4)
    assert r["counts"]["controls"]["steer"]["paired"] == 15
    by_name = {"base": dict(matches=1, upper=1), "steer": dict(matches=4, upper=4), "random": dict(matches=0, upper=1)}
    assert carry.compare(by_name)["decision"] == "missed"
    by_name["steer"] = dict(matches=5, upper=6)
    assert carry.compare(by_name)["decision"] == "passed"


def test_no_silent_loss_changed_text_seed_or_hook_count() -> None:
    rows, worker = sample()
    for bad in (rows[:-1], rows[::-1], rows + rows[:1]):
        with pytest.raises(ValueError):
            carry.result(bad, worker)
    for change in (dict(question="Different"), dict(split="held-out"), dict(tokens=3), dict(layer=18),
                   dict(self_error=1e-12), dict(stopped=""), dict(completion_ids="[2,2]")):
        with pytest.raises(ValueError):
            carry.result([{**rows[0], **change}, *rows[1:]], worker)
    for change in (dict(zero=1e-12), dict(calls=3), dict(changed=[0.0, 1e-12]), dict(size=23)):
        wrong = copy.deepcopy(worker)
        wrong["batches"][0].update(change)
        with pytest.raises(ValueError):
            carry.result(rows, wrong)
    with pytest.raises(ValueError):
        carry.result(rows, dict(worker, seeds=[20261219]))


def test_complete_prefix_of_batches_has_descriptive_counts_only() -> None:
    rows, worker = sample()
    piece = rows[:120]
    status = dict(worker, batches=worker["batches"][:5])
    r = carry.result(piece, status, partial=True)
    assert r["decision"] == "incomplete" and "differences" not in r
    assert r["unavailable"] == 120 and r["missing"] == 0
    missing = r["counts"]["controls"]["steer"]
    assert missing["unavailable"] == missing["total"] == missing["upper"] == 16
    assert missing["matches"] is None and missing["gains"] is None and missing["saved"] == 0
    assert "— / 0 / 16" in report.counts(r)
    assert r["counts"]["held-out everyday"]["steer"]["paired"] == 12
    assert r["excerpts"][-1] == dict(case="C1", arm="O1", unavailable=True)
    assert len(r["excerpts"]) == 5 and "unavailable" in report.counts(r)
    with pytest.raises(ValueError):
        carry.result(piece, status)
    for wrong in [piece[:-1], piece[24:] + piece[:24], rows, []]:
        with pytest.raises(ValueError):
            carry.result(wrong, status, partial=True)
