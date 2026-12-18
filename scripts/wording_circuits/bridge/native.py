"""Exploratory base-model measurements through the pinned native decoder on a short worker."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .. import Row
from ..followups import LAYER, TRAIN, Key, predict
from ..hooks import residual


class LastOnly:
    """Keep the original blocks and compute the vocabulary scores only where the term check reads."""

    def __init__(self, model: Any) -> None:
        self.model = model.model
        self.run = model

    def __call__(self, ids: Any, *, use_cache: bool) -> Any:
        return self.run(ids, use_cache=use_cache, logits_to_keep=1)


def tokens(tokenizer: Any, text: str) -> Any:
    return tokenizer(text, add_special_tokens=True, return_tensors="pt").input_ids


def forward(model: Any, ids: Any, replacement: Any | None = None, *, cache: bool = False) -> tuple[Any, Any, Any]:
    """Record the complete layer 17 state and optionally change only its last position."""
    saved = []

    def capture(module: Any, args: Any, output: Any) -> Any:
        state = output[0] if isinstance(output, tuple) else output
        saved.append(state.clone())
        if replacement is None:
            return output
        state = state.clone()
        state[0, -1] = replacement
        return (state, *output[1:]) if isinstance(output, tuple) else state

    handle = model.model.layers[LAYER].register_forward_hook(capture)
    try:
        result = model(ids, use_cache=cache)
    finally:
        handle.remove()
    if len(saved) != 1:
        raise ValueError("Expected one visit to the chosen layer")
    return saved[0], result.logits[0, -1].float().softmax(-1), result.past_key_values


def training_states(model: Any, tokenizer: Any, data: dict[str, Row]) -> dict[str, Row]:
    """Capture the original post-block output. No later block or vocabulary scores are needed."""
    layers = model.model.layers
    saved = []

    def capture(module: Any, args: Any, output: Any) -> None:
        state = output[0] if isinstance(output, tuple) else output
        saved.append(state[0, -1].float().clone())

    handle = layers[LAYER].register_forward_hook(capture)
    train: dict[str, Row] = {}
    try:
        model.model.layers = layers[:LAYER + 1]
        for c in TRAIN:
            train[c] = {}
            for a, text in data[c]["prompts"].items():
                model.model(tokens(tokenizer, text), use_cache=False)
                if len(saved) != 1:
                    raise ValueError("Expected one training state")
                train[c][a] = saved.pop()
    finally:
        model.model.layers = layers
        handle.remove()
    return train


def capture(model: Any, tokenizer: Any, text: str, key: Key) -> predict.Prompt:
    ids = tokens(tokenizer, text)
    states, ordinary, past = forward(model, ids, cache=True)
    return predict.Prompt(key, LAYER, ids, {residual(LAYER): states, "past": past}, ordinary)


@contextmanager
def remaining(model: Any) -> Iterator[None]:
    """Use Gemma's own masks, rotary positions, final norm and soft cap from the saved site."""
    layers = model.model.layers
    kinds = list(model.config.layer_types)
    start = LAYER + 1
    # The native model picks a mask by local index. The original blocks keep their cache indices.
    if (len(layers) != 26 or len(kinds) != len(layers) or kinds[start:] != kinds[:len(layers)-start]
            or [layer.self_attn.layer_idx for layer in layers] != list(range(26))):
        raise ValueError("Unrecognized decoder or attention mask order")
    model.model.layers = layers[start:]
    try:
        yield
    finally:
        model.model.layers = layers


def individual(model: Any, ids: Any, layer: int, vector: Any) -> Any:
    if layer != LAYER:
        raise ValueError("Unexpected site")
    return forward(model, ids, vector)[1]


def packed(model: Any, prompt: predict.Prompt, variants: dict[str, Any]) -> Any:
    """Cache only positions strictly before the last one. The cache is used once per prompt."""
    import torch

    past = prompt.cache.pop("past")
    if not 0 < prompt.position < model.config.sliding_window - 1:
        raise ValueError("Cannot crop this prompt safely")
    past.crop(prompt.position)
    if any(past.get_seq_length(i) != prompt.position for i in range(26)):
        raise ValueError("Unexpected prefix length")
    vectors = torch.stack([prompt.vector, *variants.values()])[:, None, :]
    if vectors.dtype != torch.bfloat16:
        raise ValueError("Unexpected state precision")
    past.batch_repeat_interleave(len(vectors))
    with remaining(model):
        output = model(inputs_embeds=vectors, past_key_values=past, use_cache=True, logits_to_keep=1)
    return output.logits[:, -1].float().softmax(-1)


def serial(model: Any, prompt: predict.Prompt, variants: dict[str, Any]) -> list[Any]:
    """In an individual replay every position passes through the last eight layers again."""
    results = []
    with remaining(model):
        for vector in (prompt.vector, *variants.values()):
            state = prompt.cache[residual(LAYER)].clone()
            state[0, -1] = vector
            result = model(inputs_embeds=state, use_cache=False)
            results.append(result.logits[0, -1].float().softmax(-1))
    return results
