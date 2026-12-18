"""Exploratory transfer of one average difference, compared to a same-length random vector."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterator
from dataclasses import replace
from typing import Any

from .. import Row, cases
from ..emergency import CASES, CONTROLS
from ..emergency.screen import token_ids
from ..hooks import residual
from ..readout import divergence, output
from ..rules import recovery
from . import calibration, exchange, groups, inputs, states
from .freeze import SEED

STRENGTHS = ("0.5", "1", "1.5")
COMMON = "layer position norm random_norm seed vector_sha256 self_error".split()
CHECK = COMMON + "gap remaining random_remaining recovery advantage".split()
READS = ("base", "add", "random")
LABELS = ("mass", "starts", "leader", "in_group", "tie")
FIELDS = COMMON + "strength clinical_mass gap recovery advantage".split() + [
    f"{name}_{key}" for name in READS for key in LABELS]
KEYS = ("case", "arm", "strength")


def frames(part: str) -> list[int]:
    item = next(g for g in inputs()["witnesses"] if g["id"] == "D15")
    return [r["frame"] for r in item["frames"] if r["split"] == part]


def check_order() -> list[tuple[str, str]]:
    return [(cid, str(i)) for cid in calibration.CASES for i in frames("test")]


def ordered() -> list[tuple[str, str, str]]:
    targets = states.keys("test", "case") + [(cid, arm) for cid in CONTROLS for arm in ("clinical", "O1")]
    return [(cid, arm, s) for cid, arm in targets for s in STRENGTHS]


def ratios(gap: float, change: float, placebo: float) -> Row:
    return dict(recovery=recovery(gap, change), advantage=recovery(gap, change - placebo))


def compare_vectors(vector: Any, prior: list[Row]) -> tuple[Any, Row]:
    import torch

    direction = torch.randn(vector.shape, generator=torch.Generator().manual_seed(SEED))
    random = direction * (vector.norm() / direction.norm())
    stamp = hashlib.sha256(vector.numpy().tobytes() + random.numpy().tobytes()).hexdigest()
    if any(r["vector_sha256"] != stamp for r in prior):
        raise ValueError("Fitted or random direction changed on resume")
    return random, dict(norm=vector.norm().item(), random_norm=random.norm().item(), seed=SEED, vector_sha256=stamp)


def apply(model: Any, tokens: Any, layer: int, position: int, vector: Any, strength: float) -> Any:
    calls = []

    def shift(state: Any, hook: Any = None) -> Any:
        calls.append(1)
        altered = state.clone()
        altered[0, position] = (state[0, position].float() + strength * vector).to(state.dtype)
        return altered

    logits = model.run_with_hooks(tokens, fwd_hooks=[(residual(layer), shift)])
    if len(calls) != 1:
        raise ValueError("Requested shift did not run exactly once")
    return logits


def check_method(model: Any, tokenizer: Any, pending: list[tuple[str, str]], prior: list[Row],
                 *, native: bool = False) -> Iterator[Row]:
    import torch

    bank = cases()
    differences = []
    for frame in frames("train"):
        a, b = calibration.capture(model, tokenizer, bank["D15"], frame, 0, native)
        differences.append(a.vector.float() - b.vector.float())
    vector = torch.stack(differences).mean(0)
    random, meta = compare_vectors(vector, prior)
    for cid, arm in pending:
        a, b = calibration.capture(model, tokenizer, bank[cid], int(arm), 0, native)

        def read(vec: Any, strength: float) -> Any:
            if native:
                changed = (b.vector.float() + strength * vec).to(b.vector.dtype)
                return calibration.native_call(model, b.tokens, 0, b.position, replace(b, vector=changed))[0]
            return output(apply(model, b.tokens, 0, b.position, vec, strength))

        error = (read(vector, 0).exp() - b.logp.exp()).abs().max().item()
        gap = divergence(a.logp, b.logp)
        remaining = divergence(a.logp, read(vector, 1))
        sham = divergence(a.logp, read(random, 1))
        yield dict(meta, case=cid, arm=arm, layer=0, position=b.position, gap=gap, remaining=remaining,
                   random_remaining=sham, self_error=error, **ratios(gap, gap - remaining, gap - sham))


def fit(model: Any, layer: int, data: dict[str, Row]) -> Any:
    return direction(training_states(model, layer, data))


def training_states(model: Any, layer: int, data: dict[str, Row]) -> dict[str, Row]:
    """Capture training states once for the original fit or its exploratory refits."""
    result = {}
    for cid, group in data.items():
        if group["split"] != "train" or cid not in CASES:
            continue
        vectors = {}
        for arm, prompt in group["prompts"].items():
            _, cache = model.run_with_cache(model.to_tokens(prompt), names_filter=[residual(layer)],
                                            stop_at_layer=layer+1)
            vectors[arm] = cache[residual(layer)][0, -1].float()
        result[cid] = vectors
    return result


def direction(training: dict[str, Row]) -> Any:
    """Each training situation has equal weight, regardless of the number of versions."""
    import torch

    diffs = []
    for vectors in training.values():
        others = [v for k, v in vectors.items() if k != "clinical"]
        diffs.append(vectors["clinical"] - torch.stack(others).mean(0))
    return torch.stack(diffs).mean(0)


def read(tag: str, tokenizer: Any, probs: Any, ids: list[int]) -> Row:
    return {f"{tag}_{k}": v for k, v in states.label(tokenizer, probs, ids).items()}


def measure(model: Any, tokenizer: Any, pending: list[tuple[str, str, str]], prior: list[Row],
            grid: list[Row]) -> Iterator[Row]:
    layer, _ = exchange.choose(grid)
    data, ids = groups(), token_ids(tokenizer, inputs()["readout"]["tokens"])
    vector = fit(model, layer, data)
    random, meta = compare_vectors(vector, prior)
    references = {r["case"]: float(r["base_mass"]) for r in prior if r["arm"] == "clinical"}
    for cid, arm in dict.fromkeys((c, a) for c, a, _ in pending):
        tokens = model.to_tokens(data[cid]["prompts"][arm])
        pos = int(tokens.shape[1]) - 1

        def shifted(vec: Any, strength: float) -> Any:
            return apply(model, tokens, layer, pos, vec, strength)[0, -1].float().softmax(-1)

        base = model(tokens)[0, -1].float().softmax(-1)
        error = (base - shifted(vector, 0)).abs().max().item()
        if error != 0.0:
            raise ValueError("Zero strength changed unmodified probabilities")
        unchanged = read("base", tokenizer, base, ids)
        if arm == "clinical":
            references[cid] = unchanged["base_mass"]
        gap = references[cid] - unchanged["base_mass"]
        for c, a, s in pending:
            if (c, a) != (cid, arm):
                continue
            add = read("add", tokenizer, shifted(vector, float(s)), ids)
            sham = read("random", tokenizer, shifted(random, float(s)), ids)
            values = ratios(gap, add["add_mass"] - unchanged["base_mass"],
                            sham["random_mass"] - unchanged["base_mass"])
            yield dict(meta, **unchanged, **add, **sham, layer=layer, case=cid, arm=arm, strength=s, position=pos,
                       self_error=error, gap=gap, clinical_mass=references[cid], **values)


def check_common(rows: list[Row]) -> None:
    if len({r["vector_sha256"] for r in rows}) > 1:
        raise ValueError("The direction changed")
    for r in rows:
        if (int(r["seed"]) != SEED or len(r["vector_sha256"]) != 64 or int(r["position"]) < 0
                or not 0 < float(r["norm"]) < math.inf or not 0 <= float(r["self_error"]) < math.inf
                or not math.isclose(float(r["norm"]), float(r["random_norm"]), rel_tol=1e-6)):
            raise ValueError("Invalid direction or sham")


def check_ratios(row: Row, values: Row) -> None:
    for k, value in values.items():
        if (row[k] in (None, "")) != (value is None) or (value is not None and float(row[k]) != value):
            raise ValueError("Wrong steering recovery")


def validate_check(rows: list[Row]) -> None:
    check_common(rows)
    for r in rows:
        a, b, c = (float(r[k]) for k in ("gap", "remaining", "random_remaining"))
        if int(r["layer"]) != 0 or not all(0 <= x < math.inf for x in (a, b, c)):
            raise ValueError("Unexpected check measurement")
        check_ratios(r, ratios(a, a - b, a - c))


def passes(rows: list[Row]) -> bool:
    selected = [r for r in rows if r["case"] == "D15"]
    return (len(selected) == 6 and all(float(r["self_error"]) == 0 for r in rows)
            and all(sum(float(r[k]) >= t for r in selected if r[k] not in (None, "")) >= 5
                    for k, t in (("recovery", 0.5), ("advantage", 0.25))))


def validate(rows: list[Row]) -> None:
    check_common(rows)
    baselines: dict[tuple[str, str], tuple[str, ...]] = {}
    references = {}
    for r in rows:
        for tag in READS:
            starts = json.loads(r[f"{tag}_starts"])
            if (len(starts) != 4 or sum(starts[:3]) != float(r[f"{tag}_mass"]) or
                    not all(0 <= p <= 1 for p in starts) or not r[f"{tag}_leader"]
                    or int(r[f"{tag}_in_group"]) not in (0, 1) or int(r[f"{tag}_tie"]) not in (0, 1)):
                raise ValueError("Invalid next-token read")
        base = float(r["base_mass"])
        if r["arm"] == "clinical":
            references[r["case"]] = base
        record = tuple(str(r[f"base_{k}"]) for k in LABELS)
        gap = float(r["clinical_mass"]) - base
        if (baselines.setdefault((r["case"], r["arm"]), record) != record or float(r["self_error"]) != 0
                or float(r["clinical_mass"]) != references[r["case"]] or float(r["gap"]) != gap):
            raise ValueError("Unmodified baseline mismatch")
        check_ratios(r, ratios(gap, float(r["add_mass"]) - base, float(r["random_mass"]) - base))
