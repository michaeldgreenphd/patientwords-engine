"""Perform exploratory head ranking, matched removals, and the optional route test."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from typing import Any

from . import COUNT, Case, Row, prompts
from .hooks import block, copy_state, heads, token_span
from .measure import cached, run
from .readout import Readout, compact
from .rules import SEED, Head, choose_heads, draws


def scores(read: Readout, a: Any, b: Any, patched: Any, *, reverse: bool) -> Row:
    remaining, value = read.effect(a, b, patched, reverse=reverse)
    return dict(metric="mass" if read.selected else "KL", gap=read.contrast(a, b),
                remaining=remaining, recovery=value)


def localize(model: Any, case: Case, control: Case, names: dict[str, list[str]],
             layers: list[int]) -> Iterator[Row]:
    """Rank once before measuring any knockout. Repeat the fixed removals on the control."""
    if not 1 <= len(layers) <= 6 or len(layers) != len(set(layers)):
        raise ValueError("Expected one to six distinct qualifying layers")
    read = Readout(model, case)
    values: dict[Head, list[float]] = defaultdict(list)
    width = model.cfg.n_heads
    sites = names["head"]
    for frame in range(1, COUNT + 1):
        ref, changed, _ = prompts(case, frame)
        ta, tb = model.to_tokens(ref), model.to_tokens(changed)
        a, state = cached(model, ta, [sites[layer] for layer in layers])
        b = run(model, tb)
        for layer in layers:
            for index in range(width):
                head = (layer, index)
                patched = run(model, tb, heads(sites, [head], state))
                row = scores(read, a, b, patched, reverse=False)
                if row["recovery"] is not None:
                    values[head].append(row["recovery"])
                yield dict(case=case["id"], source=case["id"], frame=frame, exploratory_test="rank",
                           draw=None, seed=SEED, heads=compact([head]), **row)
        print(case["id"], "rank frame", frame, flush=True)
    chosen = choose_heads(values, width)
    if not chosen:
        return
    sets = [chosen, *draws(chosen, width)]
    for source in (case, control):
        yield from test_sets(model, source, case["id"], sites, sets)


def test_sets(model: Any, source: Case, cid: str, sites: list[str], sets: list[list[Head]]) -> Iterator[Row]:
    read = Readout(model, source)
    for frame in range(1, len(source["rewordings"]) + 1):
        ref, changed, _ = prompts(source, frame)
        ta, tb = model.to_tokens(ref), model.to_tokens(changed)
        a, b = run(model, ta), run(model, tb)
        for draw, subset in enumerate(sets):
            knocked = run(model, ta, heads(sites, subset))
            yield dict(case=cid, source=source["id"], frame=frame, exploratory_test="knockout",
                       draw=draw, seed=SEED, heads=compact(subset), **scores(read, a, b, knocked, reverse=True))
        print(cid, source["id"], "knockout frame", frame, flush=True)


def routes(model: Any, source: Case, names: dict[str, list[str]],
           chosen: list[Head]) -> Iterator[Row]:
    """Isolate term input to last-position head outputs, keeping each other path unchanged."""
    read = Readout(model, source)
    layers = sorted({layer for layer, _ in chosen})
    sets = [chosen, *draws(chosen, model.cfg.n_heads)]
    inputs = names["input"]
    sites = names["head"]
    for frame in range(1, len(source["rewordings"]) + 1):
        ref, changed, _ = prompts(source, frame)
        ta, tb = model.to_tokens(ref), model.to_tokens(changed)
        a, original = cached(model, ta, [inputs[layer] for layer in layers])
        b = run(model, tb)
        span = token_span(model, source, frame, source["patient"], tb)
        via = {}
        for layer in layers:
            if source["kind"] == "insertion":
                edits = block(names, [layer], span)
            else:
                src = token_span(model, source, frame, source["clinical"], ta)[-1]
                edits = [copy_state(inputs[layer], original, src, span[-1])]
            with model.hooks(fwd_hooks=edits):
                _, state = cached(model, tb, [sites[layer]])
                via[sites[layer]] = state[sites[layer]]
        for draw, subset in enumerate(sets):
            patched = run(model, tb, heads(sites, subset, via))
            yield dict(case=source["id"], source=source["id"], frame=frame, exploratory_test="path",
                       draw=draw, seed=SEED, heads=compact(subset), **scores(read, a, b, patched, reverse=False))
