"""Exploratory reconstruction checks. The fit stage does not return any entry identifiers."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Iterator
from statistics import median
from typing import Any

from .. import Row, cases
from ..emergency import CASES, CONTROLS
from ..emergency.screen import token_ids
from ..hooks import copy_state, residual
from ..measure import run
from ..readout import compact, divergence
from ..transfer import donor, effects
from . import calibration, groups, inputs, states
from .dictionary import LAYER, WIDTH, Dictionary

INFO = "dictionary_revision dictionary_sha256".split()
FIT = "sse cosine active kl".split()
CHECK = INFO + FIT + calibration.FIELDS
FIELDS = INFO + FIT + ("layer position state_sha256 distances base_mass rebuilt_mass base_leader "
                       "rebuilt_leader base_group rebuilt_group").split()
Key = tuple[str, str]


def ordered() -> list[Key]:
    return states.keys("train") + states.keys("test")


def restored(model: Any, tokens: Any, vector: Any, pos: int) -> Any:
    name = residual(LAYER)
    return run(model, tokens, [copy_state(name, {name: [[vector]]}, 0, pos)])


def calibrate(model: Any, tokenizer: Any, pending: list[Key], book: Dictionary) -> Iterator[Row]:
    bank = cases()
    for cid in calibration.CASES:
        pairs: dict[int, tuple[calibration.State, calibration.State]] = {}

        def get(i: int) -> tuple[calibration.State, calibration.State]:
            if i not in pairs:
                pairs[i] = calibration.capture(model, tokenizer, bank[cid], i, LAYER, False)
            return pairs[i]

        for key, arm in pending:
            if key != cid:
                continue
            frame = int(arm)
            ref, dst = get(frame)
            clean, corrupt = get(donor(frame))

            def predict(v: Any) -> Any:
                return restored(model, dst.tokens, v, dst.position)

            original_error = (predict(dst.vector).exp() - dst.logp.exp()).abs().max().item()
            rebuilt, detail = book.rebuild(dst.vector)
            kl = divergence(dst.logp, predict(rebuilt))
            gap = divergence(ref.logp, dst.logp)
            values = {label: divergence(ref.logp, predict(book.rebuild(src.vector)[0]))
                      for label, src in zip(("same", "clean", "corrupt"), (ref, clean, corrupt), strict=True)}
            yield dict(book.meta, **detail, case=cid, arm=arm, layer=LAYER, kl=kl, ref_pos=ref.position,
                       dst=dst.position, same_pos=ref.position, clean_pos=clean.position,
                       corrupt_pos=corrupt.position, donor=donor(frame), gap=gap, self_error=original_error,
                       **values, **effects("KL", gap, None, **values))


def measure(model: Any, tokenizer: Any, pending: list[Key], prior: list[Row], book: Dictionary) -> Iterator[Row]:
    import torch

    data = groups()
    ids = token_ids(tokenizer, inputs()["readout"]["tokens"])
    previous = []
    for j, (cid, arm) in enumerate(ordered()):
        tokens = model.to_tokens(data[cid]["prompts"][arm])
        logits, cache = states.capture(model, tokens)
        vector = cache[residual(LAYER)][0, -1].clone()
        stamp = hashlib.sha256(vector.view(torch.uint8).numpy().tobytes()).hexdigest()
        if j < len(prior):
            # Rehydrate earlier states for the variance denominator, without repeating a replacement.
            if prior[j]["state_sha256"] != stamp:
                raise ValueError("Unmodified state changed during the fit")
            previous.append(vector.double())
            continue
        if (cid, arm) not in pending:
            raise ValueError("Unplanned prompt")
        distances = [(v - vector.double()).square().sum().item() for v in previous]
        previous.append(vector.double())
        restored_vector, detail = book.rebuild(vector)
        ref = logits.log_softmax(-1)
        out = restored(model, tokens, restored_vector, int(tokens.shape[1]) - 1)
        a, b = (states.label(tokenizer, p.exp(), ids) for p in (ref, out))
        yield dict(book.meta, **detail, case=cid, arm=arm, layer=LAYER, position=int(tokens.shape[1])-1,
                   state_sha256=stamp, distances=compact(distances), kl=divergence(ref, out),
                   base_mass=a["mass"], rebuilt_mass=b["mass"], base_leader=a["leader"],
                   rebuilt_leader=b["leader"], base_group=a["in_group"], rebuilt_group=b["in_group"])


def fraction_explained(rows: list[Row], pool: tuple[str, ...]) -> float | None:
    """Sum of squared deviations equals the sum over unordered squared distances divided by n."""
    indexed = [(i, r) for i, r in enumerate(rows) if r["case"] in pool]
    if not indexed:
        return None
    total = sum(d for i, r in indexed for j, d in enumerate(json.loads(r["distances"]))
                if j < i and rows[j]["case"] in pool) / len(indexed)
    return 1 - sum(float(r["sse"]) for _, r in indexed) / total if total else None


def summarize(rows: list[Row], pool: tuple[str, ...]) -> Row:
    selected = [r for r in rows if r["case"] in pool]
    n = len(selected)
    if not n:
        return dict(n=0, passes=False)
    fraction = fraction_explained(rows, pool)
    kl = median(float(r["kl"]) for r in selected)
    drift = median(abs(float(r["base_mass"]) - float(r["rebuilt_mass"])) for r in selected)
    unchanged = sum(int(r["base_group"]) == int(r["rebuilt_group"]) for r in selected)
    return dict(n=n, fraction=fraction, kl=kl, drift=drift, unchanged=unchanged,
                cosine=median(float(r["cosine"]) for r in selected),
                active=median(int(r["active"]) for r in selected),
                passes=fraction is not None and fraction >= 0.80 and kl <= 0.05 and drift <= 0.032
                and unchanged / n >= 0.90)


def usable(rows: list[Row]) -> bool:
    return ([(r["case"], r["arm"]) for r in rows] == ordered()
            and all(summarize(rows, pool)["passes"] for pool in (CASES, CONTROLS, CASES + CONTROLS)))


def metadata(rows: list[Row]) -> None:
    if len({tuple(r[k] for k in INFO) for r in rows}) > 1:
        raise ValueError("Dictionary changed")
    for r in rows:
        if (int(r["layer"]) != LAYER or not re.fullmatch("[0-9a-f]{40}", r["dictionary_revision"])
                or not re.fullmatch("[0-9a-f]{64}", r["dictionary_sha256"])):
            raise ValueError("Unpinned dictionary")


def check_fit(rows: list[Row]) -> None:
    metadata(rows)
    for r in rows:
        if (not 0 <= float(r["kl"]) < math.inf or not 0 <= int(r["active"]) <= WIDTH
                or not 0 <= float(r["sse"]) < math.inf or not -1.000001 <= float(r["cosine"]) <= 1.000001):
            raise ValueError("Invalid reconstruction")


def check_calibration(rows: list[Row]) -> None:
    check_fit(rows)
    calibration.check(rows, LAYER)


def validate(rows: list[Row]) -> None:
    check_fit(rows)
    for i, r in enumerate(rows):
        distances = json.loads(r["distances"])
        if (len(distances) != i or not all(0 <= v < math.inf for v in distances)
                or not re.fullmatch("[0-9a-f]{64}", r["state_sha256"])
                or any(not 0 <= float(r[k + "_mass"]) <= 1 or int(r[k + "_group"]) not in (0, 1)
                       or not r[k + "_leader"] for k in ("base", "rebuilt"))):
            raise ValueError("Invalid fit row")
