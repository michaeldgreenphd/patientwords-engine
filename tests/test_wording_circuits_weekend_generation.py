"""Exercise exploratory generation settings and token accounting on a tiny array fixture."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.weekend import design, generate


class Values(np.ndarray):
    def clone(self) -> Values:
        return self.copy()

    def float(self) -> Values:
        return self

    def to(self, dtype: np.dtype) -> Values:
        return self.astype(dtype)

    def sum(self, dim: int) -> Values:
        return super().sum(axis=dim)


class Fake:
    def __init__(self) -> None:
        self.hooks = {}
        self.seeds: list[int] = []
        self.options: list[Row] = []
        self.states = []
        self.model = SimpleNamespace(layers=[
            SimpleNamespace(register_forward_hook=lambda hook, layer=i: self.attach(layer, hook)) for i in range(26)])
        self.config = SimpleNamespace(max_position_embeddings=512)
        self.generation_config = SimpleNamespace(eos_token_id=1)
        self.pad_token_id, self.unk_token_id = 0, 3

    def attach(self, layer: int, hook: Any) -> Any:
        assert not self.hooks
        self.hooks[layer] = hook
        return SimpleNamespace(remove=lambda: self.hooks.pop(layer))

    def convert_tokens_to_ids(self, word: str) -> int:
        return 2

    def decode(self, ids: list[int], **kwargs: Any) -> str:
        return "word " * (len(ids) - 1)

    def generate(self, input_ids: Values, attention_mask: Values, **options: Any) -> Values:
        self.options.append(options)
        hook = self.hooks[17]
        for size in (input_ids.shape[1], 1, 1):
            data = np.zeros((2, size, 1)).view(Values)
            updated, rest = hook(None, (), (data, 42))
            assert not np.any(data) and rest == 42
            self.states.append(updated)
        return np.concatenate([input_ids, [[7, 2, 0], [7, 8, 1]]], axis=1).view(Values)


def test_the_paired_seed_and_decoding_settings_reach_generation(monkeypatch: pytest.MonkeyPatch) -> None:
    model = Fake()
    torch = SimpleNamespace(stack=lambda values: np.stack(values).view(Values), manual_seed=model.seeds.append)
    monkeypatch.setitem(sys.modules, "torch", torch)
    batch = dict(input_ids=np.array([[0, 1, 2], [1, 2, 3]]).view(Values),
                 attention_mask=np.array([[0, 1, 1], [1, 1, 1]]).view(Values))
    monkeypatch.setattr(generate.original, "encode", lambda *_: batch)
    monkeypatch.setattr(generate.original, "check", lambda *args: dict(zero=0, prefill=1, changed=[]))
    items = design.ordered(0)[:2]
    jobs = [design.Batch(items), design.Batch(items, "steer", 1.5, sample=1, seed=81)]
    vectors = {"base": np.array([0.0]), "steer": np.array([2.0])}
    stats = dict(item=dict(label="fake"), stage="b")
    rows = list(generate.decode(model, model, stats, vectors, jobs))
    assert model.seeds == [81] and not model.hooks
    greedy, sampled = model.options
    assert not greedy["do_sample"] and sampled["do_sample"]
    assert sampled["temperature"] == 0.7 and sampled["top_p"] == 0.95 and sampled["top_k"] == 0
    assert sampled["max_new_tokens"] == 200 and sampled["eos_token_id"] == [1, 2]
    assert [r["tokens"] for r in rows] == [2, 3, 2, 3]
    assert [r["position"] for r in rows] == [1, 2, 1, 2]
    assert rows[-1]["seed"] == 81 and rows[-1]["sample"] == 1
    assert all(not np.any(state) for state in model.states[:3])
    assert not np.any(model.states[3][:, :-1])
    assert all(np.all(state[:, -1] == 3) for state in model.states[3:])


def test_the_earlier_site_changes_exactly_the_selected_suffix_then_each_new_token() -> None:
    from scripts.wording_circuits.weekend import site
    model = Fake()
    batch = design.Batch(design.ordered(0)[:2], "steer", 1.5, design.EARLY)
    shifts = np.array([[2.0], [-4.0]]).view(Values)
    prompt = np.zeros((2, 4, 1)).view(Values)
    cached = np.zeros((2, 1, 1)).view(Values)
    with site.shifted(model, shifts, batch, [2, 1]) as calls:
        hook = model.hooks[15]
        result, rest = hook(None, (), (prompt, 123))
        assert rest == 123 and result[:, :, 0].tolist() == [[0, 0, 3, 3], [0, -6, -6, -6]]
        assert hook(None, (), cached)[:, :, 0].tolist() == [[3], [-6]]
        assert hook(None, (), cached)[:, :, 0].tolist() == [[3], [-6]]
        with pytest.raises(ValueError, match="one new token"):
            hook(None, (), prompt)
    assert not model.hooks and not np.any(prompt) and not np.any(cached)
    assert calls == [4, 1, 1]
