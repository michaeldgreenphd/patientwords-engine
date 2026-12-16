"""Exact token reads and the exploratory reproduction stop, before fresh prompts."""

from __future__ import annotations

import json
from collections.abc import Iterator
from decimal import Decimal
from statistics import median
from typing import Any

from .. import Row
from ..readout import compact
from . import CASES, COMMON, MAIN, ROOT, bank, digest, inputs, load, prompts

HOSTED_SHA = "1dc4a1d9e5646a4a1e2a9414c524776038e6a667ec9607261ff5edd4aa898901"
READS = "prompt length token_ids p1 p2 p3 p4 mass top5 top_tie leader in_group flagged".split()
FIELDS = COMMON + READS + "seed source hosted visible5 difference within drop flip".split()
Key = tuple[str, str]


def token_ids(tokenizer: Any, words: list[str]) -> list[int]:
    """Use the first encoded piece of each literal, never a union of vocabulary prefixes."""
    result = []
    for word in words:
        pieces = tokenizer(word, add_special_tokens=False)["input_ids"]
        if not pieces or pieces[0] == tokenizer.unk_token_id:
            raise ValueError(f"Unrepresentable answer {word!r}")
        first = tokenizer.decode([pieces[0]], clean_up_tokenization_spaces=False)
        if not first.strip() or not word.startswith(first):
            raise ValueError(f"First piece {first!r} does not match {word!r}")
        result.append(pieces[0])
    if len(result) != 4 or len(set(result)) != 4:
        raise ValueError("Need four distinct answer token IDs")
    return result


def read(model: Any, tokenizer: Any, prompt: str, ids: list[int], flags: list[str], *,
         native: bool = False) -> Row:
    """Do one unbatched forward pass. Resolve ties deterministically, including at rank five."""
    if native:
        tokens = tokenizer(prompt, add_special_tokens=True, return_tensors="pt").input_ids
        logits = model(tokens).logits
    else:
        tokens = model.to_tokens(prompt)
        logits = model(tokens)
    probs = logits[0, -1].float().softmax(-1)
    floor = probs.topk(5).values[-1]
    candidates = (probs >= floor).nonzero().flatten().tolist()
    top = sorted(zip(candidates, probs[candidates].tolist()), key=lambda x: (-x[1], x[0]))[:5]
    choices = [[i, tokenizer.decode([i], clean_up_tokenization_spaces=False), p] for i, p in top]
    values = probs[ids].tolist()
    return dict(prompt=prompt, length=int(tokens.shape[-1]), token_ids=compact(ids),
                **{f"p{i}": value for i, value in enumerate(values, 1)}, mass=sum(values[:3]),
                top5=compact(choices), top_tie=int(top[0][1] == top[1][1]), leader=choices[0][1],
                in_group=int(top[0][0] in ids[:3]), flagged=int(choices[0][1] in flags))


def baseline() -> dict[Key, Row]:
    if digest(ROOT / "hosted.csv") != HOSTED_SHA:
        raise ValueError("The pre-run hosted comparison changed")
    return {(row["case"], row["arm"]): row for row in load("hosted") if row["case"] in MAIN}


def within(value: float | str, target: float | str) -> bool:
    return abs(Decimal(str(value)) - Decimal(str(target))) <= Decimal("0.03")


def reproduction(rows: list[Row], targets: dict[Key, Row]) -> tuple[int, int, bool | None]:
    """Count only clinical and selected case rows. Require the controls to finish too."""
    counts = []
    seen = set()
    for row in rows:
        key = (row["case"], row["arm"])
        if key in seen:
            raise ValueError("Duplicate prompt")
        seen.add(key)
        if key in targets and key[0] in CASES:
            counts.append(within(row["mass"], targets[key]["visible_mass"]))
    complete = len(targets) == 39 and len(counts) == 23 and seen.issuperset(targets)
    return sum(counts), len(counts), sum(counts) >= 20 if complete else None


def ordered() -> list[Key]:
    entries = bank()
    keys = [(cid, arm) for cid in MAIN for arm in prompts(entries[cid])]
    return sorted(keys, key=lambda key: key[1].startswith("N"))


