"""Exploratory generation on the hosted instruction worker. Refit before every new batch of questions."""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .. import Row
from ..bridge import generate as original
from ..bridge import replies
from ..followups import LAYER
from ..followups import runtime as prior
from ..lessons import FROZEN, steer
from ..lessons.runtime import CHAT, run_hosted
from ..request import request
from . import LIMIT, RULE, TIMING, design, record, rule
from .stopping import SentenceStop

REPLY = [*replies.FIELDS, "stop_reason"]
FIELDS = [*prior.FIELDS, *REPLY, "worker"]


def fit(model: Any, tokenizer: Any, stats: Row, config: Row) -> Row:
    """Use #216's exact training questions, last-token hook, norm and CPU draws."""
    meta: Row = {}
    vectors = original.fit(model, tokenizer, config["seeds"], meta)
    stats.update(seeds=meta["seeds"], strength=meta["strength"], vectors=meta["vectors"],
                 fitted=vectors["steer"].tolist(), action_sha256=RULE, reference=config["reference"])
    current = design.vector(stats)
    source = record(config["reference"], TIMING) if config["reference"] else stats
    stats["agreement"] = design.agreement(design.vector(source), current)
    print("Fit check", stats["agreement"], flush=True)
    return vectors


def endings(model: Any, tokenizer: Any, stats: Row) -> list[int]:
    stop = model.generation_config.eos_token_id
    turn = tokenizer.convert_tokens_to_ids("<end_of_turn>")
    tokens = list(dict.fromkeys([*(stop if isinstance(stop, list) else [stop]), turn]))
    if (tokenizer.pad_token_id is None or turn == tokenizer.unk_token_id
            or any(type(t) is not int for t in tokens) or tokenizer.pad_token_id in tokens):
        raise ValueError("Unknown stop or padding token")
    stats.update(turn=turn, endings=tokens, padding=tokenizer.pad_token_id)
    return tokens


def throughput(model: Any, batch: Row, output: Any, shifts: Any, stats: Row) -> None:
    """Use six copies of the four saved outputs. Only the forward time is measured here."""
    expanded = {k: v.repeat(replies.WIDTH // len(output), 1) for k, v in batch.items()}
    clock = time.perf_counter()
    model(**expanded, use_cache=False, logits_to_keep=1)
    prefill = time.perf_counter() - clock
    seconds = original.replay_speed(model, output, batch["attention_mask"], shifts)
    batch_stats, = stats["batches"]
    stats["timing"] = dict(four=batch_stats["seconds"], prefill=prefill, step=seconds,
                           steps=min(48, batch_stats["calls"]), width=replies.WIDTH, setup=stats["setup"])
    print("Timing in seconds", stats["timing"], flush=True)


def decode(model: Any, tokenizer: Any, stats: Row, vectors: Row) -> Iterator[Row]:
    import torch
    from transformers import StoppingCriteriaList

    spec = rule()
    tokens = endings(model, tokenizer, stats)
    label = stats["item"]["label"]
    questions = replies.questions()
    keys = design.order(label, stats["seeds"])
    stats["batches"] = []
    checked = False
    for offset in range(0, len(keys), replies.WIDTH):
        selected = keys[offset:offset + replies.WIDTH]
        texts = [questions[c, a] for c, a, _ in selected]
        batch = original.encode(tokenizer, texts)
        start = batch["input_ids"].shape[1]
        if start + LIMIT > model.config.max_position_embeddings:
            raise ValueError("Request would exceed the model context")
        shifts = torch.stack([vectors[v] for _, _, v in selected])
        changed = [i for i, (_, _, v) in enumerate(selected) if v != "base" and not checked]
        diagnostics = original.check(model, batch, shifts, changed)
        checked |= bool(changed)
        stop = SentenceStop(tokenizer, start, len(selected), tokens, spec)
        print("Starting batch", label, offset, "rows", len(selected), flush=True)
        clock = time.perf_counter()
        with original.shifted(model, shifts) as calls:
            output = model.generate(**batch, num_beams=1, do_sample=False, max_new_tokens=LIMIT,
                                    use_cache=True, pad_token_id=tokenizer.pad_token_id, eos_token_id=tokens,
                                    stopping_criteria=StoppingCriteriaList([stop]), return_dict_in_generate=False)
        diagnostics.update(seconds=time.perf_counter() - clock, size=len(selected), calls=len(calls),
                           padded_input=start, lengths=stop.lengths)
        if (not calls or calls[0] != start or len(calls) != output.shape[1] - start
                or len(calls) != stop.steps or len(calls) != max(stop.lengths)):
            raise ValueError("Wrong number of changes or generated tokens")
        stats["batches"].append(diagnostics)
        lengths = batch["attention_mask"].sum(dim=1).tolist()
        for i, (key, text, size, ids) in enumerate(zip(selected, texts, lengths, output[:, start:].tolist(), strict=True)):
            yield dict(case=key[0], arm=key[1], variant=key[2], split=replies.split(key[0]),
                       question=text, input_length=size, position=size - 1, layer=LAYER,
                       self_error=diagnostics["zero"], detail="{}", **stop.record(i, ids),
                       **dict.fromkeys(prior.LABELS, ""))
        if label == TIMING:
            throughput(model, batch, output, shifts, stats)


def measurements(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    stats.update(inputs_sha256=FROZEN, plan_sha256=design.PLAN)
    terms = []
    for row in steer.check_method(model, tokenizer, steer.check_order(), [], native=True):
        terms.append(row)
        yield {**prior.check_row(row), **dict.fromkeys(REPLY, ""), "worker": stats["item"]["label"]}
    steer.validate_check(terms)
    stats["method_passed"] = steer.passes(terms)
    if not stats["method_passed"]:
        return
    tokenizer.padding_side = "left"
    vectors = fit(model, tokenizer, stats, request())
    started = int(os.environ["STOP_INFERENCE_AT"]) + 90 - stats["timeout"] * 60
    stats["setup"] = time.time() - started
    for reading in decode(model, tokenizer, stats, vectors):
        yield dict(reading, worker=stats["item"]["label"])


def execute(stage: str, path: Path, stats: Row) -> None:
    config = request()
    label = stats["item"]["label"]
    stats["timeout"] = config["timeout"]
    keys = design.order(label, config["seeds"])
    count = len(steer.check_order()) + len(keys)
    # Commit the status at whole batch boundaries. The stream itself flushes every row.
    last = keys[-1][:2]
    # The native path skips the unused conversion package and records the CPU architecture.
    run_hosted(stage, path, stats, CHAT, measurements, native_base=True, expected_rows=count,
               checkpoint=lambda r: r["variant"] == "check" or (r["case"], r["arm"]) == last)
