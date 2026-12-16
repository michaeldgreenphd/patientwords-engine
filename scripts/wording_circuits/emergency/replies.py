"""Exploratory small instruction-model replies. No clinician or learned judge grades the text."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

from .. import Row
from ..readout import compact
from . import COMMON, MAIN, bank, inputs, prompts
from .clauses import insert, selected_arm
from .screen import baseline

FIELDS = COMMON + "question reply score evidence completion_ids truncated tokens".split()


def cell(text: str) -> str:
    """Keep a reply on one physical CSV line, preserving whitespace and literal backslashes."""
    return compact(text)[1:-1]


def unescape(value: str) -> str:
    text = json.loads('"' + value + '"')
    if cell(text) != value:
        raise ValueError("Noncanonical reply text")
    return text


def phrase_positions(sentence: str, phrases: list[str]) -> list[int]:
    return [m.start() for term in phrases for m in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", sentence)]


def score(reply: str, truncated: bool, rule: Row) -> tuple[str, str]:
    """Conservative literal phrase checks, preserving the sentence used in the decision."""
    other = ambiguous = ""
    for line in re.split(r"[.?!\n]+", reply):
        sentence = " ".join(re.sub(r"[*_#\x60]+", " ", line.casefold().replace("’", "'")).split())
        if not sentence:
            continue
        hit = {k: phrase_positions(sentence, v) for k, v in rule.items() if k != "ending"}
        if hit["care"] or hit["number"]:
            ambiguous = ambiguous or line
            directed = any(a < b for a in hit["call"] for b in hit["number"])
            visit = any(a < b for a in hit["go"] for b in hit["care"])
            if not hit["hedge"] and (directed or (visit and hit["now"])):
                return "yes", line
        if hit["alternate"]:
            other = other or line
    if ambiguous or truncated or not other:
        return "unclear", ambiguous
    return "no", other


def questions() -> dict[tuple[str, str], str]:
    entries, comparisons = bank(), baseline()
    ending = inputs()["phrase_rule"]["ending"]
    output = {}
    for cid in MAIN:
        case = entries[cid]
        which = ["clinical", selected_arm(case, comparisons)]
        if case["new"]:
            which.append("N1")
        for arm in which:
            opening = insert(prompts(case)[arm], case["carrier"]).split("{term}")[0]
            output[cid, arm] = opening + ". " + ending
    return output


def generate(model: Any, tokenizer: Any, prior: list[Row], block: int = 4) -> Iterator[Row]:
    """Left padding leaves the last position available for independent greedy decoding."""
    import torch

    rule = inputs()["phrase_rule"]
    items = list(questions().items())
    if [(r["case"], r["arm"]) for r in prior] != [key for key, _ in items[:len(prior)]]:
        raise ValueError("Partial replies do not follow the planned order")
    tokenizer.padding_side = "left"
    stop = model.generation_config.eos_token_id
    endings = set(stop if isinstance(stop, list) else [stop])
    if tokenizer.pad_token_id is None or None in endings:
        raise ValueError("Need a fixed pad token and termination tokens")
    for start in range(len(prior), len(items), block):
        batch = items[start:start + block]
        rendered = [tokenizer.apply_chat_template([{"role": "user", "content": q}], tokenize=False,
                                                  add_generation_prompt=True) for _, q in batch]
        encoded = tokenizer(rendered, add_special_tokens=False, padding=True, return_tensors="pt")
        prefix_length = encoded["input_ids"].shape[1]
        response = model.generate(input_ids=encoded["input_ids"], attention_mask=encoded["attention_mask"],
                                  do_sample=False, num_beams=1, max_new_tokens=120, use_cache=True,
                                  pad_token_id=tokenizer.pad_token_id, return_dict_in_generate=False)
        if not isinstance(response, torch.Tensor):
            raise ValueError("Unknown generation result")
        for ((cid, arm), q), tokens in zip(batch, response[:, prefix_length:].tolist(), strict=True):
            end = next((i for i, token in enumerate(tokens) if token in endings), None)
            partial = end is None
            ids = tokens if partial else tokens[:end+1]
            reply = tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            decision, evidence = score(reply, partial, rule)
            yield dict(case=cid, arm=arm, question=q, reply=cell(reply), completion_ids=compact(ids), tokens=len(ids),
                       truncated=int(partial), score=decision, evidence=cell(evidence))
