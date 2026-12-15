"""Reuse only unchanged computation in exploratory interventions, after numerical checks."""

from __future__ import annotations

import time
from typing import Any

from . import Case, Row, prompts
from .hooks import Hook, copy_state, residual, token_span
from .readout import output


def finish(model: Any, states: Any) -> Any:
    """Apply the model's own final normalization, vocabulary projection and soft cap."""
    return output(model.run_with_hooks(states[:, -1:].contiguous(), start_at_layer=model.cfg.n_layers,
                                       fwd_hooks=[]))


def forward(model: Any, inputs: Any, hooks: list[Hook], start: int | None = None) -> Any:
    kwargs: Row = {} if start is None else {"start_at_layer": start}
    if getattr(model, "wording_last_only", False):
        states = model.run_with_hooks(inputs, fwd_hooks=hooks, stop_at_layer=model.cfg.n_layers, **kwargs)
        return finish(model, states)
    return output(model.run_with_hooks(inputs, fwd_hooks=hooks, **kwargs))


def replace(model: Any, changed: Any, state: Any, layer: int, patch: Hook) -> Any:
    """Post-block data are available exactly at the site. Never edit the saved base tensor."""
    if not getattr(model, "wording_resume", False):
        return forward(model, changed, [patch])
    name, write = patch
    if name != residual(layer):
        raise ValueError("Mismatched residual site")
    updated = write(state[name].clone())
    return forward(model, updated, [], layer + 1)


def benchmark(model: Any, case: Case) -> Row:
    """Compare resumed and last-position readouts with unmodified full forwards on real inputs."""
    ref, changed, _ = prompts(case, 1)
    ta, tb = model.to_tokens(ref), model.to_tokens(changed)
    src = token_span(model, case, 1, case["clinical"], ta)[-1]
    dst = token_span(model, case, 1, case["patient"], tb)[-1]
    layers = (0, 12, 25)
    keys = [residual(layer) for layer in layers]
    _, original = model.run_with_cache(ta, names_filter=keys)
    _, state = model.run_with_cache(tb, names_filter=keys)
    results: Row = {}
    for i, layer in enumerate(layers):
        name = residual(layer)
        patch = copy_state(name, original, src if i == 1 else -1, dst if i == 1 else -1)
        start = time.perf_counter()
        full = forward(model, tb, [patch]).exp()
        elapsed = time.perf_counter() - start
        start = time.perf_counter()
        updated = patch[1](state[name].clone())
        end = model.run_with_hooks(updated, fwd_hooks=[], start_at_layer=layer + 1,
                                   stop_at_layer=model.cfg.n_layers)
        blocks = time.perf_counter() - start
        start = time.perf_counter()
        resumed = forward(model, end, [], model.cfg.n_layers).exp()
        resume_seconds = blocks + time.perf_counter() - start
        start = time.perf_counter()
        last = finish(model, end).exp()
        last_seconds = blocks + time.perf_counter() - start
        results[str(layer)] = dict(full_seconds=elapsed, resume_seconds=resume_seconds,
                                   last_seconds=last_seconds, resume_error=(full - resumed).abs().max().item(),
                                   last_error=(full - last).abs().max().item())
    print("Replay benchmarks", results, flush=True)
    return results
