"""What each model is shown: the message alone, or with an extra step (an arm)."""

from __future__ import annotations

from typing import Any

from . import Row
from .prompts import WORDINGS, messages

END = "<|end_message|>"


def tokens(model: str, tokenizer: Any, ask: Row) -> list[int]:
    """Token numbers of the turns in the model's own layout, ready for its next reply.

    `ask` holds `turns` (role and text, user first), and optionally `think` and `start` (the first words of the reply).
    """
    turns, think, start = ask["turns"], bool(ask.get("think")), ask.get("start", "")
    if model == "inkling":
        shown = f"<|message_system|><|content_text|>Thinking effort level: {'0.9' if think else '0'}{END}"
        for role, text in turns:
            shown += f"<|message_{'user' if role == 'user' else 'model'}|><|content_text|>{text}{END}"
        if not think:
            shown += "<|message_model|><|content_text|>" + start
        ids = tokenizer.encode(shown, add_special_tokens=False)
        if tokenizer.decode(ids, skip_special_tokens=False) != shown:
            raise ValueError("The text changes when it is cut into tokens")
        return ids
    more = dict(enable_thinking=think) if model == "qwen" else {}
    shown = tokenizer.apply_chat_template([dict(role=r, content=t) for r, t in turns], tokenize=False,
                                          add_generation_prompt=True, **more)
    return [int(i) for i in tokenizer.encode(shown + start, add_special_tokens=False)]


def prompts(spec: Row) -> dict[str, Row]:
    """Everything that one model and arm is asked, by message key."""
    texts = messages(spec.get("wordings", (*WORDINGS, "plain")), spec.get("only"))
    arm = spec.get("arm", "none")
    if arm == "none":
        return {key: dict(turns=[["user", text]]) for key, text in texts.items()}
    raise ValueError(f"Unknown arm {arm}")
