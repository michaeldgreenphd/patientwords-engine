"""Exploratory condition order, question identity and timing. Keep every reply unscored here."""

from __future__ import annotations

import json
import math
from typing import Any

from .. import Row
from ..emergency import load
from ..emergency.replies import cell, unescape
from ..followups import LAYER, SEEDS, TRAIN, Key, stability
from ..lessons import dialogue
from ..readout import compact
from . import RULE

LIMIT = 400
WIDTH = 24
PILOT = ("base", "steer", str(SEEDS[0]), "steer")
FIELDS = "split question reply completion_ids input_length tokens endings stopped truncated".split()
Key3 = tuple[str, str, str]


def questions() -> dict[Key, str]:
    plain = {(c, a): s for (c, a, name), s in dialogue.questions().items() if name == "plain"}
    previous = {(r["case"], r["arm"]): r["question"] for r in load("stage4")}
    shared = plain.keys() & previous.keys()
    if len(plain) != 48 or len(shared) != 32 or any(previous[k] != plain[k] for k in shared):
        raise ValueError("The plain questions changed")
    return plain


def forecast(timing: Row, n: int) -> int:
    """Charge a full 400 steps, a 20% margin on batch work and the upload window."""
    setup, prefill, step, four = (timing[k] for k in ("setup", "prefill", "step", "four"))
    if not all(0 < v < math.inf for v in (setup, prefill, step, four)):
        raise ValueError("Unknown timing")
    batches = math.ceil(n / WIDTH)
    # Ordinary forward, zero addition and generation prefill. One mixed forward and two isolated first-batch checks.
    work = (3 * batches + 3) * prefill + batches * LIMIT * step
    return math.ceil((setup + 90 + 1.2 * work) / 60)


def estimated_timing(worker: Row) -> Row:
    """The timed four finished. Only the subsequent wide speed measurement timed out."""
    if "timing" in worker:
        return worker["timing"]
    batch, = worker["batches"]
    if batch["size"] != 4 or batch["calls"] <= 1 or not 0 < batch["prefill"] < batch["seconds"]:
        raise ValueError("Incomplete four-reply timing")
    # Cost the wide prefill at six times the four-row forward. Assume the same time
    # per cached step as four rows. Neither proxy is a measured 24-row throughput.
    return dict(four=batch["seconds"], setup=worker["before_generation"], width=WIDTH,
                prefill=batch["prefill"] * (WIDTH // batch["size"]),
                step=(batch["seconds"] - batch["prefill"]) / (batch["calls"] - 1))


def seeds(timing: Row, limit: int) -> list[int]:
    return list(SEEDS[:1 if forecast(timing, 240) > limit else 3])


def variants(draws: list[int]) -> list[str]:
    if draws not in (list(SEEDS[:1]), list(SEEDS[:3])):
        raise ValueError("Unplanned comparison directions")
    return ["base", "steer", *map(str, draws)]


def order(stage: str, draws: list[int]) -> list[Key3]:
    if stage == "timing":
        if draws != list(SEEDS[:1]):
            raise ValueError("Unexpected timing comparison")
        return [(c, "N1", name) for c, name in zip(TRAIN, PILOT, strict=True)]
    if stage != "replies":
        raise ValueError("Unknown reply request")
    return [(c, a, name) for c, a in questions() for name in variants(draws)]


def split(cid: str) -> str:
    return "seen" if cid in TRAIN else "control" if cid.startswith("C") else "held-out"


def decode(response: list[int], endings: list[int], tokenizer: Any) -> Row:
    end = next((i for i, token in enumerate(response) if token in endings), None)
    ids = response if end is None else response[:end + 1]
    if not ids or len(ids) > LIMIT or (end is None and len(ids) != LIMIT):
        raise ValueError("Unknown stopping reason")
    text = tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    return dict(reply=cell(text), completion_ids=compact(ids), tokens=len(ids), endings=compact(endings),
                stopped="" if end is None else ids[-1], truncated=int(end is None))


def check_rows(stage: str, rows: list[Row], worker: Row, *, partial: bool = False) -> None:
    draws = worker["seeds"]
    expected = order(stage, draws)
    if partial:
        if stage != "replies" or not 0 < len(rows) < len(expected) or len(rows) % WIDTH:
            raise ValueError("Only complete batches of an unfinished worker can be described")
        expected = expected[:len(rows)]
    if [(r["case"], r["arm"], r["variant"]) for r in rows] != expected:
        raise ValueError("Missing, repeated or out-of-order reply")
    vectors = worker["vectors"]
    norm = vectors["steer"]["norm"]
    if (worker["action_sha256"] != RULE or worker["strength"] != stability.STRENGTH
            or not 0 < norm < math.inf or set(vectors) != set(variants(draws)[1:])
            or len({v["sha256"] for v in vectors.values()}) != len(vectors)
            or any(not math.isclose(v["norm"], norm, rel_tol=1e-6) for v in vectors.values())):
        raise ValueError("Wrong direction or rule")
    if stage == "timing":
        forecast(estimated_timing(worker), 240)
    batches = worker["batches"]
    if len(batches) != math.ceil(len(rows) / WIDTH):
        raise ValueError("Missing generation check")
    questions_by_key = questions()
    for i, batch in enumerate(batches):
        subset = rows[i*WIDTH:(i+1)*WIDTH]
        if (batch["size"] != len(subset) or batch["zero"] != 0 or batch["seconds"] <= 0
                or batch["changed"] != ([0.0, 0.0] if i == 0 else [])
                or batch["calls"] != max(int(r["tokens"]) for r in subset)):
            raise ValueError("Wrong intervention count or inexact prefill")
        for r in subset:
            ids, stops = json.loads(r["completion_ids"]), json.loads(r["endings"])
            complete = bool(ids) and ids[-1] in stops
            unescape(r["reply"])
            if (not ids or not stops or worker["endings"] != stops or worker["turn"] not in stops
                    or any(type(t) is not int or t < 0 for t in ids + stops) or any(t in stops for t in ids[:-1])
                    or str(r["stopped"]) != (str(ids[-1]) if complete else "")
                    or not 1 <= len(ids) <= LIMIT or int(r["tokens"]) != len(ids)
                    or int(r["truncated"]) != int(not complete) or (not complete and len(ids) != LIMIT)
                    or r["question"] != questions_by_key[r["case"], r["arm"]] or r["split"] != split(r["case"])
                    or int(r["input_length"]) <= 0 or int(r["position"]) != int(r["input_length"]) - 1
                    or float(r["self_error"]) != 0 or int(r["layer"]) != LAYER or r["detail"] != "{}"):
                raise ValueError("Invalid reply, question or end of turn")
