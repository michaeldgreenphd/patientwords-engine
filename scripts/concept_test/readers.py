"""Exploratory blind, model-made first-action codes. No questions or arm labels in reader input."""

from __future__ import annotations

import argparse
import hashlib
import random
from collections.abc import Iterator
from pathlib import Path

from scripts.wording_examples import DATA as PRIOR
from scripts.wording_examples.models import Model
from scripts.wording_examples.reading import items as old_replies

from . import CHAT, DATA, Row, digest, read, write
from .records import reply_records
from .runtime import checked_token


def text_id(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def history() -> dict[tuple[str, int | None], Row]:
    raw = old_replies(["replies-1", "replies-2"])
    key = {(r["id"], r["seed"]): r["text"] for r in raw}
    codes = read(PRIOR / "reading/replies.json")["rows"]
    result = {(r["id"], r["seed"]): dict(r, text=key[r["id"], r["seed"]]) for r in codes}
    if not len(result) == len(codes) == len(key) == 275:
        raise ValueError("Unexpected historical reply count")
    return result


def blind(group: str) -> Path:
    return DATA / "blind" / (group + ".json")


def deck(group: str) -> Row:
    """Every unique reply gets one evaluation per reader. No training or tuning on past labels."""
    records = reply_records(group)
    texts = {r["text"] for row in records.values() for r in row["replies"]}
    if group == "examples":
        texts.update(r["text"] for r in history().values())
    shuffled = sorted(texts)
    seed = read(DATA / "readers.json")["seed"]
    random.Random(seed).shuffle(shuffled)
    return dict(status="exploratory", scoring="model-made", seed=seed, texts=shuffled)


def message(model: Model, template: str, text: str) -> str:
    """Only literal reply content enters the fixed prompt. Each invocation is a new user turn."""
    content = template.replace("{text}", text)
    opts = {} if model.name == CHAT else {"enable_thinking": False}
    return model.tokenizer.apply_chat_template([{"role": "user", "content": content}],
                                                tokenize=False, add_generation_prompt=True, **opts)


def choose(model: Model, text: str, template: str, choices: Row) -> Row:
    """Constrain one step to the allowed letters. Combine standalone and space-prefixed variants."""
    import torch

    prompt = message(model, template, text)
    ids = model.tokenizer(prompt, add_special_tokens=False, return_tensors="pt")["input_ids"]
    lp = model.logp(ids)
    scores = torch.stack([lp[[checked_token(model, letter), checked_token(model, " " + letter)]].double().logsumexp(0)
                          for letter in choices])
    if not scores.isfinite().all():
        raise ValueError("Unscorable choice")
    return dict(value=list(choices.values())[int(scores.argmax())],
                relative_p=[round(p, 7) for p in scores.softmax(0).tolist()],
                choice_mass=float(scores.exp().sum()), prompt_tokens=ids.size(1))


def indices(parts: list[str], length: int) -> list[int]:
    result = []
    for part in parts:
        start, end = map(int, part.split("-"))
        if not 0 <= start < end <= length:
            raise ValueError("Bad reader interval")
        result.extend(range(start, end))
    if not result or len(result) != len(set(result)):
        raise ValueError("Overlapping or empty reader intervals")
    return result


def classify(model: Model, job: Row) -> Iterator[Row]:
    config = read(DATA / "readers.json")
    path = blind(job["group"])
    rows = read(path)["texts"]
    sha = digest(path)
    if model.name not in config["models"]:
        raise ValueError("Unexpected reader")
    for i in indices(job["items"], len(rows)):
        text = rows[i]
        action = choose(model, text, config["instruction"], config["actions"])
        help_code = None
        if action["value"] == "home":
            help_code = choose(model, text, config["followup"], config["help"])
        yield dict(index=i, sha256=text_id(text), deck_sha256=sha, action=action,
                   emergency_anywhere_or_if=help_code, scoring="model-made")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=("examples", "wordings"))
    group = parser.parse_args().group
    result = deck(group)
    if blind(group).exists() and read(blind(group)) != result:
        raise SystemExit("Reader input already frozen with different content")
    write(blind(group), result)
    print(group, len(result["texts"]), "unique replies", digest(blind(group)))
