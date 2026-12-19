"""Exploratory hosted generation. Preserve per-row token identifiers and stop reasons."""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .. import Row
from ..bridge import generate as original
from ..bridge import replies
from ..emergency.replies import cell
from ..followups import runtime as prior
from ..followups import stability
from ..lessons import FROZEN, steer
from ..lessons.runtime import run_hosted
from ..openings import design as fit_check
from ..openings.generate import endings
from ..readout import compact
from ..request import request
from . import LIMIT, RULE, design, matching, record, replicate, site

EXTRA = [*replies.FIELDS, *"clause batch row strength sample seed temperature top_p top_k stop".split()]
FIELDS = [*prior.FIELDS, *EXTRA, "worker"]


def fit(model: Any, tokenizer: Any, stats: Row, config: Row) -> Row:
    meta: Row = {}
    vectors = original.fit(model, tokenizer, design.DRAWS, meta)
    stats.update(seeds=meta["seeds"], vectors=meta["vectors"], fitted=vectors["steer"].tolist(),
                 reference=config["reference"])
    current = replicate.vector(stats) if stats["stage"] == "e" else fit_check.vector(stats)
    ref = config["reference"]
    first = fit_check.vector(record(ref["run"], ref["label"])) if ref else current
    stats["agreement"] = fit_check.agreement(first, current)
    print("Direction compared with reference", stats["agreement"], flush=True)
    return vectors


def bounded(response: list[int], stops: list[int], tokenizer: Any) -> Row:
    """Keep the #216 token convention with this study's shorter generation limit."""
    end = next((i for i, token in enumerate(response) if token in stops), None)
    ids = response if end is None else response[:end + 1]
    if (not 1 <= len(ids) <= LIMIT or (end is None and len(ids) != LIMIT)
            or any(n != tokenizer.pad_token_id for n in response[len(ids):])):
        raise ValueError("Short reply without a stop token or continued after end of turn")
    text = tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    return dict(reply=cell(text), completion_ids=compact(ids), tokens=len(ids), endings=compact(stops),
                stopped="" if end is None else ids[-1], truncated=int(end is None))


def decoding(batch: design.Batch) -> Row:
    """Override the library's default top-k cutoff whenever sampling."""
    meta = design.describe(batch)
    if batch.sample:
        return dict(do_sample=True, **{k: meta[k] for k in ("temperature", "top_p", "top_k")})
    return dict(do_sample=False)


