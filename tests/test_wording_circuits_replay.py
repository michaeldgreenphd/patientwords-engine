"""Check every exploratory batched prediction against a small causal model without torch."""

from __future__ import annotations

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
