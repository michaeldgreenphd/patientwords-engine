"""Exploratory greedy replication through the existing pinned CPU loader and chat template."""

from __future__ import annotations

import hashlib
import math
import struct
from typing import Any

from .. import Row
from ..openings.design import norm


class Chat:
    """Use the pinned second model's own no-thinking mode for the fit and all reply prompts."""

    def __init__(self, tokenizer: Any) -> None:
        self.tokenizer = tokenizer

    def __getattr__(self, name: str) -> Any:
        return getattr(self.tokenizer, name)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return self.tokenizer(*args, **kwargs)

    def apply_chat_template(self, messages: list[Row], **kwargs: Any) -> str:
        prompt = self.tokenizer.apply_chat_template(messages, enable_thinking=False, **kwargs)
        if (len(messages) != 1 or messages[0]["role"] != "user"
                or prompt.count(messages[0]["content"]) != 1):
            raise ValueError("Chat template changed the planned question")
        return prompt


def endings(model: Any, tokenizer: Any, stats: Row) -> list[int]:
    """An end token may also be used for padding. Only the first end belongs to the reply."""
    stop = model.generation_config.eos_token_id
    turn = tokenizer.eos_token_id
    tokens = list(dict.fromkeys([*(stop if isinstance(stop, list) else [stop]), turn]))
    if (turn != tokenizer.convert_tokens_to_ids("<|im_end|>") or turn == tokenizer.unk_token_id
            or type(tokenizer.pad_token_id) is not int or any(type(t) is not int or t < 0 for t in tokens)):
        raise ValueError("Unexpected turn boundary")
    stats.update(turn=turn, endings=tokens, padding=tokenizer.pad_token_id)
    return tokens


def vector(worker: Row) -> list[float]:
    """Check the saved vector against this model's width, without comparing different models."""
    values = worker["fitted"]
    meta = worker["vectors"]["steer"]
    width = len(values)
    if (not width or width != worker["hidden_size"] or worker["thinking"] is not False
            or not all(map(math.isfinite, values)) or not norm(values)
            or hashlib.sha256(struct.pack(f"<{width}f", *values)).hexdigest() != meta["sha256"]
            or not math.isclose(norm(values), meta["norm"], rel_tol=1e-6)):
        raise ValueError("Invalid fit for the second model")
    return values
