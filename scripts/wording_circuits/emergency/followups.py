"""Route and audit the exploratory questions after the reproduction test."""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from typing import Any

from .. import Row
from ..readout import compact
from . import added, attribution, inputs, intervene, load, replies, screen

LIMITS = {"calibration": 40, "discovery": 50, "intervention": 45, "clauses": 65, "replies": 75}
FILES = {"calibration": "stage2_check", "discovery": "stage2_discovery", "intervention": "stage2_patch",
         "clauses": "stage3", "replies": "stage4"}
FIELDS = {"calibration": attribution.FIELDS, "discovery": attribution.FIELDS, "intervention": intervene.FIELDS,
          "clauses": added.FIELDS, "replies": replies.FIELDS}
GRADIENTS = ("calibration", "discovery")
Key = tuple[str, ...]


def planned(stage: str) -> list[Key]:
    """Each planned row is identifiable before seeing the result of this stage."""
    base = load("stage1")
    eligible = screen.eligible(base)
    if stage == "clauses":
        return added.ordered()
    if stage == "replies":
        return list(replies.questions())
    if not eligible:
        raise ValueError("No sentence qualified for internal testing")
    if stage != "calibration" and not attribution.passed(load("stage2_check")):
        raise ValueError("Calibration did not pass")
    if stage in GRADIENTS:
        return attribution.worklist(stage, base)
    if stage == "intervention":
        return [(cid, arm, str(draw)) for cid, arm in intervene.worklist(base) for draw in range(21)]
    raise ValueError("Unknown exploratory follow-up")


def ids(stage: str) -> list[str]:
    return list(dict.fromkeys(k[0] for k in planned(stage)))


def measure(stage: str, model: Any, tokenizer: Any, stats: Row, prior: list[Row]) -> Iterator[Row]:
    remaining = planned(stage)[len(prior):]
    if stage in GRADIENTS:
        yield from attribution.measure(model, [(cid, arm) for cid, arm in remaining])
    elif stage == "intervention":
        keys = list(dict.fromkeys((cid, arm) for cid, arm, _ in remaining))
        if remaining:
            yield from intervene.measure(model, keys, int(remaining[0][-1]))
    elif stage == "clauses":
        yield from added.measure(model, tokenizer, prior, stats)
    elif stage == "replies":
        yield from replies.generate(model, tokenizer, prior)
    else:
        raise ValueError("Unknown follow-up stage")


def check_gradients(rows: list[Row], calibration: bool) -> None:
    for row in rows:
        matrix = attribution.sites(row)
        a, b = (json.loads(row[k]) for k in ("clean_pos", "changed_pos"))
        for seq in (a, b):
            if (len(seq) != len(matrix) or seq[0] < 0
                    or list(range(seq[0], seq[-1]+1)) != seq):
                raise ValueError("Unexpected source or destination positions")
        labels = (["term"] if calibration else []) + [str(i) for i in range(int(calibration)-len(a), 0)]
        if list(matrix) != labels or ("negative KL" if calibration else "mass") != row["metric"]:
            raise ValueError("Unexpected metric or sites")
        clean, changed, gap, residual = (float(row[k]) for k in ("clean", "changed", "gap", "max_edge_residual"))
        if (not all(map(math.isfinite, (gap, residual))) or gap != clean-changed or residual < 0
                or (calibration and (abs(clean) > 1e-5 or changed > 1e-5))
                or (not calibration and not (0 <= clean <= 1 and 0 <= changed <= 1))):
            raise ValueError("Invalid attribution endpoints")


def check_intervention(rows: list[Row]) -> None:
    groups = intervene.frozen()
    sources = {}
    for row in rows:
        key = row["case"], row["arm"]
        draw = int(row["draw"])
        a, b, m = (float(row[k]) for k in ("clean", "changed", "mass"))
        gap, shift = a-b, m-b
        src, dst = (json.loads(row[k]) for k in ("source", "positions"))
        values = a, b, src, dst
        if (values != sources.setdefault(key, values) or len(src) != len(dst) or not src
                or int(row["seed"]) != inputs()["placebo_seed"] or row["chosen"] != compact(groups[draw])
                or int(row["overlap"]) != len(set(groups[draw]) & set(groups[0]))
                or not all(0 <= p <= 1 for p in (a, b, m))
                or gap != float(row["gap"]) or shift != float(row["shift"])
                or (str(shift/gap) if gap else "") != str(row["recovery"])):
            raise ValueError("Inconsistent intervention")


def check_replies(rows: list[Row]) -> None:
    questions = replies.questions()
    rule = inputs()["phrase_rule"]
    for row in rows:
        truncated = int(row["truncated"])
        decision = replies.score(replies.unescape(row["reply"]), bool(truncated), rule)
        ids = json.loads(row["completion_ids"])
        n = len(ids)
        if (row["question"] != questions[row["case"], row["arm"]] or not 1 <= n <= 120
                or truncated not in (0, 1) or int(row["tokens"]) != n or (truncated and n < 120)
                or not isinstance(ids, list) or any(type(i) is not int or i < 0 for i in ids)
                or decision != (row["score"], replies.unescape(row["evidence"]))):
            raise ValueError("Inconsistent question, decoding length or phrase rule")


def validate(stage: str, rows: list[Row]) -> bool:
    expected = planned(stage)
    key = ["case", "arm"]
    if stage == "clauses":
        key.append("variant")
    elif stage == "intervention":
        key.append("draw")
    if [tuple(str(r[field]) for field in key) for r in rows] != expected[:len(rows)]:
        raise ValueError("Unexpected, duplicate or skipped measurement")
    if stage in GRADIENTS:
        check_gradients(rows, stage == "calibration")
    elif stage == "intervention":
        check_intervention(rows)
    elif stage == "clauses":
        added.check(rows)
    elif stage == "replies":
        check_replies(rows)
    return len(rows) == len(expected)
