"""Run exploratory measurements of the screen and single-layer interventions."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from scripts.activation_patch import resolve_layer_ids

from . import CONTROL, COUNT, DATA, Case, Row, prompts
from .hooks import Hook, block, copy_state, filler_tokens, residual, token_span
from .readout import Readout, compact, output
from .replay import finish, forward, replace
from .rules import recovery


def run(model: Any, tokens: Any, hooks: list[Hook] | None = None) -> Any:
    return forward(model, tokens, hooks or [])


def cached(model: Any, tokens: Any, names: list[str]) -> tuple[Any, Any]:
    if getattr(model, "wording_last_only", False):
        end, state = model.run_with_cache(tokens, names_filter=names, stop_at_layer=model.cfg.n_layers)
        return finish(model, end), state
    logits, state = model.run_with_cache(tokens, names_filter=names)
    return output(logits), state


def screen_case(model: Any, case: Case) -> Iterator[Row]:
    read = Readout(model, case)
    for frame in range(1, COUNT + 1):
        tokens = [model.to_tokens(s) for s in prompts(case, frame)]
        values = [run(model, t) for t in tokens]
        yield dict(case=case["id"], frame=frame, lengths=compact([len(t[0]) for t in tokens]),
                   **read.screen(*values))
        print(case["id"], "screen frame", frame, flush=True)


def layer_case(model: Any, case: Case, bank: dict[str, Case], names: dict[str, list[str]],
               windows: bool = True) -> Iterator[Row]:
    """Copy each reference or unrelated state into a fresh run on the changed prompt."""
    read = Readout(model, case)
    barrier = case["kind"] == "insertion"
    unrelated = bank["D16" if case["id"] == CONTROL else CONTROL]
    options = json.loads((DATA / "cases.json").read_text(encoding="utf-8"))["fillers"]
    layers = resolve_layer_ids(None, model.cfg.n_layers)
    keys = [residual(i) for i in layers]
    for frame in range(1, COUNT + 1):
        ref, changed, _ = prompts(case, frame)
        ta, tb = model.to_tokens(ref), model.to_tokens(changed)
        tu = model.to_tokens(prompts(unrelated, frame)[0])
        a, clean = cached(model, ta, keys)
        b, state = cached(model, tb, keys)
        _, other = cached(model, tu, keys)
        gap = read.contrast(a, b)
        span = token_span(model, case, frame, case["patient"], tb)
        base = dict(case=case["id"], frame=frame, metric="mass" if read.selected else "KL", gap=gap,
                    ref_mass=read.mass(a) if read.selected else None,
                    changed_mass=read.mass(b) if read.selected else None,
                    unrelated=unrelated["id"], changed_span=compact(span),
                    filler=None, filler_gap=None, filler_effect=None)
        sites = [("final", len(ta[0]) - 1, len(tb[0]) - 1, len(tu[0]) - 1)]
        if barrier:
            filler, tf = filler_tokens(model, case, frame, tb, span, options)
            filler_gap = read.contrast(a, run(model, tf))
            base.update(filler=filler, filler_gap=filler_gap, filler_effect=recovery(gap, filler_gap))
        else:
            src = token_span(model, case, frame, case["clinical"], ta)[-1]
            ctrl = token_span(model, unrelated, frame, unrelated["clinical"], tu)[-1]
            sites.append(("term", src, span[-1], ctrl))

        for site, src, dst, ctrl in sites:
            for layer in layers:
                key = keys[layer]
                patched = replace(model, tb, state, layer, copy_state(key, clean, src, dst))
                control = replace(model, tb, state, layer, copy_state(key, other, ctrl, dst))
                remaining, value = read.effect(a, b, patched)
                control_gap, comparison = read.effect(a, b, control)
                yield dict(**base, site=site, layer=layer, src=src, dst=dst, ctrl=ctrl,
                           remaining=remaining, recovery=value, control_remaining=control_gap, control=comparison)

        if barrier:
            ranges = [(0, 25)] + ([(0, 8), (9, 17), (18, 25)] if windows else [])
            for start, end in ranges:
                hooks = block(names, range(start, end + 1), span)
                remaining, value = read.effect(a, b, run(model, tb, hooks))
                yield dict(**base, site="attention", layer=f"{start}-{end}", src=None, dst=len(tb[0]) - 1,
                           ctrl=None, remaining=remaining, recovery=value, control_remaining=None, control=None)
        print(case["id"], "layer frame", frame, flush=True)
