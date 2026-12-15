"""Exercise exploratory smoke checks, measurement loops and CSV round trips on an offline fake."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from scripts.activation_patch import resolve_model
from scripts.wording_circuits import CONTROL, MODEL, Row, cases
from scripts.wording_circuits.heads import localize
from scripts.wording_circuits.hooks import copy_state, discover, residual
from scripts.wording_circuits.measure import layer_case, screen_case
from scripts.wording_circuits.records import read_csv, write_csv
from scripts.wording_circuits.replay import replace
from scripts.wording_circuits.report import render
from scripts.wording_circuits.rules import SEED, layer_results, supported
from scripts.wording_circuits.smoke import verify


class Vector(np.ndarray):
    """A minimal array with the readout operations used by the real forward pass."""

    def __getitem__(self, item: Any) -> Vector:
        return np.asarray(super().__getitem__(item)).view(Vector)

    def float(self) -> Vector:
        return self.astype(np.float32)

    def double(self) -> Vector:
        return self.astype(np.float64)

    def exp(self) -> Vector:
        return np.exp(self)

    def abs(self) -> Vector:
        return np.abs(self)

    def clone(self) -> Vector:
        return self.copy()

    def log_softmax(self, dim: int) -> Vector:
        return self - np.log(self.exp().sum(axis=dim))

    def topk(self, count: int) -> tuple[Vector, Vector]:
        indices = np.argsort(-self)[:count]
        return self[indices], indices


class Tokenizer:
    def __init__(self) -> None:
        starts = {s for c in cases().values() for s in c.get("answer_starts", [])}
        self.pieces = sorted(starts) + [f"piece{i}" for i in range(24)]

    def get_vocab(self) -> dict[str, int]:
        return {s: i for i, s in enumerate(self.pieces)}

    def convert_ids_to_tokens(self, ids: list[int]) -> list[str]:
        return [self.pieces[i] for i in ids]

    def __call__(self, text: str, **kwargs: Any) -> dict:
        return {"input_ids": [sum(map(ord, x)) for x in text.split()],
                "offset_mapping": [m.span() for m in re.finditer(r"\S+", text)]}


class FakeHookedModel:
    """Deterministic token states and logits. There are no fixture predictions from a real model."""

    def __init__(self) -> None:
        self.cfg = SimpleNamespace(n_layers=26, n_heads=2)
        self.tokenizer = Tokenizer()
        self.hook_dict = {f"blocks.{layer}.attn.hook_{kind}": None for layer in range(26)
                          for kind in ("z", "attn_scores", "pattern")}
        self.calls = 0

    def to_tokens(self, text: str) -> Vector:
        return np.array([[0, *self.tokenizer(text)["input_ids"]]]).view(Vector)

    def logits(self, act: Vector) -> Vector:
        self.calls += 1
        values = np.linspace(0.0, -3.0, len(self.tokenizer.pieces))
        values[0] = (act.sum() % 13) / 3
        return values[None, None, :].view(Vector)

    def run_with_cache(self, tokens: Vector, names_filter: list[str]) -> tuple[Vector, dict]:
        return self.logits(tokens), {key: tokens.copy() for key in names_filter}

    def run_with_hooks(self, tokens: Vector, fwd_hooks: list, start_at_layer: int | None = None) -> Vector:
        self.last_start = start_at_layer
        state = tokens.clone()
        scores = np.zeros((1, 2, 1, len(tokens[0]))).view(Vector)
        for name, fn in fwd_hooks:
            if name.endswith("hook_attn_scores"):
                scores = fn(scores, hook=None)
            elif name.endswith("hook_pattern"):
                fn(scores.exp(), hook=None)
            else:
                assert name.endswith("hook_resid_post")
                state = fn(state, hook=None)
        return self.logits(state)


def roundtrip(path: Path, stage: str, rows: list[Row]) -> list[Row]:
    name, revision = resolve_model(MODEL)
    common = dict(status="exploratory", run="123", commit="a" * 40, dtype="bfloat16", model=name, revision=revision)
    write_csv(path / f"{stage}.csv", stage, [dict(**common, **row) for row in rows])
    return read_csv(stage, path)


def test_real_smoke_protocol_on_a_fake_has_three_zero_errors_and_twenty_timed_passes() -> None:
    model = FakeHookedModel()
    record: Row = {}
    verify(model, cases(), record)
    assert model.calls == 24 and record["timed_passes"] == 20
    assert record["verified"] and len(record["hooks"]["head"]) == 26
    assert record["max_probability_errors"] == {"self": 0, "all_layer_zero": 0, "zero_heads": 0}


def test_all_three_screen_readouts_round_trip_with_twenty_pieces_per_arm(tmp_path: Path) -> None:
    model = FakeHookedModel()
    bank = cases()
    observations = [r for cid in (CONTROL, "D16", "B1") for r in screen_case(model, bank[cid])]
    assert model.calls == 108 and len(observations) == 36
    rows = roundtrip(tmp_path, "stage1", observations)
    assert {r["metric"] for r in rows} == {"mass", "KL"}
    report, _ = render("stage1", rows, dict(case_ids=[CONTROL, "D16", "B1"], note="Synthetic test."), bank, "abc")
    assert "Edit KL" in report and "| D16 | Combined | primary |" in report
    observations[0]["flip"] = 1 - observations[0]["flip"]
    with pytest.raises(ValueError, match="Inconsistent screen"):
        roundtrip(tmp_path, "stage1", observations)


@pytest.mark.parametrize(("cid", "calls", "sites"), [(CONTROL, 1284, 52), ("B2", 720, 26)])
def test_two_position_grids_and_barrier_windows_round_trip_with_controls(
        tmp_path: Path, cid: str, calls: int, sites: int) -> None:
    model = FakeHookedModel()
    bank = cases()
    measured = list(layer_case(model, bank[cid], bank, discover(model)))
    assert model.calls == calls
    rows = roundtrip(tmp_path, "stage2", measured)
    assert len(layer_results(rows, cid == "B2")) == sites
    assert any(r["site"] == "final" for r in rows)
    assert {r["layer"] for r in rows if r["site"] == "attention"} == (
        {"0-25", "0-8", "9-17", "18-25"} if cid == "B2" else set())
    assert all(r["filler"] for r in rows) == (cid == "B2")
    assert all(r["unrelated"] != cid for r in rows)
    assert residual(25).endswith("hook_resid_post")
    first = roundtrip(tmp_path, "stage1", list(screen_case(model, bank[cid])))
    report, plots = render("stage2", rows, dict(case_ids=[cid], note="Synthetic test."), bank, "abc", first)
    assert "Largest difference" in report and "Crossings" in report and set(plots) == {cid}


def test_post_block_replay_matches_the_full_patch_without_changing_the_baseline() -> None:
    model = FakeHookedModel()
    key = residual(4)
    ta, tb = model.to_tokens("p q s"), model.to_tokens("ab cd")
    _, a = model.run_with_cache(ta, [key])
    _, b = model.run_with_cache(tb, [key])
    edit = copy_state(key, a, 2, 1)
    full = replace(model, tb, b, 4, edit)
    assert model.last_start is None
    model.wording_resume = True
    short = replace(model, tb, b, 4, edit)
    assert model.last_start == 5 and np.array_equal(full, short)
    assert np.array_equal(b[key], tb)
    with pytest.raises(ValueError, match="Mismatched"):
        replace(model, tb, b, 5, edit)


class FakeHeadModel(FakeHookedModel):
    """Only one head reads the abstract marker. The control lacks that marker."""

    def vectors(self, tokens: Vector) -> Vector:
        state = np.zeros((1, len(tokens[0]), 2, 1)).view(Vector)
        state[0, -1, 0, 0] = 12 if ord("p") in tokens[0] else 0
        return state

    def run_with_cache(self, tokens: Vector, names_filter: list[str]) -> tuple[Vector, dict]:
        state = self.vectors(tokens)
        return self.logits(state), {key: state.clone() for key in names_filter}

    def run_with_hooks(self, tokens: Vector, fwd_hooks: list, start_at_layer: int | None = None) -> Vector:
        state = self.vectors(tokens)
        for name, hook in fwd_hooks:
            assert name == "blocks.4.attn.hook_z"
            state = hook(state)
        return self.logits(state)


def test_head_selection_knockout_and_all_matched_draws_round_trip_on_a_fake(tmp_path: Path) -> None:
    model = FakeHeadModel()
    frames = [dict(carrier="{term} z", neutral="u z") for _ in range(12)]
    target = dict(id="I04", clinical="p", patient="q", rewordings=frames)
    control = dict(id=CONTROL, clinical="r", patient="s", rewordings=frames)
    samples = list(localize(model, target, control, discover(model), [4]))
    rows = roundtrip(tmp_path, "stage3", samples)
    assert len(rows) == 12 * 2 + 24 * 21
    assert all(r["seed"] == str(SEED) for r in rows)
    assert supported(rows)
    for row in rows:
        if row["exploratory_test"] == "knockout":
            assert row["heads"] == ("[[4,0]]" if row["draw"] == "0" else "[[4,1]]")
            if row["source"] == CONTROL:
                assert row["recovery"] == ""
    report, _ = render("stage3", rows, dict(case_ids=["I04"], note="Synthetic test."), cases(), "abc")
    assert "passed the removal" in report and "20 | 20" in report


def test_an_unrun_head_search_has_a_labelled_header_and_no_invented_observations(tmp_path: Path) -> None:
    assert roundtrip(tmp_path, "stage3", []) == []
    header = (tmp_path / "stage3.csv").read_text(encoding="utf-8")
    assert "exploratory" in header and len(header.splitlines()) == 1
    report, _ = render("stage3", [], dict(case_ids=[], note="The search was skipped."), cases(), "abc")
    assert "no measurements" in report and "The search was skipped." in report
