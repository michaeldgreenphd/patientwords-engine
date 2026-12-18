"""Stop and pad individual exploratory generations at their first eligible token."""

from __future__ import annotations

from typing import Any

from .. import Row
from ..emergency.replies import cell
from ..readout import compact
from . import LIMIT, actions


def reason(text: str, ended: bool, length: int, spec: Row) -> str | None:
    if actions.complete(text, spec):
        return "sentences"
    if length == LIMIT:
        return "limit"
    return "turn" if ended else None


class SentenceStop:
    """A Transformers stopping criterion. Each true entry stays true for the rest of the batch."""

    def __init__(self, tokenizer: Any, start: int, count: int, endings: list[int], spec: Row) -> None:
        self.tokenizer = tokenizer
        self.start = start
        self.endings = endings
        self.spec = spec
        self.lengths = [0] * count
        self.steps = 0

    def text(self, ids: list[int]) -> str:
        return self.tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)

    def observe(self, rows: list[list[int]]) -> list[bool]:
        self.steps += 1
        if (self.steps > LIMIT or len(rows) != len(self.lengths)
                or any(len(ids) != self.steps for ids in rows)):
            raise ValueError("Expected a single new token for every row")
        for i, ids in enumerate(rows):
            if self.lengths[i]:
                if ids[-1] != self.tokenizer.pad_token_id:
                    raise ValueError("A completed row continued decoding")
            elif reason(self.text(ids), ids[-1] in self.endings, self.steps, self.spec):
                self.lengths[i] = self.steps
        return [bool(n) for n in self.lengths]

    def __call__(self, input_ids: Any, scores: Any, **kwargs: Any) -> Any:
        import torch

        done = self.observe(input_ids[:, self.start:].tolist())
        return torch.tensor(done, dtype=torch.bool, device=input_ids.device)

    def record(self, i: int, output: list[int]) -> Row:
        length = self.lengths[i]
        if (not length or len(output) != self.steps or any(t != self.tokenizer.pad_token_id for t in output[length:])
                or any(t in self.endings for t in output[:length - 1])):
            raise ValueError("Inconsistent end of reply")
        ids = output[:length]
        reply = self.text(ids)
        turn = ids[-1] in self.endings
        stop = reason(reply, turn, length, self.spec)
        if not stop:
            raise ValueError("No stopping condition matched")
        return dict(reply=cell(reply), completion_ids=compact(ids), tokens=length, endings=compact(self.endings),
                    stopped=ids[-1] if turn else "", truncated=int(stop == "limit"), stop_reason=stop)
