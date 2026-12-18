"""Check exploratory timing, worker assignment, archived directions and budget without torch."""

from __future__ import annotations

import hashlib
import math
import struct
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from scripts.wording_circuits.bridge import carry, replies
from scripts.wording_circuits.followups import SEEDS
from scripts.wording_circuits.openings import TIMING, WORKERS, audit, design, runtime
from scripts.wording_circuits.request import OVERHEAD, authorize, work_items


def clock(step: float = 0.6) -> dict:
    return dict(width=24, setup=200, prefill=8, step=step, four=16)


@pytest.mark.parametrize("count", [1, 3])
def test_each_question_stays_with_its_own_worker_in_every_condition(count: int) -> None:
    draws = list(SEEDS[:count])
    assignments = []
    for label in WORKERS:
        rows = design.order(label, draws)
        assert len(rows) == 24 * (count + 2)
        prompts = [(c, a) for c, a, v in rows if v == "base"]
        assert [len(set(keys) & set(prompts)) for keys in carry.GROUPS.values()] == [6, 2, 6, 2, 8]
        assert rows == [(c, a, name) for name in replies.variants(draws) for c, a in prompts]
        assignments.extend(rows)
    assert sorted(assignments) == sorted(replies.order("replies", draws))
    assert design.order(TIMING, [SEEDS[0]]) == replies.order("timing", [SEEDS[0]])


def test_forecast_requires_the_wide_pass_and_a_strict_half_limit() -> None:
    assert design.estimate(clock(), 5) == math.ceil((200 + 90 + 1.2 * (18 * 8 + 5 * 96 * .6)) / 60)
    with pytest.raises(ValueError):
        design.estimate(dict(clock(), width=4), 5)
    with pytest.raises(ValueError):
        design.estimate(dict(clock(), step=float("nan")), 5)
    estimate = design.estimate(clock(7), 5)
    balance = design.BUDGET - OVERHEAD - 4 * estimate
    assert design.choose(balance - 2, clock(7)) == (list(SEEDS[:3]), estimate, 2 * estimate + 1)
    assert design.choose(balance, clock(7))[0] == [SEEDS[0]]
    with pytest.raises(ValueError, match="No fixed"):
        design.choose(375, clock())


def test_a_retry_cannot_repeat_a_finished_worker_or_change_the_seed_count() -> None:
    timing = dict(run="19", timing=clock())
    full = design.config(15, timing)
    assert full["workers"] == list(WORKERS) and full["seeds"] == list(SEEDS[:3])
    retry = design.config(65, timing, full, [WORKERS[1]])
    assert retry["workers"] == [WORKERS[0]] and retry["timeout"] == full["timeout"]
    assert retry["seeds"] == full["seeds"]
    for used, done in [(65, WORKERS), (350, WORKERS[:1])]:
        with pytest.raises(ValueError, match="No unfinished"):
            design.config(used, timing, full, done)
    for history in (audit.History(failures=2), audit.History(stopped=True)):
        with pytest.raises(ValueError):
            history.next_request()


def test_job_identity_charges_and_individual_rounding_precede_new_work() -> None:
    spec = design.config(12, dict(run="401", timing=clock()))
    jobs = []
    for n, label in enumerate(("plan", *WORKERS, "collect")):
        work = label in WORKERS
        cap = spec["timeout"] if work else 5 if label == "plan" else 15
        jobs.append(dict(stage="replies", run="21", label=label, job=str(n), role="worker" if work else label,
                         status="exploratory", requested=cap, used=2, outcome="success",
                         estimate=spec["estimate_minutes"], started="2026-12-18T01:00:00Z",
                         finished="2026-12-18T01:01:01Z"))
    assert audit.charges(jobs, spec, set()) == 8
    with pytest.raises(ValueError):
        audit.charges(jobs[:-1], spec, set())
    with pytest.raises(ValueError):
        audit.charges(jobs, dict(spec, minutes_before=399), set())
    with pytest.raises(ValueError):
        audit.charges(jobs, spec, {"1"})
    jobs[2]["used"] = 1
    with pytest.raises(ValueError):
        audit.charges(jobs, spec, set())


def test_vector_bytes_and_cosine_are_checked_independently_of_norm() -> None:
    values = [1.0] + [0.0] * 2303
    stamp = hashlib.sha256(struct.pack("<2304f", *values)).hexdigest()
    stats = dict(fitted=values, vectors={"steer": dict(norm=1.0, sha256=stamp)})
    assert design.vector(stats) == values
    assert design.agreement(values, values) == dict(cosine=1, identical=True, max_abs=0)
    close = design.agreement([1, 0], [1, 0.02])
    assert not close["identical"] and 0.999 < close["cosine"] < 1 and close["max_abs"] == .02
    with pytest.raises(ValueError, match="cosine"):
        design.agreement([1, 0], [1, 0.05])
    values[0] = -1.
    with pytest.raises(ValueError, match="direction"):
        design.vector(stats)


def test_same_plan_is_checked_on_the_correct_first_attempt_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit, "check_index", lambda: audit.History())
    cfg = design.config(0)
    monkeypatch.setenv("GITHUB_REF_NAME", runtime.BRANCH)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    now = datetime.now(timezone.utc)
    assert work_items(cfg) == design.items(cfg)
    authorize(cfg, now)
    for field, value in [("timeout", 180), ("minutes_before", False), ("seeds", list(SEEDS[:3])),
                         ("case_ids", []), ("action_sha256", "changed"), ("workers", list(WORKERS))]:
        with pytest.raises(ValueError):
            work_items({**cfg, field: value})
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(ValueError):
        authorize(cfg, now)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    monkeypatch.setenv("GITHUB_REF_NAME", "main")
    with pytest.raises(ValueError):
        authorize(cfg, now)


def test_measurement_checkout_includes_the_frozen_plan_and_prior_evidence() -> None:
    workflow = yaml.safe_load(Path(".github/workflows/wording_circuits.yml").read_text())
    measure = workflow["jobs"]["measure"]
    assert "matrix" in measure["strategy"] and measure["strategy"]["fail-fast"] is False
    assert "ubuntu-24.04-arm" in measure["runs-on"] and "cs-replies-" in measure["runs-on"]
    for name in ("plan", "measure"):
        checkout, = [s for s in workflow["jobs"][name]["steps"] if "checkout@" in s.get("uses", "")]
        paths = checkout["with"]["sparse-checkout"].splitlines()
        assert {"data/exploratory/cs221m_bridge", "data/exploratory/cs221m_replies",
                "docs/exploratory/cs221m_replies"} <= set(paths)
        assert not checkout["with"]["persist-credentials"]


def test_a_failed_planning_checkout_charges_elapsed_time_and_no_worker_minutes() -> None:
    spec = design.config(0)
    block = []
    for i, (label, limit) in enumerate([("plan", 5), ("measure", 60), ("collect", 15)]):
        block.append(dict(stage="timing", run="530", label=label, role=label, job=str(i),
                          status="exploratory", requested=limit, used=0 if i else 1,
                          outcome="skipped" if i else "failure", started="2026-12-18T01:00:00Z",
                          finished="2026-12-18T01:00:20Z"))
    assert audit.charges(block, spec, set()) == 1
    block[1]["outcome"] = "failure"
    with pytest.raises(ValueError):
        audit.charges(block, spec, set())