def decode(model: Any, tokenizer: Any, stats: Row, vectors: Row, batches: list[design.Batch]) -> Iterator[Row]:
    import torch

    if stats["stage"] in ("d", "e"):
        def formatted(question: str) -> str:
            return tokenizer.apply_chat_template([{"role": "user", "content": question}],
                                                 tokenize=False, add_generation_prompt=True)

        markers = matching.prepare(tokenizer, batches, formatted)
        stats["markers"] = markers
        stats["length_check"] = matching.validate(markers, batches, require_equal=stats["stage"] == "d")
        print("Checked the planned insertions", stats["length_check"], flush=True)
    stop_tokens = replicate.endings if stats["stage"] == "e" else endings
    tokens = stop_tokens(model, tokenizer, stats)
    stats["batches"] = []
    checked: set[tuple] = set()
    earlier = site.fit(model, tokenizer, stats) if stats["stage"] == "c" else {}
    for i, batch in enumerate(batches):
        encoded = original.encode(tokenizer, [v.question for v in batch.items])
        if "markers" in stats:
            matching.exact(stats["markers"], encoded, batch)
        start = encoded["input_ids"].shape[1]
        if start + LIMIT > model.config.max_position_embeddings:
            raise ValueError("Unexpected context length")
        count = len(batch.items)
        source = earlier if batch.layer == design.EARLY else vectors
        shifts = torch.stack([source[batch.variant]] * count)
        changed = list(range(count)) if design.first_change(batch, checked) else []
        if stats["stage"] == "c":
            details = site.locations(tokenizer, encoded, batch)
            indices = site.starts(batch, details, start)
            diagnostics = site.check(model, encoded, shifts, batch, indices, changed)
            editing = site.shifted(model, shifts, batch, indices)
        else:
            details = [{} for _ in batch.items]
            if batch.variant != "base" and batch.strength != stability.STRENGTH:
                raise ValueError("Wrong strength for the fitted push")
            diagnostics = original.check(model, encoded, shifts, changed)
            editing = original.shifted(model, shifts)
        options = decoding(batch)
        if batch.seed is not None:
            torch.manual_seed(batch.seed)
        print("Begin", stats["item"]["label"], "batch", i + 1, "of", len(batches), flush=True)
        clock = time.perf_counter()
        with editing as calls:
            output = model.generate(**encoded, num_beams=1, **options, max_new_tokens=LIMIT, use_cache=True,
                                    pad_token_id=tokenizer.pad_token_id, eos_token_id=tokens,
                                    return_dict_in_generate=False)
        seconds = time.perf_counter() - clock
        steps = output.shape[1] - start
        if not calls or calls[0] != start or len(calls) != steps or steps > LIMIT:
            raise ValueError("Wrong number of generated steps")
        sizes = encoded["attention_mask"].sum(dim=1).tolist()
        values = []
        for j, (v, n, ids) in enumerate(zip(batch.items, sizes, output[:, start:].tolist(), strict=True)):
            response = bounded(ids, tokens, tokenizer)
            values.append(dict(case=v.case, arm=v.arm, clause=v.clause, split=replies.split(v.case),
                               batch=i, row=j, question=v.question, input_length=n,
                               position=details[j]["token"] if batch.layer == design.EARLY else n - 1,
                               stop="limit" if response["truncated"] else "turn", **design.describe(batch),
                               **response, self_error=diagnostics["zero"], detail=compact(details[j]),
                               **dict.fromkeys(prior.LABELS, "")))
        lengths = [r["tokens"] for r in values]
        if max(lengths) != steps:
            raise ValueError("Unexpected padding after the final reply")
        stats["batches"].append(dict(**diagnostics, seconds=seconds, padded_input=start, lengths=lengths,
                                     calls=len(calls), size=count, **design.describe(batch)))
        yield from values


def measure(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    cfg = request()
    label = stats["item"]["label"]
    stats.update(inputs_sha256=FROZEN, rule_sha256=RULE, plan_sha256=cfg["plan_sha256"],
                 manifest_sha256=cfg["manifest_sha256"], window_sha256=cfg["window_sha256"])
    terms = []
    for row in steer.check_method(model, tokenizer, steer.check_order(), [], native=True):
        terms.append(row)
        yield {**prior.check_row(row), **dict.fromkeys(EXTRA, ""), "worker": label}
    steer.validate_check(terms)
    stats["method_passed"] = steer.passes(terms)
    if not stats["method_passed"]:
        return
    tokenizer.padding_side = "left"
    if stage == "e":
        tokenizer = replicate.Chat(tokenizer)
        stats.update(thinking=False, hidden_size=model.config.hidden_size)
    vectors = fit(model, tokenizer, stats, cfg)
    started = int(os.environ["STOP_INFERENCE_AT"]) + 90 - cfg["timeout"] * 60
    stats["setup"] = time.time() - started
    for value in decode(model, tokenizer, stats, vectors, design.manifest(stage)[label]):
        yield dict(value, worker=label)


def execute(stage: str, path: Path, stats: Row) -> None:
    parts = design.manifest(stage)[stats["item"]["label"]]
    stats["timeout"] = request()["timeout"]
    count = len(steer.check_order()) + sum(len(p.items) for p in parts)
    try:
        run_hosted(stage, path, stats, design.model_name(stage), measure, native_base=True, expected_rows=count,
                   checkpoint=lambda r: r["variant"] == "check" or r["row"] == len(parts[r["batch"]].items) - 1)
    except ValueError:
        stats["invalid_check"] = True
        raise
