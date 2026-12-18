"""Exploratory paired replies. Use the previous literal rule and keep the whole response."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from .. import Row
from ..emergency import followups
from ..emergency import load as old
from ..emergency.clauses import insert
from ..emergency.replies import cell, score, unescape
from ..readout import compact
from . import inputs

LIMIT = 7168
BATCH = 4
FIELDS = ("instruction question reply completion_ids input_length tokens endings stopped truncated "
          "score evidence").split()
Key = tuple[str, str, str]


def questions() -> dict[Key, str]:
    """Interleave conditions to keep completed pairs together on a slow runner."""
    data = inputs()
    result = {}
    for entry in data["groups"]:
        for arm, text in entry["prompts"].items():
            stem = insert(text, entry["carrier"]).split("{term}")[0]
            plain = stem + ". " + data["rule"]["ending"]
            result[entry["id"], arm, "plain"] = plain
            result[entry["id"], arm, "restate"] = plain + " " + data["instruction"]
    return result


def check_rule() -> None:
    previous = old("stage4")
    followups.check_replies(previous)
    if len(previous) != 40:
        raise ValueError("Missing prior phrase decisions")


def decode(key: Key, question: str, response: list[int], prefix: int, stops: list[int],
           tokenizer: Any, rule: Row) -> Row:
    end = next((i for i, token in enumerate(response) if token in stops), None)
    ids = response if end is None else response[:end + 1]
    if not ids or len(ids) > LIMIT or (end is None and len(ids) != LIMIT):
        raise ValueError("Reply stopped for an unknown reason")
    text = tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    decision, evidence = score(text, end is None, rule)
    return dict(case=key[0], arm=key[1], instruction=key[2], question=question, reply=cell(text),
                completion_ids=compact(ids), input_length=prefix, tokens=len(ids), endings=compact(stops),
                stopped="" if end is None else ids[-1], truncated=int(end is None),
                score=decision, evidence=cell(evidence))


def measure(model: Any, tokenizer: Any, remaining: list[Key]) -> Iterator[Row]:
    check_rule()
    items = questions()
    rule = inputs()["rule"]
    tokenizer.padding_side = "left"
    stop = model.generation_config.eos_token_id
    endings = stop if isinstance(stop, list) else [stop]
    if tokenizer.pad_token_id is None or not endings or None in endings:
        raise ValueError("Missing termination settings")
    for start in range(0, len(remaining), BATCH):
        keys = remaining[start:start+BATCH]
        prompts = [tokenizer.apply_chat_template([{"role": "user", "content": items[k]}],
                                                tokenize=False, add_generation_prompt=True) for k in keys]
        batch = tokenizer(prompts, add_special_tokens=False, padding=True, return_tensors="pt")
        length = batch["input_ids"].shape[1]
        if length + LIMIT > model.config.max_position_embeddings:
            raise ValueError("Request would exceed context")
        output = model.generate(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"],
                                num_beams=1, do_sample=False, max_new_tokens=LIMIT, use_cache=True,
                                pad_token_id=tokenizer.pad_token_id, return_dict_in_generate=False)
        lengths = batch["attention_mask"].sum(dim=1).tolist()
        for key, response, n in zip(keys, output[:, length:].tolist(), lengths, strict=True):
            yield decode(key, items[key], response, n, endings, tokenizer, rule)


def check(rows: list[Row]) -> None:
    prompts, rule = questions(), inputs()["rule"]
    for row in rows:
        key = row["case"], row["arm"], row["instruction"]
        ids, endings = json.loads(row["completion_ids"]), json.loads(row["endings"])
        complete = bool(ids) and ids[-1] in endings
        if (not ids or not endings or any(type(i) is not int or i < 0 for i in ids + endings)
                or any(i in endings for i in ids[:-1]) or str(row["stopped"]) != (str(ids[-1]) if complete else "")
                or int(row["input_length"]) <= 0 or not 1 <= len(ids) <= LIMIT or int(row["tokens"]) != len(ids)
                or int(row["truncated"]) != int(not complete) or (not complete and len(ids) != LIMIT)
                or prompts[key] != row["question"] or score(unescape(row["reply"]), not complete, rule)
                != (row["score"], unescape(row["evidence"]))):
            raise ValueError("Inconsistent response, stopping rule or decision")
