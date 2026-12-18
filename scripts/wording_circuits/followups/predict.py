"""Exploratory final-token changes. Earlier tokens never see the intervention."""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .. import Row
from ..hooks import residual
from ..intervene import KV
from ..lessons import states
from ..readout import compact
from . import Key


def stamp(vector: Any) -> str:
    return hashlib.sha256(vector.contiguous().numpy().tobytes()).hexdigest()


def random_like(vector: Any, seed: int) -> Any:
    import torch

    sample = torch.randn(vector.shape, generator=torch.Generator().manual_seed(seed))
    return sample * (vector.norm() / sample.norm())


def require_exact(error: float) -> None:
    if error != 0:
        raise ValueError(f"Final-position probabilities differed by {error!r}")


def individual(model: Any, tokens: Any, layer: int, vector: Any) -> Any:
    """Cross-check the optimized path with a single full-prompt hook."""
    calls = []

    def write(state: Any, hook: Any = None) -> Any:
        calls.append(1)
        result = state.clone()
        result[0, -1] = vector
        return result

    logits = model.run_with_hooks(tokens, fwd_hooks=[(residual(layer), write)])
    if len(calls) != 1:
        raise ValueError("Expected one intervention")
    return logits[0, -1].float().softmax(-1)


def prefix(cache: Any, layer: int, size: int, entry: Callable[..., Any]) -> dict[int, Any]:
    """Replicate only keys and values strictly before the last token, as in intervene.batched."""
    past = {}
    for i in range(layer + 1, len(KV)):
        keys, values = [cache[name][:, :-1].expand(size, -1, -1, -1) for name in KV[i]]
        past[i] = entry(keys, values, frozen=True)
    return past


@dataclass
class Prompt:
    key: Key
    layer: int
    tokens: Any
    cache: Any
    probabilities: Any

    @property
    def vector(self) -> Any:
        return self.cache[residual(self.layer)][0, -1]

    @property
    def position(self) -> int:
        return self.tokens.shape[1] - 1


def capture(model: Any, text: str, key: Key, layer: int) -> Prompt:
    names = [residual(layer)] + [k for pair in KV[layer + 1:] for k in pair]
    tokens = model.to_tokens(text)
    logits, cache = model.run_with_cache(tokens, names_filter=names)
    return Prompt(key, layer, tokens, cache, logits[0, -1].float().softmax(-1))


def batch(model: Any, prompt: Prompt, variants: dict[str, Any], ids: list[int],
          checks: list[Row] | None = None) -> list[Row]:
    """Compare all vocabulary probabilities before reporting any intervention on this prompt."""
    import torch
    from transformer_lens.cache.key_value_cache_entry import TransformerLensKeyValueCacheEntry

    names = ["base", *variants]
    vectors = torch.stack([prompt.vector, *variants.values()])[:, None, :]
    if vectors.dtype != torch.bfloat16 or "base" in variants:
        raise ValueError("Unexpected state precision or duplicate baseline")
    layer = prompt.layer
    past = prefix(prompt.cache, layer, len(names), TransformerLensKeyValueCacheEntry)
    end = model.run_with_hooks(vectors, past_kv_cache=past, start_at_layer=layer + 1,
                               stop_at_layer=26, fwd_hooks=[])
    logits = model.run_with_hooks(end[:, -1:].contiguous(), start_at_layer=26, fwd_hooks=[])
    probs = logits[:, -1].float().softmax(-1)
    if probs.shape != (len(names), prompt.probabilities.numel()):
        raise ValueError("Missing independent predictions")
    error = (probs[0] - prompt.probabilities).abs().max().item()
    require_exact(error)
    if checks is not None:
        for name in dict.fromkeys((names[1], names[-1])):
            ordinary = individual(model, prompt.tokens, layer, variants[name])
            delta = (probs[names.index(name)] - ordinary).abs().max().item()
            checks.append(dict(prompt=list(prompt.key), variant=name, error=delta))
            require_exact(delta)
    result = []
    for name, values in zip(names, probs, strict=True):
        info = states.label(model.tokenizer, values, ids)
        result.append(dict(case=prompt.key[0], arm=prompt.key[1], variant=name, layer=layer,
                           position=prompt.position, self_error=error, leader_id=int(values.argmax().item()),
                           detail=compact({}), **info))
    return result


def check_read(row: Row, ids: list[int]) -> None:
    import json

    starts = json.loads(row["starts"])
    if (len(starts) != 4 or not all(0 <= x <= 1 for x in starts) or sum(starts[:3]) != float(row["mass"])
            or not 0 <= float(row["mass"]) <= 1.000001 or int(row["position"]) < 0
            or int(row["leader_id"]) < 0 or int(row["tie"]) not in (0, 1) or not row["leader"]
            or int(row["in_group"]) != int(int(row["leader_id"]) in ids[:3])):
        raise ValueError("Unexpected base or changed reading")
    require_exact(float(row["self_error"]))


def vector_record(vector: Any) -> Row:
    norm = vector.norm().item()
    if not 0 < norm < math.inf:
        raise ValueError("Invalid direction")
    return dict(norm=norm, sha256=stamp(vector))
