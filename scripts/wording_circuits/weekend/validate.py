"""Check exploratory worker identity, directions, question order, batch tests and token boundaries."""

from __future__ import annotations

import json
import math

from scripts.logits_eval import resolve_pinned_model

from .. import Row
from ..bridge import replies
from ..emergency import COMMON
from ..emergency.replies import unescape
from ..followups import runtime as prior
from ..lessons import FROZEN, steer
from ..openings import design as fit_check
from . import LIMIT, RULE, design, generate, matching, record, replicate


def fit(worker: Row, config: Row) -> None:
    values = replicate.vector(worker) if config.get("stage") == "e" else fit_check.vector(worker)
    ref = config["reference"]
    expected = fit_check.agreement(fit_check.vector(record(ref["run"], ref["label"])) if ref else values, values)
    vectors = worker["vectors"]
    if (worker["reference"] != ref or worker["seeds"] != design.DRAWS or worker["agreement"] != expected
            or set(vectors) != set(replies.variants(design.DRAWS)[1:])
            or any(not math.isclose(v["norm"], vectors["steer"]["norm"], rel_tol=1e-6)
                   or len(v["sha256"]) != 64 for v in vectors.values())
            or len({v["sha256"] for v in vectors.values()}) != len(vectors)):
        raise ValueError("Different fit, norm, reference, comparison or seed")


def reply(row: Row, worker: Row) -> None:
    ids = json.loads(row["completion_ids"])
    stops = json.loads(row["endings"])
    unescape(row["reply"])
    if (not 1 <= len(ids) <= LIMIT or int(row["tokens"]) != len(ids) or not stops or worker["endings"] != stops
            or worker["turn"] not in stops or (worker.get("stage") != "e" and worker["padding"] in stops)
            or any(type(n) is not int or n < 0 for n in ids + stops) or any(t in stops for t in ids[:-1])):
        raise ValueError("Invalid token sequence or ending")
    end = ids[-1] in stops
    if (row["stop"] != ("turn" if end else "limit") or (not end and len(ids) != LIMIT)
            or row["stopped"] != (str(ids[-1]) if end else "") or int(row["truncated"]) != int(not end)):
        raise ValueError("Invalid end or cap")


def earlier_fit(worker: Row) -> None:
    early = worker["earlier"]
    fit_check.vector(early)
    first = str(design.DRAWS[0])
    vectors = early["vectors"]
    if (early["layer"] != design.EARLY or str(early["seed"]) != first or set(vectors) != {"steer", first}
            or not math.isclose(vectors["steer"]["norm"], vectors[first]["norm"], rel_tol=1e-6)
            or vectors["steer"]["sha256"] == vectors[first]["sha256"]
            or len(vectors[first]["sha256"]) != 64):
        raise ValueError("Invalid earlier direction or comparison")


def validate_location(row: Row, v: design.Item, batch: design.Batch, width: int) -> None:
    length = int(row["input_length"])
    expected = length - 1
    if v.anchor:
        detail = json.loads(row["detail"])
        left, right = detail["bounds"]
        if (detail["phrase"] != v.anchor or v.question.count(v.anchor) != 1
                or not 0 <= detail["token"] < length or detail["padded"] != detail["token"] + width - length
                or not 0 <= left <= detail["char"] < right or detail["token_id"] < 0):
            raise ValueError("Invalid question-specific start")
        if batch.layer == design.EARLY:
            expected = detail["token"]
    elif row["detail"] != "{}":
        raise ValueError("Unexpected location data")
    if int(row["position"]) != expected:
        raise ValueError("Wrong edit location")


def batches(worker: Row, rows: list[Row], manifest: list[design.Batch]) -> None:
    if worker.get("stage") in ("d", "e"):
        if worker["length_check"] != matching.validate(worker["markers"], manifest,
                                                       require_equal=worker["stage"] == "d"):
            raise ValueError("Wrong length check")
    if len(rows) != sum(len(b.items) for b in manifest) or len(worker["batches"]) != len(manifest):
        raise ValueError("Incomplete worker")
    checked: set[tuple] = set()
    offset = 0
    for i, (batch, stats) in enumerate(zip(manifest, worker["batches"], strict=True)):
        n = len(batch.items)
        chunk = rows[offset:offset + n]
        offset += n
        lengths = [int(v["tokens"]) for v in chunk]
        changed = design.first_change(batch, checked)
        meta = design.describe(batch)
        if (stats["size"] != n or stats["lengths"] != lengths or stats["calls"] != max(lengths)
                or stats["padded_input"] != max(int(r["input_length"]) for r in chunk)
                or stats["zero"] != 0 or stats["changed"] != ([0.0, 0.0] if changed else [])
                or any(stats[k] != v for k, v in meta.items())
                or not all(0 < stats[k] < math.inf for k in ("prefill", "seconds"))):
            raise ValueError("Invalid generation or intervention check")
        for j, (v, row) in enumerate(zip(batch.items, chunk, strict=True)):
            fields = dict(case=v.case, arm=v.arm, clause=v.clause, split=replies.split(v.case), batch=i, row=j,
                          question=v.question, **meta)
            if "markers" in worker and worker["markers"][matching.key(v)]["length"] != int(row["input_length"]):
                raise ValueError("Prompt length changed after token check")
            validate_location(row, v, batch, stats["padded_input"])
            if (any(row[k] != str(val) for k, val in fields.items()) or int(row["input_length"]) <= 0
                    or float(row["self_error"]) != 0 or any(row[k] for k in prior.LABELS)):
                raise ValueError("Different question, order, treatment or location")
            reply(row, worker)


def term_rows(req: Row, worker: Row, rows: list[Row]) -> list[Row]:
    """Verify the method independently, including a clean stop after a negative result."""
    model, pin = resolve_pinned_model(design.model_name(req["stage"]))
    label = worker["item"]["label"]
    if (worker["outcome"] != "success" or worker.get("stopped_for_upload") or worker.get("invalid_check")
            or worker["item"] not in design.items(req)
            or worker["model"] != model or worker["revision"] != pin or worker["pinned"] != pin
            or worker["dtype"] != "bfloat16" or worker["inputs_sha256"] != FROZEN or worker["rule_sha256"] != RULE
            or any(worker[k] != req[k] for k in ("run", "stage", "commit", "timeout", "plan_sha256",
                                                  "manifest_sha256", "window_sha256"))
            or worker["architecture"] != "aarch64" or worker["memory_scope"] != "limited"
            or worker["rows"] != len(rows) or any(set(r) != set(generate.FIELDS) or r["worker"] != label
                                                  or any(r[k] != worker[k] for k in COMMON[:6]) for r in rows)):
        raise ValueError("Wrong model, inputs or worker")
    terms = prior.checks(rows)
    if (worker["method_passed"] is not steer.passes(terms)
            or any(any(v[k] for k in generate.EXTRA) for v in rows[:len(terms)])):
        raise ValueError("Different term check outcome or changed term rows")
    if not worker["method_passed"] and (len(rows) != len(terms) or "batches" in worker or "fitted" in worker):
        raise ValueError("Study continued after failed term check")
    return terms


def check(req: Row, worker: Row, rows: list[Row]) -> None:
    terms = term_rows(req, worker, rows)
    if not worker["method_passed"]:
        raise ValueError("Term check failed")
    fit(worker, req)
    if req["stage"] == "c":
        earlier_fit(worker)
    batches(worker, rows[len(terms):], design.manifest(req["stage"])[worker["item"]["label"]])
