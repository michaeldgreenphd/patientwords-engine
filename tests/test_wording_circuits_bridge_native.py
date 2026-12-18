"""Exercise the exploratory native forward and replay with abstract values and no weights."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from scripts.wording_circuits.bridge import native
from scripts.wording_circuits.followups import predict


class Values(np.ndarray):
    def clone(self) -> Values:
        return self.copy()

    def abs(self) -> Values:
        return np.abs(self)

    def float(self) -> Values:
        return self

    def softmax(self, dim: int) -> Values:
        p = np.exp(self)
        return p / p.sum(axis=dim, keepdims=True)


class Prefix:
    def __init__(self, state: Values) -> None:
        self.state = state

    def crop(self, size: int) -> None:
        self.state = self.state[:, :size]

    def get_seq_length(self, index: int) -> int:
        return self.state.shape[1]

    def batch_repeat_interleave(self, count: int) -> None:
        self.state = np.repeat(self.state, count, 0)


class Decoder:
    """A late block adds a summary of prior positions, so omitting or duplicating one fails."""

    def __init__(self) -> None:
        self.hooks: list = []
        self.model = SimpleNamespace(layers=[
            SimpleNamespace(self_attn=SimpleNamespace(layer_idx=i), register_forward_hook=self.attach)
            for i in range(26)])
        self.config = SimpleNamespace(layer_types=["even", "odd"]*13, sliding_window=4096)

    def attach(self, hook: Any) -> Any:
        self.hooks.append(hook)
        return SimpleNamespace(remove=self.hooks.pop)

    def __call__(self, ids: Values | None = None, *, inputs_embeds: Values | None = None,
                 use_cache: bool, past_key_values: Prefix | None = None, logits_to_keep: int = 0) -> Any:
        full = len(self.model.layers) == 26
        if full:
            assert len(self.hooks) == 1 and ids is not None
            state = self.hooks[0](None, (), ids)
        else:
            assert not self.hooks and self.model.layers[0].self_attn.layer_idx == 18
            state = inputs_embeds
            if past_key_values:
                assert use_cache and logits_to_keep == 1 and state.shape[1] == 1
                state = np.concatenate([past_key_values.state, state], axis=1).view(Values)
            else:
                assert not use_cache and state.shape[1] == 3
        return SimpleNamespace(logits=state.cumsum(1), past_key_values=Prefix(state) if use_cache else None)


def test_packed_and_serial_predictions_match_whole_forward_including_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = SimpleNamespace(stack=lambda rows: np.stack(rows).view(Values), bfloat16=np.dtype("float32"))
    monkeypatch.setitem(sys.modules, "torch", fake)
    model = Decoder()
    data = np.array([[[1, 0], [1, 2], [2, 0]]], dtype=np.float32).view(Values)

    def tokenizer(text: str, **kw: Any) -> Any:
        return SimpleNamespace(input_ids=data)

    prompt = native.capture(model, tokenizer, "fixed", ("S2", "N1"))
    variants = {"a": data[0, 0], "b": data[0, 1]}
    values = native.packed(model, prompt, variants)
    repeated = native.serial(model, prompt, variants)
    assert np.array_equal(values, repeated)
    assert np.array_equal(values[0], prompt.probabilities)
    assert not np.array_equal(values[1], values[2])
    for i, vector in enumerate(variants.values(), 1):
        assert np.array_equal(values[i], native.individual(model, data, 17, vector))
    assert not model.hooks and len(model.model.layers) == 26
    assert data.tolist() == [[[1, 0], [1, 2], [2, 0]]]


def test_native_mismatch_rejects_all_packed_scores_before_individual_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = SimpleNamespace(stack=lambda rows: np.stack(rows).view(Values), bfloat16=np.dtype("float32"))
    monkeypatch.setitem(sys.modules, "torch", fake)
    model = Decoder()
    data = np.array([[[1, 0, 1, 3], [1, 2, 1, 1], [2, 0, 0, 0]]], dtype=np.float32).view(Values)

    def miss(m: Any, p: predict.Prompt, v: dict[str, Any]) -> Any:
        changed = native.packed(m, p, v)
        changed[0, 0] += 0.01
        changed[1:] = 0
        return changed

    decoder = SimpleNamespace(decode=lambda ids, **kwargs: str(ids[0]))
    backend = predict.Backend(decoder, miss, native.serial, native.individual)
    prompt = native.capture(model, lambda *a, **kw: SimpleNamespace(input_ids=data), "fixed", ("S2", "N1"))
    variants = {"first": data[0, 0], "last": data[0, 1]}
    checks, discarded = [], []
    rows = predict.batch(model, prompt, variants, [0, 1, 2, 3], checks, discarded=discarded, backend=backend)
    assert [r["variant"] for r in rows] == ["base", "first", "last"]
    assert [r["variant"] for r in checks] == ["first", "last"]
    assert len(discarded) == 1 and discarded[0]["serial_zero"] == 0
    for r in rows:
        assert 0 < r["mass"] < 1 and r["self_error"] == 0
        predict.check_read(r, [0, 1, 2, 3])


def test_restore_all_blocks_on_exception_and_reject_wrong_mask_order() -> None:
    model = Decoder()
    with pytest.raises(RuntimeError):
        with native.remaining(model):
            assert len(model.model.layers) == 8
            raise RuntimeError
    assert len(model.model.layers) == 26
    model.config.layer_types[18] = "wrong"
    with pytest.raises(ValueError, match="mask"):
        with native.remaining(model):
            pytest.fail("Unverified layer order")


def test_training_stops_after_the_requested_block_and_cleans_up_on_failure() -> None:
    decoder = Decoder()
    data = np.array([[[1, 2], [3, 4]]], dtype=np.float32).view(Values)

    class Blocks:
        layers = decoder.model.layers

        def __call__(self, ids: Values, *, use_cache: bool) -> Values:
            assert not use_cache and len(self.layers) == 18
            decoder.hooks[0](None, (), (ids,))
            return -ids  # The later normalization must not affect a training state.

    class Wrapped:
        model = Blocks()

        def __call__(self, ids: Values, **kw: Any) -> Values:
            assert kw == {"use_cache": False, "logits_to_keep": 1}
            return ids[:, -1:, :]

    model = Wrapped()
    examples = {c: {"prompts": {"slot": "x"}} for c in native.TRAIN}
    states = native.training_states(model, lambda *a, **kw: SimpleNamespace(input_ids=data), examples)
    assert len(model.model.layers) == 26 and not decoder.hooks
    assert all(np.array_equal(states[c]["slot"], data[0, -1]) for c in native.TRAIN)
    with pytest.raises(KeyError):
        native.training_states(model, None, {})
    assert len(model.model.layers) == 26 and not decoder.hooks
    head = native.LastOnly(model)
    assert head.model is model.model and np.array_equal(head(data, use_cache=False), data[:, -1:])
