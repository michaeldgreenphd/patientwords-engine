"""Fit exploratory linear probes on training sentences and save each held-out prediction."""

from __future__ import annotations

import hashlib
import json
import math
import random
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from .. import Row, cases, prompts
from ..emergency.screen import token_ids
from ..hooks import residual, token_span
from ..readout import compact
from . import calibration, groups, inputs, linear, states
from .freeze import SEED
from .linear import Plane

FIELDS = ("layer position length leader in_group tie mass starts wording arbitrary "
          "training training_sha256 results").split()
KEYS = ("case", "arm", "layer")
Key = tuple[str, str]
Trial = tuple[str, str, str]


def sample(cid: str | None, part: str) -> list[Key]:
    if cid is None:
        return states.keys(part)
    item = next(g for g in inputs()["witnesses"] if g["id"] == cid)
    return [(cid, f"{f['frame']}.{arm}") for f in item["frames"] if f["split"] == part
            for arm in ("clinical", "changed")]


def tasks(cid: str | None) -> tuple[str, ...]:
    return ("wording", "arbitrary") if cid else linear.TASKS


def ordered(check: bool) -> list[Trial]:
    pools: tuple[str | None, ...] = calibration.CASES if check else (None,)
    return [(case, arm, str(layer)) for cid in pools for case, arm in sample(cid, "test")
            for layer in ((0,) if cid else states.LAYERS)]