def paired(measurement: Row, ref: Row, original: Row | None, *, native: bool = False) -> Row:
    mass = float(measurement["mass"])
    ids = json.loads(measurement["token_ids"])[:3]
    visible = sum(p for i, _, p in json.loads(measurement["top5"]) if i in ids)
    # The archived reference is Gemma only. A second model shares the prompt ID but has no hosted target.
    reference = None if native else original
    return dict(source=original["source"] if original else "",
                hosted=reference["visible_mass"] if reference else "", visible5=visible,
                difference=mass - float(reference["visible_mass"]) if reference else "",
                within=int(within(mass, reference["visible_mass"])) if reference else "",
                drop=float(ref["mass"]) - mass,
                flip=int(bool(int(ref["in_group"])) and not int(measurement["in_group"])))


def screen(model: Any, tokenizer: Any, prior: list[Row], stats: Row, *,
           native: bool = False, reproduce_only: bool = False) -> Iterator[Row]:
    targets = baseline()
    spec = inputs()
    reads = spec["readout"]
    entries = bank()
    ids = token_ids(tokenizer, reads["tokens"])
    stats["tokens"] = dict(zip(reads["tokens"], ids))
    seen = {(r["case"], r["arm"]): r for r in prior}
    for cid, arm in ordered():
        if (cid, arm) in seen:
            continue
        if not native and arm.startswith("N"):
            votes, n, passed = reproduction(list(seen.values()), targets)
            stats.update(matches=votes, n=n, reproduction=passed)
            if passed is not True or reproduce_only:
                print(f"Stopping at reproduction: {votes}/{n}", flush=True)
                return
        prompt = prompts(entries[cid])[arm]
        raw = read(model, tokenizer, prompt, ids, reads["flag"], native=native)
        ref = raw if arm == "clinical" else seen[cid, "clinical"]
        compare = paired(raw, ref, targets.get((cid, arm)), native=native)
        row = dict(case=cid, arm=arm, seed=spec["seed"], **raw, **compare)
        seen[cid, arm] = row
        yield row


def check_probabilities(row: Row) -> None:
    probs = [float(row[f"p{i}"]) for i in range(1, 5)]
    top = json.loads(row["top5"])
    ids = json.loads(row["token_ids"])
    if (len(top) != 5 or len({i for i, _, _ in top}) != 5 or len(ids) != 4 or len(set(ids)) != 4
            or int(row["length"]) < 1 or not all(0 <= v <= 1 for v in probs + [p for _, _, p in top])
            or sum(probs) > 1.00001 or sum(p for _, _, p in top) > 1.00001
            or sum(probs[:3]) != float(row["mass"]) or top[0][1] != row["leader"]
            or (top[0][0] in ids[:3]) != int(row["in_group"])
            or (top[0][1] in inputs()["readout"]["flag"]) != int(row["flagged"])
            or (top[0][2] == top[1][2]) != int(row["top_tie"])
            or top != sorted(top, key=lambda x: (-x[2], x[0]))):
        raise ValueError("Inconsistent probability or ranking")
    by_id = {i: p for i, _, p in top}
    for i, p in zip(ids, probs):
        if (i in by_id and by_id[i] != p) or (i not in by_id and p > top[-1][2]):
            raise ValueError("Exact answer disagrees with the top five")


def validate(rows: list[Row], *, native: bool = False) -> None:
    targets, entries = baseline(), bank()
    actual = [(r["case"], r["arm"]) for r in rows]
    if actual != ordered()[:len(actual)] or len({r["token_ids"] for r in rows}) > 1:
        raise ValueError("The screen must follow the frozen order and tokenization")
    if not native and len(rows) > len(targets) and reproduction(rows, targets)[-1] is not True:
        raise ValueError("Reproduction did not pass")
    refs = {}
    for row in rows:
        cid, arm = row["case"], row["arm"]
        if row["prompt"] != prompts(entries[cid])[arm] or int(row["seed"]) != inputs()["seed"]:
            raise ValueError("Prompt or seed changed")
        check_probabilities(row)
        if arm == "clinical":
            refs[cid] = row
        expected = paired(row, refs[cid], targets.get((cid, arm)), native=native)
        if any(str(row[key]) != str(value) for key, value in expected.items()):
            raise ValueError("Inconsistent paired comparison")


def eligible(rows: list[Row]) -> list[str]:
    if len(rows) != len(ordered()) or reproduction(rows, baseline())[-1] is not True:
        raise ValueError("Need a full reproduced screen")
    return [cid for cid in CASES if median(float(r["drop"]) for r in rows
            if r["case"] == cid and r["arm"].startswith("N")) >= 0.15]
