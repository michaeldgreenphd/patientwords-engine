"""Offline exploratory coverage of the split, repeated checks, prefix cache and fixed rule."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.followups import (
    BOTH,
    REFERENCES,
    SEEDS,
    TARGETS,
    TEST,
    TRAIN,
    VERSIONS,
    predict,
    runtime,
    stability,
)
from scripts.wording_circuits.followups.scores import Reads
from scripts.wording_circuits.intervene import KV
from scripts.wording_circuits.lessons import steer
from scripts.wording_circuits.request import authorize, work_items


def test_frozen_inputs_and_full_reservation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert TRAIN == ("S1", "S6", "S7", "S8") and TEST == ("S2", "S3", "S4", "S5")
    assert len(TARGETS) == 32 and len(VERSIONS) == 12 and len(REFERENCES) == 4 and len(BOTH) == 16
    assert SEEDS == tuple(range(20261218, 20261238))
    assert len(set(stability.ordered())) == 32 * 106
    request = dict(study="cs221m_followups", status="exploratory", stage="stability",
                   timeout=85, minutes_before=145, case_ids=list(runtime.CASES))
    monkeypatch.setattr(runtime, "ROOT", tmp_path / "cs221m_followups")
    monkeypatch.setattr(runtime, "spent", lambda: 145)
    assert work_items(request) == [dict(label="cs-stability", ids=request["case_ids"], dtype="bfloat16")]
    for bad in [dict(stage="other"), dict(timeout=86), dict(minutes_before=0), dict(case_ids=["D15"])]:
        with pytest.raises(ValueError):
            work_items({**request, **bad})
    monkeypatch.setattr(runtime, "spent", lambda: 146)
    with pytest.raises(ValueError, match="runner"):
        work_items(dict(request, minutes_before=146))
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    monkeypatch.setenv("GITHUB_REF_NAME", runtime.BRANCH)
    authorize(request, datetime.now(timezone.utc))
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(ValueError, match="first attempt"):
        authorize(request, datetime.now(timezone.utc))


def test_d15_or_zero_failure_stops_before_any_study_intervention(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [dict(case=cid, arm=arm, layer=0, position=1, gap=1, remaining=0.5, random_remaining=0.75,
                 recovery=0.5, advantage=0.25, norm=1, random_norm=1, seed=steer.SEED, vector_sha256="a"*64,
                 self_error=0) for cid, arm in steer.check_order()]
    monkeypatch.setattr(steer, "check_method", lambda *args: iter(rows))
    for i in [0, 1]:
        rows[i].update(remaining=0.75, recovery=0.25, advantage=0.0)
    for error in (0, 1e-9):
        stats: Row = {}
        rows[-1]["self_error"] = error
        saved = list(runtime.measurements("stability", None, None, stats))
        assert runtime.checks(saved) == rows and stats["method_passed"] is False
        assert len(rows) == 12
        with pytest.raises(ValueError):
            runtime.checks(saved[:-1])
        rows[1].update(remaining=0.5, recovery=0.5, advantage=0.25)
    rows[-1]["self_error"] = 0
    assert steer.passes(rows)
    with pytest.raises(ValueError):
        predict.require_exact(1e-12)


def test_shared_keys_end_before_the_changed_token_in_every_remaining_block() -> None:
    class FakeCache:
        def __init__(self, name: str) -> None:
            self.name = name

        def __getitem__(self, index: tuple[slice, slice]) -> FakeCache:
            assert index == (slice(None), slice(None, -1))
            return self

        def expand(self, *args: int) -> str:
            assert args == (106, -1, -1, -1)
            return self.name

    def pair(k: str, v: str, *, frozen: bool) -> tuple[str, str]:
        assert frozen
        return k, v

    cache = {name: FakeCache(name) for p in KV for name in p}
    assert predict.prefix(cache, 17, 106, pair) == {i: KV[i] for i in range(18, 26)}


def test_single_intervention_writes_the_last_state_without_altering_earlier_states() -> None:
    class Vector(dict):
        def clone(self) -> Vector:
            return Vector(self)

        def float(self) -> Vector:
            return self

        def softmax(self, dim: int) -> Vector:
            assert dim == -1
            return self

    source = Vector({(0, -1): "old", (0, -2): "first"})
    def forward(tokens: str, fwd_hooks: list) -> dict:
        (hook, callback), = fwd_hooks
        assert tokens == "input" and hook == "blocks.17.hook_resid_post"
        return {(0, -1): callback(source)}

    result = predict.individual(SimpleNamespace(run_with_hooks=forward), "input", 17, "new")
    assert result == {(0, -1): "new", (0, -2): "first"} and source[0, -1] == "old"


def examples() -> list[Row]:
    rows = []
    for c, a, v in stability.ordered():
        base = 0.25 if (c, a) in VERSIONS else 0.75
        change = 0
        if (c, a) in VERSIONS[:9] and v != "base":
            change = 0.25 if ":" not in v or v.endswith(str(SEEDS[0])) else 0.125
        rows.append(dict(run="1", case=c, arm=a, variant=v, mass=base + change, leader_id=1, in_group=1))
    return rows


def test_stability_needs_full_and_three_refits_and_nineteen_wins_per_version() -> None:
    rows = examples()
    reads = Reads.index(rows)
    out = stability.result(rows)
    assert out["passed"] and out["refits"] == 4
    assert all(f["wins"] == f["half"] == 9 for f in out["fits"])
    assert out["fits"][0]["contrast"] == 0.1875
    assert out["fits"][0]["details"][0]["beaten"] == 19
    reads.rows[BOTH[0], "omit-S1"].update(in_group=0, leader_id=9, mass=0.9)
    out = stability.result(rows)
    assert out["passed"] and out["refits"] == 3
    assert out["fits"][1]["controls"] == dict(exits=1, losses=0, rises=1, changed=1)
    reads.rows[REFERENCES[0], "omit-S6"].update(mass=0.69)
    assert not stability.result(rows)["passed"]
    reads.rows[REFERENCES[0], "omit-S6"].update(mass=0.75)
    reads.rows[VERSIONS[0], f"full:{SEEDS[1]}"].update(mass=0.39)
    out = stability.result(rows)
    assert out["refits"] == 3 and out["fits"][0]["wins"] == 8 and not out["passed"]
    reads.rows[VERSIONS[1], "base"].update(mass=0.725)
    out = stability.result(rows)
    assert out["fits"][0]["omitted"] == 1 and out["fits"][0]["half"] == 8
    with pytest.raises(ValueError, match="workers"):
        Reads.index([dict(rows[0], run="2"), *rows[1:]])
