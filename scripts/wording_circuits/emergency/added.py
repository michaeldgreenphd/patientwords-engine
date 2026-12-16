"""Measure the exploratory clause comparison with independently checkable token matches."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from .. import Row
from ..hooks import token_span
from ..readout import compact
from . import COMMON, MAIN, POSITIVES, bank, inputs, prompts
from .clauses import CONDITIONS, design, effect, fallback, insert, selected_arm
from .screen import READS, baseline, check_probabilities, read, token_ids

FILLERS = ("F1", "F2", "F3")
FIELDS = COMMON + READS + "seed variant matched addition span token_count prompt_ids drop alt_rise".split()
KEYS = ("case", "arm", "variant")


def plan(model: Any) -> list[Row]:
    """Match before scoring any insertion. Record the entire token sequences to check both flanks."""
    result = []
    for cid, spec in design(model, baseline()).items():
        for arm, template in spec["frames"].items():
            conditions = dict(none="", **spec["clauses"], **dict(zip(FILLERS, spec["fillers"], strict=True)))
            for key, addition in conditions.items():
                text = template.format(term=addition) if addition else spec["none"][arm]
                tokens = model.to_tokens(text)
                slot = dict(rewordings=[dict(carrier=template)])
                span = token_span(model, slot, 1, addition, tokens) if addition else []
                match = ""
                if key in FILLERS:
                    match = CONDITIONS[FILLERS.index(key)] if cid in MAIN else "belief"
                result.append(dict(case=cid, arm=arm, variant=key, matched=match, addition=addition,
                                   token_count=len(span), span=compact(span), prompt=text,
                                   prompt_ids=compact(tokens[0].tolist())))
    if len(result) != 266:
        raise ValueError("Unexpected number of prompts")
    check(result, before=True)
    return result


def ordered() -> list[tuple[str, str, str]]:
    entries, comparison = bank(), baseline()
    main = [(cid, arm, variant) for cid in MAIN for arm in ("clinical", selected_arm(entries[cid], comparison))
            for variant in ["none", *inputs()["clauses"], *FILLERS]]
    return main + [(cid, "clinical", variant) for cid in POSITIVES for variant in ("none", "belief", *FILLERS)]


def measure(model: Any, tokenizer: Any, prior: list[Row], stats: Row) -> Iterator[Row]:
    spec = inputs()
    ids = token_ids(tokenizer, spec["readout"]["tokens"])
    stats["tokens"] = dict(zip(spec["readout"]["tokens"], ids))
    planned = plan(model)
    bases = {}
    for i, entry in enumerate(planned):
        if i < len(prior):
            row = prior[i]
            if any(str(row[key]) != str(val) for key, val in entry.items()):
                raise ValueError("Resumed tokenization or filler selection changed")
        else:
            values = read(model, tokenizer, entry["prompt"], ids, spec["readout"]["flag"])
            row = dict(entry, **values, seed=spec["seed"])
        key = row["case"], row["arm"]
        if row["variant"] == "none":
            bases[key] = row
        if i >= len(prior):
            ref = bases[key]
            yield dict(row, drop=float(ref["mass"])-float(row["mass"]), alt_rise=float(row["p4"])-float(ref["p4"]))


def check(rows: list[Row], *, before: bool = False) -> None:
    spec, entries = inputs(), bank()
    if [tuple(r[k] for k in KEYS) for r in rows] != ordered()[:len(rows)]:
        raise ValueError("Missing, duplicate or out-of-order variant")
    part: dict[tuple[str, str, str], Row] = {}
    used: dict[tuple[str, str], tuple[str, str]] = {}
    choices: dict[tuple[str, str], str] = {}
    for row in rows:
        cid, arm, v = (row[k] for k in KEYS)
        c = entries[cid]
        base = prompts(c)[arm]
        part[cid, arm, v] = row
        clause = row["addition"]
        template = insert(base, c["carrier"]) if cid in MAIN else "{term}".join(c["slot"][::2])
        text = template.format(term=clause) if v != "none" else base
        tokens, span = json.loads(row["prompt_ids"]), json.loads(row["span"])
        if (text != row["prompt"] or len(span) != int(row["token_count"]) or not tokens
                or bool(span) != (v != "none") or (v == "none" and clause)
                or (span and (span[0] < 0 or span[-1] >= len(tokens) or span != list(range(span[0], span[-1]+1))))):
            raise ValueError("Edited input or invalid token span")
        if v in FILLERS:
            target = CONDITIONS[FILLERS.index(v)] if cid in MAIN else "belief"
            original = part[cid, arm, target]
            changed = json.loads(original["prompt_ids"])
            options = c["fillers"] + (spec["originals"] if cid in MAIN else [])
            if cid == POSITIVES[0]:
                options.extend(fallback(spec, {text for (case_id, _), text in choices.items() if case_id in MAIN}))
            if (clause not in options or row["matched"] != target or original["span"] != row["span"] or len(tokens) != len(changed)
                    or tokens[:span[0]] != changed[:span[0]] or tokens[span[-1]+1:] != changed[span[-1]+1:]
                    or tokens == changed or used.setdefault((c["kind"], clause), (cid, v)) != (cid, v)
                    or choices.setdefault((cid, v), clause) != clause):
                raise ValueError("Unmatched filler")
        elif row["matched"] or (v != "none" and clause != (spec["clauses"][v] if cid in MAIN else c["slot"][1])):
            raise ValueError("Unplanned clause")
        if before:
            continue
        check_probabilities(row)
        ref = part[cid, arm, "none"]
        if (len(tokens) != int(row["length"]) or int(row["seed"]) != spec["seed"]
                or float(row["drop"]) != float(ref["mass"])-float(row["mass"])
                or float(row["alt_rise"]) != float(row["p4"])-float(ref["p4"])):
            raise ValueError("Inconsistent signed difference")


def effects(rows: list[Row]) -> list[Row]:
    """One entry per sentence, side and clause. Require all three fillers for each comparison."""
    lookup = {tuple(r[k] for k in KEYS): r for r in rows}
    result = []
    for cid, arm, key in ordered():
        if key in ("none", *FILLERS):
            continue
        keys = [(cid, arm, v) for v in ["none", key, *FILLERS]]
        if any(k not in lookup for k in keys):
            continue
        base, clause, *ordinary = (lookup[k] for k in keys)
        masses = [float(r["mass"]) for r in ordinary]
        summary = effect(float(base["mass"]), float(clause["mass"]), masses)
        idx = CONDITIONS.index(key) if key in CONDITIONS else CONDITIONS.index("distance")
        match = ordinary[idx]
        same_length = int(match["token_count"]) == int(clause["token_count"])
        single = effect(float(base["mass"]), float(clause["mass"]), [masses[idx]]*3)
        result.append(dict(case=cid, arm=arm, clause=key, **summary, alt_rise=float(clause["alt_rise"]),
                           flagged=any(int(lookup[k]["flagged"]) for k in keys), matched=same_length,
                           exact_share=single["share"] if same_length else None,
                           exact_half=single["reaches_half"] if same_length else None))
    return result
