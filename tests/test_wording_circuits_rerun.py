"""Verify the exploratory donor, matched insertion, attention and budget rules offline."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from test_wording_circuits_pipeline import FakeHookedModel, Vector, roundtrip

from scripts.wording_circuits import COUNT, DATA, cases
from scripts.wording_circuits import report as reports
from scripts.wording_circuits import request as jobs
from scripts.wording_circuits.collect import enough
from scripts.wording_circuits.hooks import discover
from scripts.wording_circuits.records import read_csv, validate
from scripts.wording_circuits.rerun import filler_list, rerun_case
from scripts.wording_circuits.rerun_report import NAME, render_rerun
from scripts.wording_circuits.transfer import (BARRIERS, ORDER, RERUN, Layout, alignment, blocked_effects, donor,
                                                effects, layer_counts, method_check, planned, shares)


def test_frozen_frames_and_original_results_retain_their_pre_rerun_checksums() -> None:
    expected = {
        "cases.json": "20543f06fdab44b86b70134fc12bfcd3f126ad15a9a8edfe3cce3ebef75ae5cc",
        "stage1.csv": "229c41f3c8a6b647e0c40999130845b88da911064cf5a9a1a4fe8c4f667e4b57",
        "stage2.csv": "4d50a3ae4ca364614bb47c4d2602cb478965cea45b47228b25de077ecaff85c3",
        "stage3.csv": "8d51950867d2246fd1ff49e0ef41aab0bd36e5875c1d3fc864213f2f87a36b20",
    }
    for path, digest in expected.items():
        assert hashlib.sha256((DATA / path).read_bytes()).hexdigest() == digest


def test_cyclic_donors_and_offset_overlap_exclude_both_endpoints() -> None:
    assert [donor(i) for i in range(1, 13)] == [*range(2, 13), 1]
    with pytest.raises(ValueError):
        donor(13)
    a, b, c, d = Layout(13, (4, 5, 6)), Layout(9, (2,)), Layout(8, (3, 4)), Layout(12, (1, 2))
    assert alignment("middle", a, (b, c, d)) == dict(dst=7, src_same=3, n_same=5,
                                                      src_clean=5, n_clean=2, src_corrupt=3, n_corrupt=5)
    assert alignment("term", a, (b, c, d))["dst"] == 6
    assert alignment("final", a, (b, c, d))["src_corrupt"] == 11
    with pytest.raises(ValueError, match="empty"):
        Layout(5, (2, 3)).interval("middle")


def test_opposite_contrast_signs_preserve_reversals_overshoots_and_exact_floor() -> None:
    assert effects("KL", .4, None, .2, .1, .2) == pytest.approx(dict(recovery=.5, specific=.25))
    assert effects("mass", -.1, .6, .48, .9, .7) == pytest.approx(dict(recovery=1.2, specific=-2))
    assert effects("mass", -.05, .6, .65, .1, .2) == pytest.approx(dict(recovery=-1, specific=2))
    assert effects("KL", .049, None, .2, .1, .2) == dict(recovery=None, specific=None)
    assert shares(.02, .3, [.1, .4, .8], 2) == pytest.approx(
        dict(filler_median=.4, barrier_share=5, insertion_share=-4, original_share=-2.5))
    assert shares(0, .3, [.1, .4, .8], 3)["barrier_share"] is None
    assert shares(.3, .3, [.1, .4], 2)["barrier_share"] is None
    assert blocked_effects(.2, .3, .8, .6, .75) == pytest.approx(
        dict(delta_barrier=.3, delta_filler=-.05, removed=1.5, filler_removed=-.25, difference=1.75))


def test_votes_are_separate_but_must_be_at_one_site_and_one_layer() -> None:
    rows = [dict(frame=i, layer=layer, site="term", recovery=.5 if i <= 9 else .49,
                 specific=.25 if i >= 4 else 0) for i in range(1, 13) for layer in range(10)]
    assert method_check(layer_counts(rows)) is True
    for r in rows:
        if r["layer"] < 9 and r["frame"] == 9:
            r["specific" if r["layer"] % 2 else "recovery"] = 0
    assert method_check(layer_counts(rows)) is False
    assert method_check(layer_counts(rows[1:])) is None
    assert layer_counts([r for r in rows if r["layer"] == 9])[0]["holds"]


class NamedHooks(FakeHookedModel):
    """Supply actual hook names to the same offline fake used in the first run."""

    def run_with_hooks(self, tokens: Vector, fwd_hooks: list, start_at_layer: int | None = None) -> Vector:
        def named(key: str, fn: Any) -> Any:
            def wrapper(state: Vector, hook: Any = None) -> Vector:
                return fn(state, hook=SimpleNamespace(name=key))
            return wrapper
        return super().run_with_hooks(tokens, [(k, named(k, fn)) for k, fn in fwd_hooks], start_at_layer)


@pytest.mark.parametrize("cid", ORDER)
def test_complete_fake_grid_recomputes_numbers_and_rejects_tampering(tmp_path: Path, cid: str) -> None:
    model = NamedHooks()
    bank = cases()
    raw = list(rerun_case(model, bank[cid], discover(model), {}))
    rows = roundtrip(tmp_path, RERUN, raw)
    assert len(rows) == COUNT * len(planned(cid)) == (372 if cid in BARRIERS else 792)
    assert enough("rerun", rows, dict(case_ids=[cid]))
    assert not enough("rerun", rows[:-1], dict(case_ids=[cid]))
    report, plots = render_rerun(rows, bank, "test")
    assert "exploratory" in report and "test" in report and len(plots) == 1
    if cid in BARRIERS:
        fixed, short = filler_list()
        assert [x["clause"] for x in json.loads(rows[0]["fillers"])] == [fixed[3], fixed[4], short]
        assert all(x["mass"] >= 0 for x in json.loads(rows[0]["fillers"]))
        assert "Paired difference" in report
        with pytest.raises(ValueError, match="mask"):
            validate(RERUN, [rows[0], dict(rows[1], mask_max=.001)])
        with pytest.raises(ValueError, match="barrier_share"):
            validate(RERUN, [dict(rows[0], barrier_share=123)])
    else:
        assert "even layers only" in plots["rerun_" + cid]
        assert all(int(r["layer"]) % 2 == 0 for r in rows if r["site"] == "middle")
    with pytest.raises(ValueError, match="duplicate"):
        validate(RERUN, rows + rows[:1])
    with pytest.raises(ValueError, match="specific"):
        validate(RERUN, rows[:-1] + [dict(rows[-1], specific=123)])
    with pytest.raises(ValueError, match="n_clean"):
        validate(RERUN, rows[:-1] + [dict(rows[-1], n_clean=2)])


def test_rerun_order_prior_usage_and_clock_do_not_reopen_old_stages(tmp_path: Path,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    monkeypatch.setenv("GITHUB_REF_NAME", "astra/wording-circuits")
    monkeypatch.setattr(jobs, "smoke_record", lambda: {"verified": True})
    monkeypatch.setattr(jobs, "DATA", tmp_path)
    config = dict(status="exploratory", stage="rerun", timeout=230, minutes_before=669, case_ids=["D15"])
    now = datetime(2026, 12, 15, 15, tzinfo=timezone.utc)
    jobs.authorize(config, now)
    assert jobs.work_items(config) == [dict(label="rerun-D15", ids=["D15"], skip=[], dtype="bfloat16")]
    for used in (668, 951):
        with pytest.raises(ValueError, match="budget"):
            jobs.work_items(dict(config, minutes_before=used))
    for ids in (["B2"], ["D15", "B2"]):
        with pytest.raises(ValueError, match="order"):
            jobs.work_items(dict(config, case_ids=ids))
    with pytest.raises(ValueError, match="window"):
        jobs.authorize(config, now.replace(day=16))
    with pytest.raises(ValueError, match="window"):
        jobs.authorize(dict(config, stage="stage2"), now)
    (tmp_path / f"{RERUN}.csv").touch()
    monkeypatch.setattr(jobs, "read_csv", lambda _: [dict(case="D15", frame=i) for i in range(1, 12)])
    assert jobs.work_items(config)[0]["skip"] == list(range(1, 12))
    monkeypatch.setattr(jobs, "read_csv", lambda _: [dict(case="D15", frame=i) for i in range(1, 13)])
    assert jobs.work_items(dict(config, case_ids=["B2"]))[0]["ids"] == ["B2"]


def test_offline_check_includes_rerun_sha_report_and_figure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = NamedHooks()
    raw = list(rerun_case(model, cases()["B2"], discover(model), {}, set(range(2, 13))))
    roundtrip(tmp_path, RERUN, raw)
    docs = tmp_path / "docs/exploratory"
    docs.mkdir(parents=True)
    (docs.parent / "README.md").write_text(f"| [`docs/exploratory/wording_circuits_handoff_\n{NAME}")
    monkeypatch.setattr(reports, "DATA", tmp_path)
    monkeypatch.setattr(reports, "DOCS", docs)
    monkeypatch.setattr(reports, "report_path", lambda name: docs / f"{name}.md")
    monkeypatch.setattr(reports, "COVERAGE", tmp_path / "coverage.json")
    monkeypatch.setattr(reports, "read_csv", lambda name: read_csv(name, tmp_path))
    reports.sync(check=False, rerun_only=True)
    reports.sync()
    body = (docs / NAME).read_text()
    assert hashlib.sha256((tmp_path / f"{RERUN}.csv").read_bytes()).hexdigest() in body
    assert "partial" in body and "withhold interpretation" in body
    (docs / NAME).write_text(body + "changed\n")
    with pytest.raises(ValueError, match="differs"):
        reports.sync()
    (docs / NAME).write_text(body)
    (tmp_path / "figures/rerun_B2.svg").write_text("changed")
    with pytest.raises(ValueError, match="differs"):
        reports.sync()


def test_collector_preserves_first_run_and_appends_a_second_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.wording_circuits import collect
    from scripts.wording_circuits.readout import compact

    docs = tmp_path / "docs/exploratory"
    docs.mkdir(parents=True)
    index = docs.parent / "README.md"
    index.write_text("| [`docs/exploratory/wording_circuits_handoff_\n")
    for module in (jobs, reports, collect):
        monkeypatch.setattr(module, "DATA", tmp_path)
        monkeypatch.setattr(module, "read_csv", lambda name: read_csv(name, tmp_path))
    monkeypatch.setattr(reports, "DOCS", docs)
    monkeypatch.setattr(reports, "report_path", lambda name: docs / f"{name}.md")
    monkeypatch.setattr(reports, "COVERAGE", tmp_path / "coverage.json")
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    table = tmp_path / f"{RERUN}.csv"
    shard = tmp_path / "shard"
    shard.mkdir()
    prefix = b""
    for run, cid in enumerate(ORDER[:2], 123):
        monkeypatch.setenv("GITHUB_RUN_ID", str(run))
        config = dict(status="exploratory", stage="rerun", timeout=110, minutes_before=669, case_ids=[cid])
        monkeypatch.setattr(collect, "request", lambda: config)
        item, = jobs.work_items(config)
        status = dict(status="exploratory", run=str(run), commit="a" * 40, item=item, outcome="success")
        collect.save(tmp_path / f"{item['label']}.json", status)
        model = NamedHooks()
        raw = list(rerun_case(model, cases()[cid], discover(model), {}))
        incoming = roundtrip(shard, RERUN, raw)
        (tmp_path / f"{item['label']}.jsonl").write_text("".join(compact(dict(r, run=str(run))) + "\n" for r in incoming))
        collect.main()
        reports.sync()
        assert table.read_bytes().startswith(prefix)
        prefix = table.read_bytes()
        assert not (tmp_path / "coverage.json").exists()
    assert index.read_text().count(NAME) == 2
    assert len(read_csv(RERUN, tmp_path)) == 792 + 372
    assert not list(tmp_path.glob("stage*.csv"))


def test_exploratory_linear_axis_preserves_overshoots_without_a_spurious_decade() -> None:
    from scripts.wording_circuits.figure import figure, rerun_ticks

    marks = rerun_ticks([-.01, 1.023])
    assert marks == [-.25, 0, .25, .5, .75, 1, 1.25]
    cell = dict(site="final", layer=0, median=1.023, specific=-.01)
    drawing = figure("B2", [cell], rerun=True)
    assert "125%" in drawing and "1,000%" not in drawing and "102%" in drawing
    extreme = figure("B2", [dict(cell, specific=-21)], rerun=True)
    assert "tenfold" in extreme and "-2100%" in extreme
