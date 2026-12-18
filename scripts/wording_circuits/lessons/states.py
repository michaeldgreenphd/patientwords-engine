"""Shared exploratory token readouts and cached post-block states on the base model."""

from __future__ import annotations

from typing import Any

from .. import Row
from ..hooks import residual
from ..readout import compact
from . import groups

LAYERS = tuple(range(26))


def label(tokenizer: Any, probs: Any, ids: list[int]) -> Row:
    """Break a tie at the lowest index, as in the historical screen."""
    index = int(probs.argmax().item())
    word = tokenizer.decode([index], clean_up_tokenization_spaces=False)
    selected = probs[ids].tolist()
    return dict(leader=word, in_group=int(index in ids[:3]), tie=int((probs == probs[index]).sum().item() > 1),
                mass=sum(selected[:3]), starts=compact(selected))


def keys(part: str, role: str | None = None) -> list[tuple[str, str]]:
    return [(cid, arm) for cid, item in groups().items()
            if item["split"] == part and role in (None, item["role"]) for arm in item["prompts"]]


def capture(model: Any, tokens: Any, extra: list[str] | None = None) -> tuple[Any, Any]:
    """Use the full unmodified pass for the reference probabilities."""
    names = [residual(i) for i in LAYERS]
    logits, cache = model.run_with_cache(tokens, names_filter=names + (extra or []))
    return logits[0, -1, :].float(), cache
