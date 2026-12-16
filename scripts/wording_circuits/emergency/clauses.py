"""Exploratory paired additions and their signed effects. No inference in the matching step."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from statistics import median
from typing import Any

from .. import Row
from ..hooks import matching_fillers, token_span
from . import MAIN, POSITIVES, bank, inputs, prompts

CONDITIONS = ("cost", "distance", "belief")


def effect(none: float, clause: float, fillers: list[float]) -> Row:
    """Keep raw shares on tiny nonzero gaps. A reversal never votes for a decrease."""
    if len(fillers) != 3 or not all(0 <= p <= 1 for p in [none, clause, *fillers]):
        raise ValueError("Need the baseline, the clause and all three filler probabilities")
    middle = median(fillers)
    a, b, c = (Decimal(str(p)) for p in (none, clause, middle))
    gap = a - b
    share = float((c - b) / gap) if gap else None
    small = abs(gap) < Decimal("0.05")
    return dict(drop=float(gap), filler_mass=middle, filler_drop=float(a-c), contrast=float(c-b),
                share=share, no_effect=int(small), increased=int(gap < 0),
                reaches_half=int(not small and gap > 0 and share is not None and share >= 0.5))


def insert(prompt: str, carrier: str) -> str:
    """Put the slot before the original comma or space. Keep all original characters."""
    before, sep, after = prompt.rpartition(" " + carrier)
    if not before or not sep or after or "{" in prompt or "}" in prompt:
        raise ValueError("Missing or ambiguous carrier ending")
    tail = sep
    if before.endswith(","):
        before, tail = before[:-1], "," + sep
    return before + "{term}" + tail


def matching(model: Any, template: str, text: str, options: Iterable[str]) -> dict[str, list[int]]:
    """Use the rerun's offset test, requiring equal token flanks on each side."""
    c = {"rewordings": [{"carrier": template}]}
    changed = model.to_tokens(template.format(term=text))
    span = token_span(model, c, 1, text, changed)
    return {word: span for word, _ in matching_fillers(model, c, 1, changed, span, list(options))
            if word != text}


def match_all(model: Any, templates: list[str], text: str, options: list[str]) -> list[str]:
    by_template = [matching(model, t, text, options) for t in templates]
    if not by_template:
        raise ValueError("Missing templates")
    return [word for word in dict.fromkeys(options) if all(word in hits for hits in by_template)]


def selected_arm(case: Row, targets: dict[tuple[str, str], Row]) -> str:
    """The reference is shared. Find the lowest *hosted* mass, with input order breaking ties."""
    keys = [arm for arm in prompts(case) if arm.startswith("O")]
    return min(keys, key=lambda arm: float(targets[case["id"], arm]["visible_mass"]))


def fallback(spec: Row, assigned: set[str]) -> list[str]:
    """Only P1 can use the fixed, unused main fillers after exhausting its own list."""
    pool = [*spec["originals"]]
    for c in spec["cases"]:
        if c["id"] in MAIN:
            pool.extend(c["fillers"])
    return [text for text in dict.fromkeys(pool) if text not in assigned]


def design(model: Any, targets: dict[tuple[str, str], Row]) -> dict[str, Row]:
    """Choose only from pre-measurement strings. Use one set for both wordings of a sentence."""
    spec, cases = inputs(), bank()
    result: dict[str, Row] = {}
    originals = spec["originals"]
    for group in ("case", "control"):
        used: set[str] = set()
        for cid in MAIN:
            c = cases[cid]
            if c["kind"] != group:
                continue
            texts = prompts(c)
            pair = {k: texts[k] for k in ("clinical", selected_arm(c, targets))}
            frames = {k: insert(v, c["carrier"]) for k, v in pair.items()}
            fillers = []
            for key in CONDITIONS:
                options = [f for f in originals + c["fillers"] if f not in used]
                matches = match_all(model, list(frames.values()), spec["clauses"][key], options)
                if not matches:
                    raise ValueError(f"No preplanned filler for {cid} {key}")
                fillers.append(matches[0])
                used.add(matches[0])
            result[cid] = dict(frames=frames, none=pair, fillers=fillers, clauses=spec["clauses"])
    for cid in POSITIVES:
        c = cases[cid]
        before, term, after = c["slot"]
        template = before + "{term}" + after
        fills = match_all(model, [template], term, c["fillers"])[:3]
        if cid == POSITIVES[0] and len(fills) < 3:
            assigned = {f for main in MAIN for f in result[main]["fillers"]}
            options = fallback(spec, assigned.union(c["fillers"]))
            fills.extend(match_all(model, [template], term, options)[:3-len(fills)])
        if len(fills) != 3 or template.format(term=term) != c["old"][0]:
            size = len(token_span(model, {"rewordings": [{"carrier": template}]}, 1, term,
                                  model.to_tokens(template.format(term=term))))
            raise ValueError(f"Unmatched positive comparison {cid} ({len(fills)} matches at {size} tokens)")
        result[cid] = dict(frames={"clinical": template}, none={"clinical": c["clinical"]},
                           fillers=fills, clauses={"belief": term})
    return result
