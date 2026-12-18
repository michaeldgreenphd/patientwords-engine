"""Exploratory native chat generation. Apply the same row's change once per decoding step."""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .. import Row
from ..followups import LAYER, TRAIN, predict, stability
from ..lessons import calibration, steer
from . import RULE, replies


@contextmanager
def shifted(model: Any, shifts: Any) -> Iterator[list[int]]:
    calls = []

    def edit(module: Any, args: Any, output: Any) -> Any:
        state = output[0] if isinstance(output, tuple) else output
        if state[:, -1].shape != shifts.shape or (calls and state.shape[1] != 1):
            raise ValueError("Expected one final position per reply and cached single-token steps")
        calls.append(state.shape[1])
        changed = state.clone()
        changed[:, -1] = (state[:, -1].float() + stability.STRENGTH * shifts).to(state.dtype)
        return (changed, *output[1:]) if isinstance(output, tuple) else changed

    handle = model.model.layers[LAYER].register_forward_hook(edit)
    try:
        yield calls
    finally:
        handle.remove()


def encode(tokenizer: Any, texts: list[str]) -> Row:
    prompts = [tokenizer.apply_chat_template([{"role": "user", "content": text}],
                                             tokenize=False, add_generation_prompt=True) for text in texts]
    tokens = tokenizer(prompts, add_special_tokens=False, padding=True, return_tensors="pt")
    return {k: tokens[k] for k in ("input_ids", "attention_mask")}


def fit(model: Any, tokenizer: Any, draws: list[int], stats: Row) -> dict[str, Any]:
    training: dict[str, Row] = {cid: {} for cid in TRAIN}
    for (cid, arm), text in replies.questions().items():
        if cid in training:
            ids = encode(tokenizer, [text])["input_ids"]
            _, v = calibration.native_call(model, ids, LAYER, -1, None)
            training[cid][arm] = v.float()
    if any(set(arms) != {"clinical", "N1", "N2", "N3"} for arms in training.values()):
        raise ValueError("Wrong training prompts")
    vector = steer.direction(training)
    vectors = {"steer": vector, **{str(s): predict.random_like(vector, s) for s in draws}}
    stats.update(action_sha256=RULE, seeds=draws, strength=stability.STRENGTH,
                 vectors={k: predict.vector_record(v) for k, v in vectors.items()})
    return {"base": vector.new_zeros(vector.shape), **vectors}


def check(model: Any, batch: Row, shifts: Any, changed: list[int]) -> Row:
    """Use ordinary full native forwards, with identical left padding in both comparisons."""
    def read() -> Any:
        return model(**batch, use_cache=False, logits_to_keep=1).logits[:, -1].float().softmax(-1)

    start = time.perf_counter()
    ordinary = read()
    seconds = time.perf_counter() - start
    zeros = shifts.new_zeros(shifts.shape)
    with shifted(model, zeros) as calls:
        error = (ordinary - read()).abs().max().item()
    predict.require_exact(error)
    if len(calls) != 1:
        raise ValueError("Expected one zero addition")
    checks = []
    if changed:
        with shifted(model, shifts):
            mixed = read()
        for index in (changed[0], changed[-1]):
            single = zeros.clone()
            single[index] = shifts[index]
            with shifted(model, single):
                delta = (read()[index] - mixed[index]).abs().max().item()
            predict.require_exact(delta)
            checks.append(delta)
    return dict(zero=error, changed=checks, prefill=seconds)


