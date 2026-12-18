"""Check every exploratory batched prediction against a small causal model without torch."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from test_wording_circuits_pipeline import Vector

from scripts.wording_circuits import Row
from scripts.wording_circuits import intervene as replay
from scripts.wording_circuits.hooks import residual
from scripts.wording_circuits.intervene import KV, Arm, Trial, batched, predictions
from scripts.wording_circuits.readout import Readout
from scripts.wording_circuits.transfer import SITES, Layout


class Tensor(Vector):
    def contiguous(self) -> Tensor:
        return self

    def log_softmax(self, dim: int) -> Tensor:
        return (self - np.log(self.exp().sum(axis=dim, keepdims=True))).view(Tensor)

    def __getitem__(self, item: Any) -> Tensor:
        return np.asarray(super().__getitem__(item)).view(Tensor)

    def expand(self, *shape: int) -> Tensor:
        return np.broadcast_to(self, tuple(d if n == -1 else n for n, d in zip(shape, self.shape))).view(Tensor)


def concat(parts: list[Tensor]) -> Tensor:
    return np.concatenate(parts, axis=0).view(Tensor)


def entry(key: Tensor, value: Tensor, frozen: bool) -> Tensor:
    assert frozen and np.array_equal(key, value)
    return key[:, :, 0, :]


class Causal:
    """Each token adds a fraction of the prefix, so an offset or row swap changes the output."""

    wording_resume = True
    wording_last_only = True
    wording_prefix = True
    cfg = SimpleNamespace(n_layers=26)
    tokenizer = None

    def run_with_hooks(self, state: Tensor, fwd_hooks: list, start_at_layer: int, stop_at_layer: int | None = None,
                       past_kv_cache: dict[int, Tensor] | None = None, cache: Row | None = None) -> Tensor:
        assert not fwd_hooks
        if stop_at_layer is None:
            assert start_at_layer == 26
            return state
        for i in range(start_at_layer, stop_at_layer):
            if cache is not None:
                for k in KV[i]:
                    cache[k] = state[:, :, None, :].copy()
            prefix = state[:, :0, :] if past_kv_cache is None else past_kv_cache[i]
            full = np.concatenate([prefix, state], axis=1)
            state = (state + np.cumsum(full, axis=1)[:, prefix.shape[1]:, :] * (0.001 + i / 2000)).view(Tensor)
            if cache is not None:
                cache[residual(i)] = state.copy()
        return state

    def arm(self, length: int, end: int, seed: int) -> Arm:
        initial = np.random.default_rng(seed).normal(size=(1, length, 5)).view(Tensor)
        output: Row = {}
        result = self.run_with_hooks(initial, [], 0, 26, cache=output)
        logp = result[0, -1].float().log_softmax(dim=-1)
        return Arm(initial, Layout(length, (end - 1, end)), logp, output)


@pytest.mark.parametrize("site", SITES)
def test_every_batched_layer_and_donor_matches_a_fresh_single_patch(site: str) -> None:
    model = Causal()
    target = model.arm(12, 4, 11)
    sources = (model.arm(13, 5, 12), model.arm(11, 7, 13), model.arm(9, 5, 14))
    original = {k: v.copy() for k, v in target.state.items()}
    trial = Trial.at(target, sources, site)
    compared = []
    for layer, batch in batched(model, trial, concat, entry, list(SITES[site])):
        for i in range(3):
            expected = trial.individual(model, layer, i)
            np.testing.assert_allclose(batch[i], expected, rtol=0, atol=1e-7)
        compared.append(layer)
    assert compared == list(SITES[site])
    assert all(np.array_equal(v, original[k]) for k, v in target.state.items())


def test_failed_probability_check_returns_to_individual_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    model = Causal()
    read = Readout(model, {})
    trial = Trial.at(model.arm(12, 4, 1), (model.arm(13, 5, 2), model.arm(11, 7, 3), model.arm(9, 5, 4)), "term")
    baseline = trial.sources[0].logp
    expected = list(predictions(model, trial, read, baseline, {"term": dict(enabled=False)}))

    def wrong(model: Causal, trial: Trial, layers: list[int]) -> Any:
        for layer, batch in batched(model, trial, concat, entry, layers):
            if layer == 12:
                batch[1] = batch[1][::-1].copy()
            yield layer, batch

    monkeypatch.setattr(replay, "fast_predictions", wrong)
    checks: Row = {}
    assert list(predictions(model, trial, read, baseline, checks)) == expected
    assert not checks["term"]["enabled"]
    assert checks["term"]["checks"][1]["probability_error"] > 1e-4


@pytest.mark.parametrize("site", SITES)
@pytest.mark.parametrize("mode", ["projection", "failed", "slow", "prefix", "whole"])
def test_layer_order_and_projection_check_on_independent_donors(monkeypatch: pytest.MonkeyPatch, site: str,
                                                              mode: str) -> None:
    model = Causal()
    read = Readout(model, {})
    trials = [Trial.at(model.arm(12, 4, i), (model.arm(13, 5, 30 + i), model.arm(11, 7, i + 2),
                                              model.arm(9, 5, i + 3)), site) for i in range(3)]
    expected = [list(predictions(model, t, read, t.sources[0].logp, {site: dict(enabled=False)})) for t in trials]
    checks = {site: dict(enabled=mode == "prefix")}

    def join(parts: list[Tensor]) -> Tensor:
        result = concat(parts)
        if mode == "failed":
            result[-1] = result[0]
            result[0] = result[1]
        return result

    # Control timing independently of the computer running the tests.
    ticks = iter([0, 1 if mode == "whole" else 4, 5, 6, 7, 8, 9, 20 if mode == "slow" else 10])
    monkeypatch.setattr(replay, "time", SimpleNamespace(perf_counter=lambda: next(ticks)))
    monkeypatch.setattr(replay, "fast_predictions", lambda m, t, ls: batched(m, t, concat, entry, ls))
    result = list(replay.by_layer(model, trials, read, checks, join))
    layers = list(SITES[site])
    if site == "final":
        layers.reverse()
    assert [(j, layer) for j, layer, _ in result] == [(j, layer) for layer in layers for j in range(3)]
    for j, layer, values in result:
        assert values == pytest.approx(dict(expected[j])[layer], abs=1e-7)
    if mode != "prefix":
        assert checks[site]["whole_prompt"]["enabled"] == (mode == "whole")
    if mode in ("prefix", "whole"):
        assert "projection_only" not in checks[site]
    else:
        check = checks[site]["projection_only"]
        assert check["enabled"] == (mode == "projection")
        assert check["size"] == 9
        assert [r["layer"] for r in check["checks"]] == [0, 12, SITES[site][-1]]
        if mode == "failed":
            assert check["checks"][-1]["probability_error"] > .0001


@pytest.mark.parametrize("cid", ["I20", "B1"])
def test_last_cases_prioritize_whole_layers_with_unchanged_scalar_results(cid: str) -> None:
    from test_wording_circuits_rerun import NamedHooks, discover

    from scripts.wording_circuits import CONTROL, COUNT, cases
    from scripts.wording_circuits.rerun import measure_frame, pair, rerun_case
    from scripts.wording_circuits.transfer import donor

    case = cases()[cid]
    model = NamedHooks()
    names = discover(model)
    rows = list(rerun_case(model, case, names, {}))
    before = COUNT if cid == CONTROL else 5 * COUNT
    assert [r["frame"] for r in rows[:before] if r["site"] == "base"] == list(range(1, COUNT + 1))
    assert all(r["site"] in ("base", "attention") for r in rows[:before])
    order = ("term", "final", "middle") if cid == CONTROL else ("final",)
    cells = [(site, layer) for site in order for layer in (SITES[site][::-1] if site == "final" else SITES[site])]
    assert [(r["site"], r["layer"]) for r in rows[before:]] == [cell for cell in cells for _ in range(COUNT)]
    ordinary = []
    for f in range(1, COUNT + 1):
        ordinary.extend(measure_frame(model, case, f, pair(model, case, f), pair(model, case, donor(f)),
                                      Readout(model, case), names, {}))

    def index(row: Row) -> tuple[int, str, str]:
        return row["frame"], row["site"], str(row["layer"])

    assert sorted(ordinary, key=index) == sorted(rows, key=index)


def test_only_the_last_exploratory_case_is_parked_during_collection(tmp_path: Path,
                                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    import json

    from scripts.wording_circuits import collect
    from scripts.wording_circuits.request import work_items
    from scripts.wording_circuits.transfer import ORDER

    monkeypatch.setattr(collect, "DATA", tmp_path)
    path = tmp_path / "run_request.json"
    for cid in ORDER[:-1]:
        collect.park_last_request(dict(case_ids=[cid]), "123")
        assert not path.exists()
    collect.park_last_request(dict(case_ids=[ORDER[-1]], minutes_before=1100), "124")
    config = json.loads(path.read_text())
    assert config["status"] == "exploratory" and config["stage"] == "park"
    assert config["minutes_before"] == 1100 and "124" in config["note"]
    assert work_items(config) == [dict(label="park", ids=[], dtype="none")]


def test_partial_coverage_distinguishes_missing_and_incomplete_layers() -> None:
    from scripts.wording_circuits.rerun_report import Summary, table

    rows = [dict(site="final", layer=i, frame=f, recovery=.4, specific=.15)
            for i in range(26) if i != 1 for f in range(1, 13 if i else 6)]
    measured = Summary.build("B1", rows)
    text = "\n".join(table(measured))
    assert "24 of 26" in text and "Incomplete" in text
    assert "no measurements arrived for layer 1." in text and "partial at layer 0 (5 of 12 frames)" in text
    assert "no complete layer tests" in Summary.build("B1", rows[:5]).overview()


@pytest.mark.parametrize("altered", [True, False])
def test_joint_final_scoring_must_agree_with_independent_donors(monkeypatch: pytest.MonkeyPatch,
                                                              altered: bool) -> None:
    model = Causal()
    read = Readout(model, {})
    trial = Trial.at(model.arm(12, 4, 1), (model.arm(13, 5, 2), model.arm(11, 7, 3), model.arm(9, 5, 4)), "final")
    ref = trial.sources[0].logp
    expected = list(predictions(model, trial, read, ref, {"final": dict(enabled=False)}))
    model.wording_pack_final = True

    def fake_batches(model: Causal, trial: Trial, layers: list[int]) -> Any:
        for layer, batch in batched(model, trial, concat, entry, layers):
            if model.wording_pack_final and altered and layer == 0:
                batch[0] = batch[1]
            yield layer, batch

    monkeypatch.setattr(replay, "fast_predictions", fake_batches)
    checks: Row = {}
    requested = list(range(14, -1, -1))
    result = list(predictions(model, trial, read, ref, checks, requested))
    assert checks["final"]["enabled"]
    assert model.wording_pack_final == (not altered)
    assert ("rejected_joint_projection" in checks["final"]) == altered
    assert [layer for layer, _ in result] == requested
    for layer, values in result:
        assert values == pytest.approx(dict(expected)[layer], abs=1e-7)


def test_continuation_requires_identical_baselines_and_only_adds_missing_layers(tmp_path: Path,
                                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    from test_wording_circuits_rerun import NamedHooks, discover, roundtrip

    from scripts.wording_circuits import cases
    from scripts.wording_circuits import request as jobs
    from scripts.wording_circuits.collect import enough
    from scripts.wording_circuits.continuation import Remaining
    from scripts.wording_circuits.records import read_csv, write_csv
    from scripts.wording_circuits.rerun import rerun_case
    from scripts.wording_circuits.transfer import ORDER, RERUN

    model = NamedHooks()
    names = discover(model)
    case = cases()["B1"]
    raw = list(rerun_case(model, case, names, {}))
    recorded = roundtrip(tmp_path, RERUN, raw[:194])
    rest = Remaining.from_rows(recorded, "123")
    assert len(rest.cells) == 178
    with pytest.raises(ValueError, match="source"):
        Remaining.from_rows(recorded, "124")
    with pytest.raises(ValueError, match="final-position"):
        Remaining.from_rows(recorded[1:], "123")
    first = [dict(case=cid, frame=i) for cid in ORDER[:3] for i in range(1, 13)]
    monkeypatch.setattr(jobs, "DATA", tmp_path)
    monkeypatch.setattr(jobs, "read_csv", lambda _: first + recorded)
    assert jobs.rerun_item(["B1"], "123")["finish_from"] == "123"
    with pytest.raises(ValueError, match="order"):
        jobs.rerun_item(["B1"])
    with pytest.raises(ValueError, match="unfinished"):
        jobs.rerun_item(["D15"], "123")
    with pytest.raises(ValueError, match="baseline"):
        list(rerun_case(model, case, names, {}, skip={1}, rest=rest))
    bad: Row = {}
    assert not list(rerun_case(model, case, names, bad, rest=replace(rest, digest="other")))
    assert bad["baseline_check"]["repeated"] == rest.digest
    status: Row = {}
    new = list(rerun_case(model, case, names, status, rest=rest))
    assert status["baseline_check"] == dict(original=rest.digest, repeated=rest.digest)
    rows = [dict(r, run="124", commit="b" * 40, status="exploratory", dtype="bfloat16",
                 revision=recorded[0]["revision"], model=recorded[0]["model"]) for r in new]
    rest.verify(rows, status)
    with pytest.raises(ValueError, match="proof"):
        rest.verify(rows, bad)
    with pytest.raises(ValueError, match="previously missing"):
        rest.verify(rows + rows[:1], status)
    with pytest.raises(ValueError, match="previously missing"):
        rest.verify([dict(rows[0], layer=25)], status)
    path = tmp_path / f"{RERUN}.csv"
    original = path.read_bytes()
    write_csv(path, RERUN, recorded + rows)
    combined = read_csv(RERUN, tmp_path)
    assert path.read_bytes().startswith(original)
    assert enough("rerun", combined, dict(case_ids=["B1"]))
    for earlier, recovered in zip(raw[len(recorded):], new, strict=True):
        for field in ("frame", "layer", "same", "clean", "corrupt", "recovery", "specific"):
            assert earlier[field] == recovered[field]
    with pytest.raises(ValueError, match="source"):
        Remaining.from_rows(combined, "123")
    write_csv(path, RERUN, [*recorded, dict(rows[0], changed_span="[]")])
    with pytest.raises(ValueError, match="exact frame"):
        read_csv(RERUN, tmp_path)


@pytest.mark.parametrize("site", ["term", "middle"])
@pytest.mark.parametrize("prefix,mode", [(True, "fast"), (False, "fast"), (True, "slow"), (False, "changed")])
def test_joint_scores_validate_full_path_and_preserve_every_source(monkeypatch: pytest.MonkeyPatch, site: str,
                                                                   prefix: bool, mode: str) -> None:
    from scripts.wording_circuits import COUNT

    model = Causal()
    trials = [Trial.at(model.arm(12, 4, i), (model.arm(13, 5, 30 + i), model.arm(11, 7, i + 2),
                                              model.arm(9, 5, i + 3)), site) for i in range(COUNT)]
    read = Readout(model, {})
    checks = {site: dict(enabled=prefix)}
    project = replay.project

    def score(model: Causal, end: Tensor) -> Tensor:
        batch = project(model, end)
        if len(batch) == 3 * COUNT and mode == "changed":
            batch[-1] = batch[0]
        return batch

    def fast(model: Causal, trial: Trial, layers: list[int], **kwargs: Any) -> Any:
        return batched(model, trial, concat, entry, layers, **kwargs)

    ticks = iter(([] if prefix else [0, 1, 2, 3]) + [0, 1, 2, 16 if mode == "slow" else 3] * 3)
    monkeypatch.setattr(replay, "time", SimpleNamespace(perf_counter=lambda: next(ticks)))
    monkeypatch.setattr(replay, "project", score)
    monkeypatch.setattr(replay, "fast_predictions", fast)
    results = list(replay.by_layer(model, trials, read, checks, concat))
    assert len(results) == len(SITES[site]) * COUNT
    for j, layer, values in results:
        trial = trials[j]
        ref = trial.sources[0].logp
        expected = {key: replay.value(read, ref, trial.individual(model, layer, i))
                    for i, key in enumerate(replay.SOURCES)}
        assert values == pytest.approx(expected, abs=1e-7)
    assert checks[site]["joint_scores"]["size"] == COUNT * 3
    assert checks[site]["joint_scores"]["enabled"] == (mode == "fast")


def test_incomplete_layers_have_hollow_points_and_break_the_line() -> None:
    from xml.etree import ElementTree

    from scripts.wording_circuits.figure import figure

    cells = [dict(site="final", layer=i, median=.25, specific=.5, n=2 if i == 1 else 12) for i in range(3)]
    drawing = figure("B1", cells, rerun=True)
    root = ElementTree.fromstring(drawing)
    circles = root.findall('.//{*}circle[@fill="white"]')
    assert len(circles) == 2 and "Hollow points" in drawing
    assert "2 of 12 frames" in drawing
    assert all(p.attrib["d"].count("M") == 2 and "L" not in p.attrib["d"]
               for p in root.findall('.//{*}path[@stroke-linejoin]'))


def test_short_comparison_yields_each_baseline_before_loading_the_next(monkeypatch: pytest.MonkeyPatch) -> None:
    from test_wording_circuits_pipeline import FakeHookedModel

    from scripts.wording_circuits import CONTROL, COUNT, cases, rerun
    from scripts.wording_circuits.transfer import planned

    model = FakeHookedModel()
    bank = cases()
    normal = list(rerun.rerun_case(model, bank[CONTROL], {}, {}))
    original = rerun.pair
    loaded = []

    def track(model: Any, case: Row, frame: int) -> Any:
        loaded.append(frame)
        return original(model, case, frame)

    monkeypatch.setattr(rerun, "pair", track)
    stats: Row = {}
    stream = rerun.rerun_case(model, bank[CONTROL], {}, stats, short_comparison=True)
    early = []
    for i in range(1, COUNT + 1):
        early.append(next(stream))
        assert len(loaded) == i and early[-1]["frame"] == i
    result = early + list(stream)
    assert len(result) == COUNT * len(planned(CONTROL))
    assert stats["short_comparison"]
    assert [(r["site"], r["layer"]) for r in result[12:24]] == [("final", 25)] * 12

    def index(row: Row) -> tuple[int, str, str]:
        return row["frame"], row["site"], str(row["layer"])

    assert sorted(result, key=index) == sorted(normal, key=index)
    with pytest.raises(ValueError, match="last case"):
        list(rerun.rerun_case(model, bank["D15"], {}, {}, short_comparison=True))


def test_summary_distinguishes_untested_from_complete_nonholding_layers() -> None:
    from scripts.wording_circuits.rerun_report import Summary

    assert "No measurements are available" in Summary.build("I20", []).overview()
    rows = [dict(site="final", layer=i, frame=f, recovery=1, specific=.1)
            for i in range(14, 26) for f in range(1, 13 if i > 14 else 3)]
    result = Summary.build("B1", rows).overview()
    assert "complete final-position tests (15–25)" in result
