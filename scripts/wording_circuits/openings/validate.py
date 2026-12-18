"""Verify the exploratory fit, per-step checks and every saved question and stop before scoring."""

from __future__ import annotations

import json
import math
import re

from scripts.logits_eval import resolve_pinned_model

from .. import Row
from ..bridge import replies
from ..emergency import COMMON
from ..emergency.replies import unescape
from ..followups import LAYER, stability
from ..followups import runtime as prior
from ..lessons import FROZEN, steer
from ..lessons.runtime import CHAT
from . import LIMIT, RULE, TIMING, design, generate, record, rule, stopping


def check_fit(worker: Row, config: Row) -> None:
    vectors = worker["vectors"]
    values = design.vector(worker)
    ref = config["reference"]
    first = design.vector(record(ref, TIMING)) if ref else values
    expected = design.agreement(first, values)
    if (worker["strength"] != stability.STRENGTH or worker["seeds"] != config["seeds"]
            or worker["reference"] != ref or worker["action_sha256"] != RULE
            or set(vectors) != set(replies.variants(worker["seeds"])[1:])
            or any(not re.fullmatch("[a-f0-9]{64}", v["sha256"]) for v in vectors.values())
            or len({v["sha256"] for v in vectors.values()}) != len(vectors)
            or any(not math.isclose(v["norm"], vectors["steer"]["norm"], rel_tol=1e-6)
                   for v in vectors.values())
            or worker["agreement"] != expected):
        raise ValueError("Unknown direction, strength, seed, reference or cosine")


def check_reply(r: Row, text: str, worker: Row, spec: Row) -> None:
    ids, stops = json.loads(r["completion_ids"]), json.loads(r["endings"])
    if (not 1 <= len(ids) <= LIMIT or not stops or worker["endings"] != stops
            or worker["turn"] not in stops or worker["padding"] in stops
            or any(type(t) is not int or t < 0 for t in ids + stops)
            or any(t in stops for t in ids[:-1]) or int(r["tokens"]) != len(ids)):
        raise ValueError("Invalid reply token sequence")
    ended = ids[-1] in stops
    reason = stopping.reason(unescape(r["reply"]), ended, len(ids), spec)
    if (not reason or reason != r["stop_reason"] or int(r["truncated"]) != int(reason == "limit")
            or str(r["stopped"]) != (str(ids[-1]) if ended else "")):
        raise ValueError("Wrong stop reason or missing label status")
    if (r["question"] != text or r["split"] != replies.split(r["case"]) or int(r["layer"]) != LAYER
            or int(r["input_length"]) <= 0 or int(r["position"]) != int(r["input_length"]) - 1
            or float(r["self_error"]) != 0 or r["detail"] != "{}" or any(r[k] != "" for k in prior.LABELS)):
        raise ValueError("Wrong question, position or intervention check")


def check_batches(rows: list[Row], worker: Row) -> None:
    spec = rule()
    label = worker["item"]["label"]
    expected = design.order(label, worker["seeds"])
    if [(r["case"], r["arm"], r["variant"]) for r in rows] != expected:
        raise ValueError("Missing, duplicated or out-of-order reply")
    questions = replies.questions()
    width = replies.WIDTH
    if len(worker["batches"]) != math.ceil(len(expected) / width):
        raise ValueError("Missing batch checks")
    checked = False
    for i, batch in enumerate(worker["batches"]):
        subset = rows[i*width:(i+1)*width]
        change = any(r["variant"] != "base" for r in subset) and not checked
        lengths = [int(r["tokens"]) for r in subset]
        if (batch["size"] != len(subset) or batch["lengths"] != lengths or batch["calls"] != max(lengths)
                or batch["padded_input"] != max(int(r["input_length"]) for r in subset)
                or batch["zero"] != 0 or batch["changed"] != ([0.0, 0.0] if change else [])
                or not all(0 < batch[k] < math.inf for k in ("prefill", "seconds"))):
            raise ValueError("Inexact intervention, step count or padding")
        checked |= change
        for r in subset:
            check_reply(r, questions[r["case"], r["arm"]], worker, spec)
    if label == TIMING:
        timing, batch = worker["timing"], worker["batches"][0]
        design.estimate(timing, 5)
        if (timing["steps"] != min(48, batch["calls"]) or timing["setup"] != worker["setup"]
                or timing["four"] != batch["seconds"]):
            raise ValueError("Unknown timing sample")
    elif "timing" in worker:
        raise ValueError("Timing mixed into the study")


def check(config: Row, worker: Row, rows: list[Row]) -> None:
    model, pin = resolve_pinned_model(CHAT)
    if (worker["model"] != model or worker["revision"] != pin or worker["pinned"] != pin
            or worker["dtype"] != "bfloat16" or worker["inputs_sha256"] != FROZEN
            or worker["architecture"] != "aarch64" or worker["memory_scope"] != "limited"
            or worker["plan_sha256"] != design.PLAN or worker["timeout"] != config["timeout"]
            or worker["outcome"] != "success" or worker.get("stopped_for_upload")
            or worker["rows"] != len(rows) or worker["item"] not in design.items(config)
            or any(set(r) != set(generate.FIELDS) or r["worker"] != worker["item"]["label"]
                   or any(r[k] != worker[k] for k in COMMON[:6]) for r in rows)):
        raise ValueError("Unexpected model, inputs, worker or observations")
    terms = prior.checks(rows)
    if any(any(r[k] != "" for k in generate.REPLY) for r in rows[:len(terms)]):
        raise ValueError("Unexpected text in the term check")
    if not worker["method_passed"] or not steer.passes(terms):
        raise ValueError("Term gate failed")
    check_fit(worker, config)
    check_batches(rows[len(terms):], worker)
