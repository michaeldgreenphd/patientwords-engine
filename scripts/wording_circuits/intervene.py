"""Independent exploratory patch runs, with checked reuse of the unchanged causal prefix."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from . import Row
from .hooks import residual
from .readout import Readout, divergence
from .replay import replace
from .transfer import SITES, SOURCES, Layout, alignment

# Both hooks at every layer were printed in the bfloat16 smoke job 152190417580.
KV = [(f"blocks.{i}.attn.hook_k", f"blocks.{i}.attn.hook_v") for i in range(26)]


@dataclass
class Arm:
    tokens: Any
    layout: Layout
    logp: Any
    state: Any


@dataclass
class Trial:
    target: Arm
    sources: tuple[Arm, Arm, Arm]
    site: str
    positions: Row

    @classmethod
    def at(cls, target: Arm, sources: tuple[Arm, Arm, Arm], site: str) -> Trial:
        return cls(target, sources, site, alignment(site, target.layout, (s.layout for s in sources)))

    def copy(self, state: Any, layer: int, index: int, offset: int = 0) -> Any:
        """Write one contiguous overlap. Never mutate the cached state."""
        label = SOURCES[index]
        src = self.positions[f"src_{label}"]
        n = self.positions[f"n_{label}"]
        dst = self.positions["dst"] - offset
        state[0, dst:dst + n] = self.sources[index].state[residual(layer)][0, src:src + n]
        return state

    def individual(self, model: Any, layer: int, index: int) -> Any:
        def write(state: Any, hook: Any = None) -> Any:
            return self.copy(state, layer, index)

        return replace(model, self.target.tokens, self.target.state, layer, (residual(layer), write))


def value(read: Readout, ref: Any, logp: Any) -> float:
    return read.mass(logp) if read.selected else divergence(ref, logp)


def shared_prefix(trial: Trial, entry: Callable[..., Any]) -> dict[int, Any]:
    """Use the changed run's pre-rotation keys and values strictly before the patch."""
    result = {}
    for layer, pair in enumerate(KV):
        # At the final position, layer i processes the 3*i independent earlier interventions.
        size = len(SOURCES) * (layer if trial.site == "final" else 1)
        if layer:
            tensors = [trial.target.state[k][:, :trial.positions["dst"]].expand(size, -1, -1, -1) for k in pair]
            result[layer] = entry(*tensors, frozen=True)
    return result


def batched(model: Any, trial: Trial, concat: Callable[..., Any], entry: Callable[..., Any],
            layers: list[int]) -> Iterator[tuple[int, Any]]:
    """Each batch row has exactly one patch. No row can attend to another row."""
    past = shared_prefix(trial, entry)
    cut = trial.positions["dst"]

    def changed_suffix(layer: int) -> Any:
        suffix = trial.target.state[residual(layer)][:, cut:]
        return concat([trial.copy(suffix.clone(), layer, i, cut) for i in range(len(SOURCES))])

    def score(end: Any) -> Any:
        logits = model.run_with_hooks(end[:, -1:].contiguous(), start_at_layer=26, fwd_hooks=[])
        return logits[:, -1, :].float().log_softmax(dim=-1)

    if trial.site == "final":
        # Only one token can still change. At each block, advance all earlier
        # trials by one block before introducing three fresh post-block copies.
        active = changed_suffix(0)
        for layer in range(1, 26):
            advanced = model.run_with_hooks(active, past_kv_cache=past, start_at_layer=layer,
                                            stop_at_layer=layer + 1, fwd_hooks=[])
            active = concat([advanced, changed_suffix(layer)])
        # Bound the memory needed for vocabulary projection.
        for layer in layers:
            first = layer * len(SOURCES)
            yield layer, score(active[first:first + len(SOURCES)])
    else:
        for layer in layers:
            end = model.run_with_hooks(changed_suffix(layer), past_kv_cache=past, start_at_layer=layer + 1,
                                       stop_at_layer=26, fwd_hooks=[])
            yield layer, score(end)


def fast_predictions(model: Any, trial: Trial, layers: list[int]) -> Iterator[tuple[int, Any]]:
    """The model stack is installed only in the hosted worker."""
    import torch
    from transformer_lens.cache.key_value_cache_entry import TransformerLensKeyValueCacheEntry

    yield from batched(model, trial, torch.cat, TransformerLensKeyValueCacheEntry, layers)


def compare(model: Any, trial: Trial, read: Readout, ref: Any) -> Row:
    """Check all three donor roles across early, middle and late interventions."""
    layers = [0, 12, SITES[trial.site][-1]]
    start = time.perf_counter()
    test = list(fast_predictions(model, trial, layers))
    seconds = time.perf_counter() - start
    if [layer for layer, _ in test] != layers:
        raise ValueError("Missing replay check")
    checks = []
    start = time.perf_counter()
    for index, (layer, batch) in enumerate(test):
        actual = batch[index]
        expected = trial.individual(model, layer, index)
        error = (actual.exp() - expected.exp()).abs().max().item()
        delta = abs(value(read, ref, actual) - value(read, ref, expected))
        checks.append(dict(layer=layer, donor=SOURCES[index], probability_error=error, readout_error=delta))
    return dict(enabled=all(max(c["probability_error"], c["readout_error"]) <= 1e-4 for c in checks),
                checks=checks, batch_seconds=seconds, individual_seconds=time.perf_counter() - start)


def predictions(model: Any, trial: Trial, read: Readout, ref: Any, checks: Row) -> Iterator[tuple[int, Row]]:
    """Use a checked shortcut per site, otherwise repeat the original scalar procedure."""
    site = trial.site
    if site not in checks:
        check: Row = dict(enabled=False, reason="No verified prefix cache")
        if getattr(model, "wording_prefix", False):
            try:
                check = compare(model, trial, read, ref)
            except (ImportError, AttributeError, TypeError, RuntimeError, ValueError, AssertionError) as exc:
                # The original replay remains available on machines that lack cache support.
                check = dict(enabled=False, reason=type(exc).__name__)
                print("Prefix check unavailable", site, type(exc).__name__, flush=True)
        checks[site] = check
        print("Replay check", site, check, flush=True)
    layers = list(SITES[site])
    if checks[site]["enabled"]:
        for layer, batch in fast_predictions(model, trial, layers):
            yield layer, {key: value(read, ref, batch[i]) for i, key in enumerate(SOURCES)}
    else:
        for layer in layers:
            yield layer, {key: value(read, ref, trial.individual(model, layer, i))
                          for i, key in enumerate(SOURCES)}