def labels(cid: str | None) -> dict[Key, int]:
    """An arbitrary label is shared across versions and balanced within group and split."""
    rng = random.Random(SEED)
    result = {}
    for part in ("train", "test"):
        for role in ([None] if cid else ["case", "control"]):
            keys = sample(cid, part) if cid else states.keys(part, role)
            units = {k: k[1].split(".")[0] if cid else k[0] for k in keys}
            order = list(dict.fromkeys(units.values()))
            rng.shuffle(order)
            result.update({k: int(unit in order[:len(order)//2]) for k, unit in units.items()})
    return result


def observed(model: Any, tokenizer: Any, key: Key, arb: int, ids: list[int], calibration_set: bool) -> tuple[Row, Any]:
    """Read training and test vectors at the identical site. Never fit on test outcomes."""
    import torch

    cid, arm = key
    if calibration_set:
        frame, name = arm.split(".")
        case = cases()[cid]
        text = prompts(case, int(frame))[int(name != "clinical")]
        tokens = model.to_tokens(text)
        term = case["clinical" if name == "clinical" else "patient"]
        pos = token_span(model, case, int(frame), term, tokens)[-1]
        layers = (0,)
    else:
        text = groups()[cid]["prompts"][arm]
        tokens = model.to_tokens(text)
        pos = int(tokens.shape[1]) - 1
        layers = states.LAYERS
    logits, cache = states.capture(model, tokens)
    vectors = torch.stack([cache[residual(i)][0, pos] for i in layers])
    info = states.label(tokenizer, logits.softmax(-1), ids)
    return (dict(case=cid, arm=arm, position=pos, length=int(tokens.shape[1]), arbitrary=arb,
                 wording=int(arm.split(".")[-1] == "clinical"), **info), vectors)


def target(info: Row, task: str) -> int:
    return int(info["in_group" if task == "output" else task])


@dataclass
class Fit:
    boundary: Plane
    shuffles: list[Plane]
    lengths: list[int]
    truth: list[int]

    def predict(self, products: list[float], n: int) -> Row:
        return dict(score=self.boundary.score(products),
                    length=linear.length_score(self.lengths, self.truth, n),
                    shuffled="".join("1" if p.score(products) > 0 else "0" for p in self.shuffles))


def fit(info: list[Row], gram: list[list[float]], task: str) -> Fit:
    y = [target(i, task) for i in info]
    return Fit(linear.plane(gram, y), [linear.plane(gram, s) for s in linear.shuffled(y, task)],
               [int(i["length"]) for i in info], y)


def measure(model: Any, tokenizer: Any, pending: list[Trial], prior: list[Row], check: bool) -> Iterator[Row]:
    import torch

    ids = token_ids(tokenizer, inputs()["readout"]["tokens"])
    pools: tuple[str | None, ...] = calibration.CASES if check else (None,)
    needed = set(pending)
    for cid in pools:
        tests = [k for k in sample(cid, "test") if any(t[:2] == k for t in pending)]
        if not tests:
            continue
        arbitrary = labels(cid)
        records = [observed(model, tokenizer, key, arbitrary[key], ids, check) for key in sample(cid, "train")]
        info = [r[0] for r in records]
        training = compact(info)
        vectors = torch.stack([r[1] for r in records], dim=1).contiguous()
        stamp = hashlib.sha256(training.encode() + vectors.view(torch.uint8).numpy().tobytes()).hexdigest()
        previous = [r for r in prior if not cid or r["case"] == cid]
        if any(r["training_sha256"] != stamp for r in previous):
            raise ValueError("Training states changed on resume")
        # Dot products in double precision, with no learned transformation of the test set.
        x = vectors.double()
        gram = (x @ x.transpose(1, 2)).tolist()
        planes = [{task: fit(info, g, task) for task in tasks(cid)} for g in gram]
        first = not previous
        for key in tests:
            meta, vector = observed(model, tokenizer, key, arbitrary[key], ids, check)
            products = (x @ vector.double().unsqueeze(-1)).squeeze(-1).tolist()
            for layer, fits in enumerate(planes):
                if (*key, str(layer)) not in needed:
                    continue
                results = {k: p.predict(products[layer], meta["length"]) for k, p in fits.items()}
                yield dict(meta, layer=layer, results=compact(results), training_sha256=stamp,
                           training=training if first else "")
                first = False


def summarize(rows: list[Row], task: str) -> dict[str, float]:
    measures = [json.loads(r["results"])[task] for r in rows]
    return linear.metrics([target(r, task) for r in rows], [m["score"] for m in measures],
                          [m["length"] for m in measures], [m["shuffled"] for m in measures])


def check_info(meta: Row, arbitrary: dict[Key, int], term: bool) -> None:
    values = json.loads(meta["starts"])
    arm = meta["arm"]
    if (int(meta["arbitrary"]) != arbitrary[meta["case"], arm]
            or int(meta["wording"]) != int(arm.split(".")[-1] == "clinical")
            or len(values) != 4 or not all(0 <= p <= 1 for p in values) or not meta["leader"]
            or sum(values[:3]) != float(meta["mass"]) or int(meta["in_group"]) not in (0, 1)
            or not 0 <= int(meta["position"]) < int(meta["length"])
            or (int(meta["position"]) < int(meta["length"]) - 1) != term):
        raise ValueError("Invalid token or label data")


def validate(rows: list[Row]) -> None:
    if not rows:
        return
    pools: tuple[str | None, ...] = calibration.CASES if rows[0]["case"] in calibration.CASES else (None,)
    for cid in pools:
        part = [r for r in rows if not cid or r["case"] == cid]
        if not part:
            continue
        arbitrary = labels(cid)
        training = json.loads(part[0]["training"])
        if ([(t["case"], t["arm"]) for t in training] != sample(cid, "train")
                or any(r["training"] for r in part[1:]) or len(part[0]["training_sha256"]) != 64
                or len({r["training_sha256"] for r in part}) != 1):
            raise ValueError("Inconsistent training split")
        for info in training:
            check_info(info, arbitrary, bool(cid))
        for row in part:
            check_info(row, arbitrary, bool(cid))
            measures = json.loads(row["results"])
            if set(measures) != set(tasks(cid)):
                raise ValueError("Missing task")
            for task, m in measures.items():
                expected = linear.length_score([r["length"] for r in training],
                                               [target(r, task) for r in training], int(row["length"]))
                if (not math.isfinite(m["score"]) or m["length"] != expected
                        or len(m["shuffled"]) != linear.DRAWS or set(m["shuffled"]) - set("01")):
                    raise ValueError("Invalid score or shuffle")


def passes(rows: list[Row]) -> bool:
    subset = [r for r in rows if r["case"] == "D15"]
    if len(subset) != 12:
        return False
    metrics = summarize(subset, "wording")
    return metrics["correct"] >= 9 and metrics["balanced"] >= metrics["shuffled"] + 0.10
