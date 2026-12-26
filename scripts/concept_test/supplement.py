"""Recount the optional model-made reading of the exploratory Qwen descriptions."""

from __future__ import annotations

import math

from . import DATA, Row, read
from .inputs import items
from .readers import text_id
from .records import observations
from .verbalize import PIN, SPEC, protocol, vector_hash

REVIEW = DATA / "nla_review.json"
LABELS = ("grounded", "false_content", "false_form", "unsupported")
COUNTS = (*LABELS, "false")


def descriptions() -> list[Row]:
    """Validate the original position, saved vector, seed, order and stop in every draw."""
    spec = protocol()
    config = spec["decoding"]
    prior = {r["id"]: (path, r) for m, path, r in observations("edits", "examples") if m == spec["base"]}
    cases = items("examples")
    found = {}
    for model, path, row in observations("verbalize", "examples"):
        key = row["id"]
        if key in found or key not in spec["tasks"] or model != spec["base"]:
            raise ValueError("Unexpected or duplicated NLA input")
        found[key] = path, row
    if set(found) != set(spec["tasks"]):
        raise ValueError("Missing NLA input")
    result = []
    for index, key in enumerate(spec["tasks"]):
        path, state = found[key]
        uid, side = key.split("__")
        original, pair = prior[uid]
        before = pair["before"][side]
        vector = state["vector"]
        if (state["stage1_source"] != f"{original}/before/{side}" or state["sentence"] != before["text"]
                or state["term"] != cases[uid]["sides"][side]["term"] or state["position"] != before["span"][-1]
                or state["layer"] != spec["layer"] or len(vector) != spec["width"]
                or not all(math.isfinite(x) for x in vector) or not any(vector) or vector_hash(vector) != state["sha256"]
                or not 0 <= state["self_max_error"] <= 1e-5 or state["seed"] != spec["first_seed"] + index
                or len(state["samples"]) != config["num_return_sequences"]):
            raise ValueError("Inconsistent NLA state")
        for i, sample in enumerate(state["samples"]):
            tokens = sample["token_ids"]
            if (sample["sample"] != i+1 or not isinstance(sample["text"], str)
                    or not 0 < len(tokens) <= config["max_new_tokens"]
                    or sample["ended"] is not (tokens[-1] in config["eos_token_id"])
                    or set(tokens[:-1]).intersection(config["eos_token_id"])
                    or (not sample["ended"] and len(tokens) != config["max_new_tokens"])):
                raise ValueError("Inconsistent NLA sample")
            result.append(dict(id=key, sample=i+1, source=f"{path}/samples/{i}", sha256=text_id(sample["text"]),
                               seed=state["seed"], tokens=len(tokens), ended=sample["ended"], model=spec["base"],
                               layer=state["layer"], position=state["position"], stage1_source=state["stage1_source"]))
    return result


def attach(review: Row, draws: list[Row]) -> list[Row]:
    if (review["status"] != "exploratory" or review["scoring"] != "model-made" or review["reader"] != "Codex"
            or review["protocol_sha256"] != PIN or len(review["rows"]) != len(draws)):
        raise ValueError("Missing or incompatible NLA review")
    table = []
    for i, (entry, draw) in enumerate(zip(review["rows"], draws, strict=True)):
        if any(entry[k] != draw[k] for k in ("id", "sample", "source", "sha256")):
            raise ValueError("Review refers to another NLA sample")
        if not all(isinstance(entry[k], list) for k in LABELS):
            raise ValueError("Expected a list of claims per label")
        claims = [c for k in LABELS for c in entry[k]]
        if (any(not isinstance(c, str) or not c.strip() for c in claims)
                or len(set(claims)) != len(claims) or bool(claims) == bool(entry.get("no_claim_reason"))):
            raise ValueError("Invalid claims or missing reason")
        table.append(dict(status="exploratory", unit="description", scoring="model-made", **draw,
                          review_source=f"{REVIEW.name}#/rows/{i}", claims=len(claims),
                          false=len(entry["false_content"]) + len(entry["false_form"]),
                          **{k: len(entry[k]) for k in LABELS}))
    return table


def totals(rows: list[Row]) -> Row:
    return dict(samples=len(rows), ended=sum(r["ended"] for r in rows), cut=sum(not r["ended"] for r in rows),
                no_claim=sum(not r["claims"] for r in rows),
                samples_with_false_and_unsupported=sum(bool(r["false"] and r["unsupported"]) for r in rows),
                samples_with={k: sum(r[k] > 0 for r in rows) for k in COUNTS},
                claims=dict(total=sum(r["claims"] for r in rows), **{k: sum(r[k] for r in rows) for k in COUNTS}))


def analyze() -> tuple[list[Row], Row]:
    rows = attach(read(REVIEW), descriptions())
    states = {uid: totals([r for r in rows if r["id"] == uid]) for uid in protocol()["tasks"]}
    return rows, dict(status="exploratory", role="curiosity only", table="nla.csv", protocol=SPEC.name,
                      protocol_sha256=PIN, review=REVIEW.name, scoring="model-made", reader="Codex",
                      states=states, all=totals(rows))
