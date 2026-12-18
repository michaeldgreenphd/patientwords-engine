"""Exploratory checks on the last term token. Keep both donor contrasts and a self-copy."""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

from .. import COUNT, Row, cases, prompts
from ..hooks import copy_state, residual, token_span
from ..measure import cached, run
from ..readout import divergence, output
from ..rules import VOTES
from ..transfer import donor, effects

CASES = ("D15", "I20")
FIELDS = ("layer ref_pos dst same_pos clean_pos corrupt_pos donor gap same clean corrupt "
          "recovery specific self_error").split()


@dataclass
class State:
    tokens: Any
    position: int
    vector: Any
    logp: Any


def ordered() -> list[tuple[str, str]]:
    return [(cid, str(i)) for cid in CASES for i in range(1, COUNT + 1)]


def native_call(model: Any, tokens: Any, layer: int, dst: int, source: State | None) -> tuple[Any, Any]:
    """Use a temporary decoder block hook. Some releases wrap the state in a tuple."""
    captured = []

    def at_site(module: Any, args: Any, result: Any) -> Any:
        state = result[0] if isinstance(result, tuple) else result
        captured.append(state[0, dst].clone())
        if source is not None:
            state = state.clone()
            state[0, dst] = source.vector
            return (state, *result[1:]) if isinstance(result, tuple) else state
        return result

    handle = model.model.layers[layer].register_forward_hook(at_site)
    try:
        logp = output(model(tokens, use_cache=False).logits)
    finally:
        handle.remove()
    if len(captured) != 1:
        raise ValueError("Expected exactly one visit to the requested block")
    return logp, captured[0]


def capture(model: Any, tokenizer: Any, case: Row, frame: int, layer: int,
            native: bool) -> tuple[State, State]:
    pair = []
    for text, term in zip(prompts(case, frame)[:2], ("clinical", "patient"), strict=True):
        tokens = (tokenizer(text, add_special_tokens=True, return_tensors="pt").input_ids
                  if native else model.to_tokens(text))
        pos = token_span(SimpleNamespace(tokenizer=tokenizer), case, frame, case[term], tokens)[-1]
        if native:
            logp, vector = native_call(model, tokens, layer, pos, None)
        else:
            logp, cache = cached(model, tokens, [residual(layer)])
            vector = cache[residual(layer)][0, pos].clone()
        pair.append(State(tokens, pos, vector, logp))
    return pair[0], pair[1]


def measure(model: Any, tokenizer: Any, remaining: list[tuple[str, str]], native: bool) -> Iterator[Row]:
    layer = 0
    name = residual(layer)
    bank = cases()
    for cid in CASES:
        pool: dict[int, tuple[State, State]] = {}

        def get(i: int) -> tuple[State, State]:
            if i not in pool:
                pool[i] = capture(model, tokenizer, bank[cid], i, layer, native)
            return pool[i]

        for key, arm in remaining:
            if key != cid:
                continue
            f = int(arm)
            ref, dst = get(f)
            clean, corrupt = get(donor(f))

            def predict(src: State) -> Any:
                if native:
                    return native_call(model, dst.tokens, layer, dst.position, src)[0]
                cache = {name: [[src.vector]]}
                return run(model, dst.tokens, [copy_state(name, cache, 0, dst.position)])

            gap = divergence(ref.logp, dst.logp)
            values = {label: divergence(ref.logp, predict(src))
                      for label, src in zip(("same", "clean", "corrupt"), (ref, clean, corrupt), strict=True)}
            error = (dst.logp.exp() - predict(dst).exp()).abs().max().item()
            yield dict(case=cid, arm=arm, layer=layer, ref_pos=ref.position, dst=dst.position,
                       same_pos=ref.position, clean_pos=clean.position, corrupt_pos=corrupt.position,
                       donor=donor(f), gap=gap, self_error=error, **values, **effects("KL", gap, None, **values))


def check(rows: list[Row], layer: int = 0) -> None:
    for row in rows:
        gap = float(row["gap"])
        values = {k: float(row[k]) for k in ("same", "clean", "corrupt")}
        if (int(row["layer"]) != layer or int(row["donor"]) != donor(int(row["arm"]))
                or row["same_pos"] != row["ref_pos"]
                or any(int(row[k]) < 0 for k in FIELDS[1:6])
                or not all(0 <= v < math.inf for v in (gap, *values.values(), float(row["self_error"])))):
            raise ValueError("Invalid calibration inputs")
        for k, expected in effects("KL", gap, None, **values).items():
            if (row[k] in ("", None) if expected is None else
                    row[k] not in ("", None) and float(row[k]) == expected):
                continue
            raise ValueError("Invalid recovery calculation")


def passes(rows: list[Row], layer: int = 0) -> bool:
    check(rows, layer)
    if [(r["case"], str(r["arm"])) for r in rows] != ordered():
        return False
    sample = [r for r in rows if r["case"] == CASES[0]]
    return max(float(r["self_error"]) for r in rows) <= 1e-4 and all(
        sum(float(r[k]) >= limit for r in sample if r[k] not in ("", None)) >= VOTES
        for k, limit in (("recovery", 0.5), ("specific", 0.25)))