def replay_speed(model: Any, ids: Any, mask: Any, shifts: Any) -> float:
    """Time cached forwards on copies of the four recorded sequences. Decode no new reply."""
    import torch

    repeats = replies.WIDTH // len(ids)
    extra = ids.shape[1] - mask.shape[1]
    steps = min(48, extra)
    full = torch.cat([mask, mask.new_ones((len(mask), extra))], dim=1).repeat(repeats, 1)
    inputs = ids.repeat(repeats, 1)
    start = inputs.shape[1] - steps
    with shifted(model, shifts.repeat(repeats, 1)):
        cache = model(input_ids=inputs[:, :start], attention_mask=full[:, :start],
                      use_cache=True, logits_to_keep=1).past_key_values
        clock = time.perf_counter()
        for j in range(start, inputs.shape[1]):
            cache = model(input_ids=inputs[:, j:j+1], attention_mask=full[:, :j+1],
                          past_key_values=cache, use_cache=True, logits_to_keep=1).past_key_values
        return (time.perf_counter() - clock) / steps


def measure(model: Any, tokenizer: Any, stats: Row, draws: list[int]) -> Iterator[Row]:
    import torch

    stage = stats["stage"]
    tokenizer.padding_side = "left"
    stop = model.generation_config.eos_token_id
    turn = tokenizer.convert_tokens_to_ids("<end_of_turn>")
    if tokenizer.pad_token_id is None or turn is None or turn == tokenizer.unk_token_id:
        raise ValueError("Missing end of turn or padding")
    endings = list(dict.fromkeys([*(stop if isinstance(stop, list) else [stop]), turn]))
    if any(type(i) is not int for i in endings):
        raise ValueError("Missing end of sequence")
    stats.update(turn=turn, endings=endings, batches=[])
    vectors = fit(model, tokenizer, draws, stats)
    keys = replies.order(stage, draws)
    questions = replies.questions()
    for offset in range(0, len(keys), replies.WIDTH):
        selected = keys[offset:offset + replies.WIDTH]
        texts = [questions[c, a] for c, a, _ in selected]
        batch = encode(tokenizer, texts)
        n = batch["input_ids"].shape[1]
        if n + replies.LIMIT > model.config.max_position_embeddings:
            raise ValueError("Request would exceed context")
        shifts = torch.stack([vectors[v] for _, _, v in selected])
        to_check = [i for i, (_, _, v) in enumerate(selected) if v != "base"] if offset == 0 else []
        if stage == "timing":
            stats["before_generation"] = time.time() - (int(os.environ["STOP_INFERENCE_AT"]) + 90 - stats["timeout"] * 60)
        record = check(model, batch, shifts, to_check)
        print(f"Decoding {len(selected)} replies at offset {offset}", flush=True)
        start = time.perf_counter()
        with shifted(model, shifts) as calls:
            output = model.generate(**batch, num_beams=1, do_sample=False, max_new_tokens=replies.LIMIT,
                                    use_cache=True, pad_token_id=tokenizer.pad_token_id, eos_token_id=endings,
                                    return_dict_in_generate=False)
        record.update(seconds=time.perf_counter() - start, size=len(selected), calls=len(calls))
        if not calls or calls[0] != n or len(calls) != output.shape[1] - n:
            raise ValueError("Missed or duplicated generation step")
        stats["batches"].append(record)
        lengths = batch["attention_mask"].sum(dim=1).tolist()
        for key, text, size, response in zip(selected, texts, lengths, output[:, n:].tolist(), strict=True):
            yield dict(case=key[0], arm=key[1], variant=key[2], split=replies.split(key[0]),
                       question=text, input_length=size, position=size - 1, layer=LAYER,
                       self_error=record["zero"], detail="{}", **replies.decode(response, endings, tokenizer))
        if stage == "timing":
            # Only timing uses repeated rows. Compare the widths without generating any extra replies.
            expanded = {k: v.repeat(replies.WIDTH // len(selected), 1) for k, v in batch.items()}
            clock = time.perf_counter()
            model(**expanded, use_cache=False, logits_to_keep=1)
            prefill = time.perf_counter() - clock
            seconds = replay_speed(model, output, batch["attention_mask"], shifts)
            stats["timing"] = dict(four=record["seconds"], prefill=prefill, step=seconds, width=replies.WIDTH,
                                   setup=stats["before_generation"])
            print("Timing in seconds", stats["timing"], flush=True)
