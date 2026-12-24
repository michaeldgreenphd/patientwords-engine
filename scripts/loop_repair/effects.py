"""Exploratory within-batch log odds, uninterpolated generation and matched control checks."""

from __future__ import annotations

import math
from collections.abc import Iterator

from . import Row, read
from .design import RULES
from .screen import leading, membership
from .sweep import plan_path, results

ARMS = ["donor", "self", "unrelated", "different", "random"]


def log_mass(values: list[float]) -> float:
    """Stable even if every individual probability would round to zero."""
    if not values or not all(math.isfinite(x) for x in values):
        raise ValueError("Undefined probability mass")
    peak = max(values)
    return peak + math.log(math.fsum(math.exp(v-peak) for v in values))


def channels(case: Row, pieces: dict[str, list[int]], space: bool) -> list[list[tuple[int, ...]]]:
    """Single pieces as listed. The separate two-piece test is one path per word."""
    if space:
        spec = read(RULES)["extension"]
        a, b = [tuple(pieces[spec[k]]) for k in ("positive", "negative")]
        if len(a) != 2 or len(b) != 1 or a[0] == b[0]:
            raise ValueError("Unexpected extension tokenization")
        return [[a], [b]]
    sets = [sorted({tuple(pieces[t]) for t in case[k] if len(pieces[t]) == 1}) for k in ("care", "other")]
    if set(sets[0]).intersection(sets[1]):
        raise ValueError("Non-disjoint score lexicon")
    return sets


def odds(watch: list[int], logp: list[list[float]], groups: list[list[tuple[int, ...]]]) -> Row:
    """No contribution from a split phrase in the primary single-piece contrast."""
    table = [dict(zip(watch, row, strict=True)) for row in logp]
    if len(set(watch)) != len(watch) or len(groups) != 2:
        raise ValueError("Non-unique or missing observations")
    masses = []
    for group in groups:
        paths = [sum(table[j][piece] for j, piece in enumerate(path)) for path in group]
        masses.append(log_mass(paths) if paths else None)
    a, b = masses
    return dict(log_care=a, log_other=b, L=a-b if None not in (a, b) else None)


def share(medical: float | None, everyday: float | None, treated: float | None, reverse: bool) -> Row:
    if None in (medical, everyday, treated):
        return dict(gap=None, gain=None, share=None)
    assert medical is not None and everyday is not None and treated is not None
    gap = medical-everyday
    gain = medical-treated if reverse else treated-everyday
    return dict(gap=gap, gain=gain, share=gain/gap if gap > 0 else None)


def measure(key: str, setting: str, case: Row, data: Row, block: Row, space: bool) -> Row:
    inputs = data[key]
    groups = channels(case, inputs["pieces"], space)
    component, layer, turns, position, direction = setting.split(".")
    reverse = direction == "reverse"
    base = [r for r in block["rows"] if r["label"][:2] == [key, "base"]]
    copies = [r for r in block["rows"] if r["label"][:2] == [key, setting]]
    if ([r["label"][2] for r in base] != [0, 1, 2, 3]
            or [r["label"][2] for r in copies] != ARMS or direction not in ("forward", "reverse")):
        raise ValueError("Incomplete set of comparisons")
    target = base[0 if reverse else 1]
    same = copies[1]
    exact = same["diff"] == 0 and same["ids"] == target["ids"] and same["first"] == target["first"]

    def score(row: Row) -> Row:
        if len(row["logp"]) != (2 if space else 1):
            raise ValueError("Missing distribution")
        log = odds(block["watch"], row["logp"], groups)
        if "logits" in row:
            # Eliminate float32 normalizer noise. The common first step cancels
            # even for the split word. The second step still needs normalization.
            scores = row["logits"][:1] + row["logp"][1:]
            log["L"] = odds(block["watch"], scores, groups)["L"]
        word = leading(row["text"]) if not space else None
        return dict(log, first_id=row["first"], word=word, category=membership(word, case), max_abs=row["diff"])

    med, every, unrelated, different = [score(r) for r in base]
    obs = {arm: score(r) for arm, r in zip(ARMS, copies, strict=True)}
    for r in obs.values():
        r.update(share(med["L"], every["L"], r["L"], reverse))
        if space or None in (med["category"], every["category"], r["category"]):
            r["switch"] = None
        else:
            hit = (r["category"] != "care") if reverse else r["category"] == "care"
            r["switch"] = med["category"] == "care" and every["category"] != "care" and hit
    other_gains = [obs[a]["gain"] for a in ARMS[1:]]
    beats = None if any(v is None for v in other_gains) else obs["donor"]["gain"] > max(other_gains) + 1e-5
    return dict(pair=key, setting=setting, component=component, layer=int(layer), passes=turns,
                direction=direction, position=position,
                endpoint="continuation" if space else "listed", exact=exact,
                random_error=block["norms"]["max_relative"], n_care=len(groups[0]), n_other=len(groups[1]),
                gap=obs["donor"]["gap"], beats_all=beats, med=med, every=every,
                unrelated_base=unrelated, different_base=different, arms=obs)


def comparisons(name: str, partial: bool = False) -> Iterator[Row]:
    plan = read(plan_path(name))
    for run, group, data, result in results(name, partial):
        space = plan["groups"][group].get("space", False)
        for r in result["rows"]:
            k, s, arm = r["label"]
            if arm == "donor":
                yield dict(measure(k, s, plan["cases"][k], data, result, space), run=run, group=group)


def flatten(row: Row) -> Row:
    record = {k: v for k, v in row.items() if not isinstance(v, dict)}
    for prefix in ("med", "every", "unrelated_base", "different_base"):
        record.update({f"{prefix}_{k}": v for k, v in row[prefix].items()})
    for arm in ARMS:
        record.update({f"{arm}_{k}": v for k, v in row["arms"][arm].items()})
    return record
