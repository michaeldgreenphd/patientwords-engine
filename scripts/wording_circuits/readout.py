"""Float32 next-token probabilities for the exploratory comparison. Import torch only in CI."""

from __future__ import annotations

import json
from typing import Any

from . import Case, Row
from .rules import recovery


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def output(logits: Any) -> Any:
    """Keep the log probabilities, avoiding a logarithm of rounded or zero probabilities."""
    return logits[0, -1, :].float().log_softmax(dim=-1)


def divergence(a: Any, b: Any) -> float:
    """KL(a || b) in nats. Accumulate in double precision and guard rounding at zero."""
    value = (a.exp().double() * (a - b).double()).sum().item()
    if value < -1e-5 or not -float("inf") < value < float("inf"):
        raise ValueError(f"Invalid divergence {value}")
    return max(0.0, value)


class Readout:
    """Fixed, case-sensitive vocabulary prefixes. Preserve leading spaces in token pieces."""

    def __init__(self, model: Any, case: Case) -> None:
        self.tokenizer = model.tokenizer
        self.starts = case.get("answer_starts", [])
        self.primary = case.get("primary_count", 0)
        self.ids: dict[str, list[int]] = {}
        self.exact: dict[str, int | None] = {}
        if self.starts:
            vocab = {piece.replace("▁", " "): index for piece, index in self.tokenizer.get_vocab().items()}
            for start in self.starts:
                self.ids[start] = sorted(i for piece, i in vocab.items() if piece.startswith(start))
                self.exact[start] = vocab.get(start)
        self.selected = sorted({i for s in self.starts[:self.primary] for i in self.ids[s]})
        if self.primary and not self.selected:
            raise ValueError("No primary starts are representable by one token")

    def mass(self, logp: Any) -> float:
        if not self.selected:
            raise ValueError("Missing fixed readout")
        return logp[self.selected].exp().sum().item()

    def contrast(self, a: Any, b: Any) -> float:
        return self.mass(a) - self.mass(b) if self.selected else divergence(a, b)

    def effect(self, a: Any, b: Any, patched: Any, *, reverse: bool = False) -> tuple[float, float | None]:
        """The reverse test moves reference toward changed, preserving KL direction."""
        gap = self.contrast(a, b)
        remaining = self.contrast(patched, b) if reverse else self.contrast(a, patched)
        return remaining, recovery(gap, gap - remaining)

    def top(self, logp: Any) -> list[list[Any]]:
        values, ids = logp.topk(20)
        pieces = self.tokenizer.convert_ids_to_tokens(ids.tolist())
        return [[i, t.replace("▁", " "), p] for i, t, p in zip(ids.tolist(), pieces, values.exp().tolist())]

    def answers(self, logp: Any) -> dict[str, list[float | None]]:
        return {s: [logp[self.ids[s]].exp().sum().item() if self.ids[s] else None,
                    None if self.exact[s] is None else logp[self.exact[s]].exp().item()] for s in self.starts}

    def screen(self, a: Any, b: Any, edit: Any) -> Row:
        arms = (a, b, edit)
        tops = [self.top(x) for x in arms]
        winners = [tokens[0][0] for tokens in tops]
        row = dict(metric="mass" if self.selected else "KL", gap=self.contrast(a, b),
                   neutral_gap=self.contrast(a, edit), kl=divergence(a, b), neutral_kl=divergence(a, edit),
                   flip=int(winners[0] != winners[1]), neutral_flip=int(winners[0] != winners[2]),
                   cross=compact({i: [x[i].exp().item() for x in arms] for i in dict.fromkeys(winners)}))
        for label, x, tokens in zip(("ref", "changed", "neutral"), arms, tops):
            row[f"top_{label}"] = compact(tokens)
            row[f"starts_{label}"] = compact(self.answers(x))
            row[f"mass_{label}"] = self.mass(x) if self.selected else None
        return row
