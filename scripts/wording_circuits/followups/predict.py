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


class Mismatch(ValueError):
    """An untrusted optimized prediction, never an acceptable tolerance."""

    def __init__(self, error: float) -> None:
        self.error = error
        super().__init__(f"Final-position probabilities differed by {error!r}")


def require_exact(error: float) -> None:
    if error != 0:
        raise Mismatch(error)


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


def packed(model: Any, prompt: Prompt, variants: dict[str, Any]) -> Any:
    """Use one shared prefix for all replacements at this prompt's last position."""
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
    return probs


def serial(model: Any, prompt: Prompt, variants: dict[str, Any]) -> list[Any]:
    """Replay the entire sequence through all remaining layers, one intervention at a time."""
    results = []
    for vector in (prompt.vector, *variants.values()):
        state = prompt.cache[residual(prompt.layer)].clone()
        state[0, -1] = vector
        logits = model.run_with_hooks(state, start_at_layer=prompt.layer + 1, fwd_hooks=[])
        results.append(logits[0, -1].float().softmax(-1))
    return results


@dataclass(frozen=True)
class Backend:
    """Let the native decoder use exactly the same rejection, replay and readout rules."""

    tokenizer: Any
    packed: Callable[[Any, Prompt, dict[str, Any]], Any]
    serial: Callable[[Any, Prompt, dict[str, Any]], list[Any]]
    individual: Callable[[Any, Any, int, Any], Any]


def verify(model: Any, prompt: Prompt, variants: dict[str, Any], probs: Any, crosscheck: bool,
           backend: Backend | None = None) -> tuple[float, list[Row]]:
    """No readings leave this function until all requested comparisons succeed."""
    error = (probs[0] - prompt.probabilities).abs().max().item()
    require_exact(error)
    passed = []
    if crosscheck and variants:
        names = ["base", *variants]
        for name in dict.fromkeys((names[1], names[-1])):
            run = backend.individual if backend else individual
            ordinary = run(model, prompt.tokens, prompt.layer, variants[name])
            delta = (probs[names.index(name)] - ordinary).abs().max().item()
            require_exact(delta)
            passed.append(dict(prompt=list(prompt.key), variant=name, error=delta))
    return error, passed


def batch(model: Any, prompt: Prompt, variants: dict[str, Any], ids: list[int],
          checks: list[Row] | None = None, *, discarded: list[Row] | None = None,
          backend: Backend | None = None) -> list[Row]:
    """Discard every member of a failed batch. An inexact individual replay stops the worker."""
    probs = (backend.packed if backend else packed)(model, prompt, variants)
    try:
        error, passed = verify(model, prompt, variants, probs, checks is not None, backend)
    except Mismatch as exc:
        if discarded is None or not math.isfinite(exc.error):
            raise
        note = dict(prompt=list(prompt.key), variants=list(variants), rejected_error=exc.error)
        discarded.append(note)
        del probs
        probs = (backend.serial if backend else serial)(model, prompt, variants)
        error, passed = verify(model, prompt, variants, probs, True, backend)
        note.update(serial_checks=passed, serial_zero=error)
    if checks is not None:
        checks.extend(passed)
    names = ["base", *variants]
    result = []
    for name, values in zip(names, probs, strict=True):
        info = states.label(backend.tokenizer if backend else model.tokenizer, values, ids)
        result.append(dict(case=prompt.key[0], arm=prompt.key[1], variant=name, layer=prompt.layer,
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


def check_replays(records: list[Row], allowed: dict[Key, list[list[str]]]) -> None:
    """Verify that every rejected batch was wholly replaced and rechecked."""
    seen = set()
    for item in records:
        key = tuple(item["prompt"])
        names = item["variants"]
        first_last = list(dict.fromkeys((names[0], names[-1]))) if names else []
        identity = key, tuple(names)
        if (names not in allowed.get(key, []) or identity in seen or not 0 < item["rejected_error"] < math.inf
                or item["serial_zero"] != 0 or item["serial_checks"] != [
                    dict(prompt=list(key), variant=v, error=0.0) for v in first_last]):
            raise ValueError("Unexpected or unchecked individual replay")
        seen.add(identity)
