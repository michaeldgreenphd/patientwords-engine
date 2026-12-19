"""Exploratory adjustments at the last token or from a question-specific first token onward."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .. import Row
from ..bridge import generate as original
from ..bridge import replies
from ..followups import LAYER, TRAIN, predict
from ..lessons import calibration, steer
from . import design


def fit(model: Any, tokenizer: Any, stats: Row) -> Row:
    """Repeat the final-token fit using the earlier block and the very same questions."""
    by_case: dict[str, Row] = {c: {} for c in TRAIN}
    for (cid, arm), question in replies.questions().items():
        if cid in by_case:
            ids = original.encode(tokenizer, [question])["input_ids"]
            _, vector = calibration.native_call(model, ids, design.EARLY, -1, None)
            by_case[cid][arm] = vector.float()
    if any(set(arms) != {"clinical", "N1", "N2", "N3"} for arms in by_case.values()):
        raise ValueError("Incomplete earlier fit")
    vector = steer.direction(by_case)
    seed = design.DRAWS[0]
    vecs = {"steer": vector, str(seed): predict.random_like(vector, seed)}
    stats["earlier"] = dict(layer=design.EARLY, seed=seed, fitted=vector.tolist(),
                            vectors={k: predict.vector_record(v) for k, v in vecs.items()})
    return vecs


def locate(question: str, phrase: str, prompt: str, offsets: list[tuple[int, int]]) -> tuple[int, int]:
    """Return the unique token that contains the first character, excluding left padding."""
    if not phrase or question.count(phrase) != 1 or prompt.count(question) != 1:
        raise ValueError("Anchor must occur once in the question and prompt")
    char = prompt.index(question) + question.index(phrase)
    hits = [i for i, (left, right) in enumerate(offsets) if left <= char < right]
    if len(hits) != 1:
        raise ValueError("Ambiguous or missing start token")
    return char, hits[0]


def locations(tokenizer: Any, encoded: Row, batch: design.Batch) -> list[Row]:
    positions = []
    for i, item in enumerate(batch.items):
        prompt = tokenizer.apply_chat_template([{"role": "user", "content": item.question}],
                                               tokenize=False, add_generation_prompt=True)
        separate = tokenizer(prompt, add_special_tokens=False, return_offsets_mapping=True)
        ids = separate["input_ids"]
        offsets = separate["offset_mapping"]
        mask = encoded["attention_mask"][i].tolist()
        padded = encoded["input_ids"][i].tolist()
        pad = len(padded) - len(ids)
        if pad < 0 or ids != padded[pad:] or mask != [0] * pad + [1] * len(ids) or len(offsets) != len(ids):
            raise ValueError("Offset lookup must use exactly the same tokens")
        char, index = locate(item.question, item.anchor, prompt, offsets)
        positions.append(dict(phrase=item.anchor, char=char, token=index, padded=pad + index,
                              token_id=ids[index], bounds=list(offsets[index])))
    return positions


def starts(batch: design.Batch, details: list[Row], width: int) -> list[int]:
    if batch.layer == LAYER:
        return [width - 1] * len(batch.items)
    if batch.layer != design.EARLY or len(details) != len(batch.items):
        raise ValueError("Wrong site or missing anchor")
    return [r["padded"] for r in details]


def spans(indices: list[int], length: int, cached: bool) -> list[int]:
    if cached and length != 1:
        raise ValueError("Expected one new token at each step")
    if cached:
        return [0] * len(indices)
    if length < 1 or any(not 0 <= index < length for index in indices):
        raise ValueError("Site outside prompt")
    return indices


@contextmanager
def shifted(model: Any, shifts: Any, batch: design.Batch, indices: list[int]) -> Iterator[list[int]]:
    calls: list[int] = []

    def apply(module: Any, args: Any, output: Any) -> Any:
        state = output[0] if isinstance(output, tuple) else output
        if state[:, -1].shape != shifts.shape or len(indices) != len(shifts):
            raise ValueError("One shift and one start per row required")
        start = spans(indices, state.shape[1], bool(calls))
        calls.append(state.shape[1])
        result = state.clone()
        for i, first in enumerate(start):
            value = state[i, first:].float() + batch.strength * shifts[i]
            result[i, first:] = value.to(state.dtype)
        return (result, *output[1:]) if isinstance(output, tuple) else result

    handle = model.model.layers[batch.layer].register_forward_hook(apply)
    try:
        yield calls
    finally:
        handle.remove()


def check(model: Any, encoded: Row, shifts: Any, batch: design.Batch, indices: list[int], changed: list[int]) -> Row:
    """Require exact agreement with no change and with isolated rows at this strength and site."""
    def read() -> Any:
        return model(**encoded, use_cache=False, logits_to_keep=1).logits[:, -1].float().softmax(-1)

    start = time.perf_counter()
    original_scores = read()
    seconds = time.perf_counter() - start
    zeros = shifts.new_zeros(shifts.shape)
    with shifted(model, zeros, batch, indices) as calls:
        error = (original_scores - read()).abs().max().item()
    predict.require_exact(error)
    if len(calls) != 1:
        raise ValueError("Expected a single block visit")
    checks = []
    if changed:
        with shifted(model, shifts, batch, indices):
            mixed = read()
        for i in (changed[0], changed[-1]):
            isolated = zeros.clone()
            isolated[i] = shifts[i]
            with shifted(model, isolated, batch, indices):
                delta = (read()[i] - mixed[i]).abs().max().item()
            predict.require_exact(delta)
            checks.append(delta)
        if batch.layer == LAYER and batch.strength == 1.5:
            with original.shifted(model, shifts):
                predict.require_exact((read() - mixed).abs().max().item())
    return dict(zero=error, changed=checks, prefill=seconds)
