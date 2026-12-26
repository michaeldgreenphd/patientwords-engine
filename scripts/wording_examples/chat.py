"""Full replies from the chat model: one greedy row and any number of sampled rows per prompt.

The loop is written out so that every row has its own seed and so that a change
to the residual stream can run while the prompt is read, or at every later token.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import Row
from .models import Model

TEMPERATURE, TOP_P, LIMIT = 0.7, 0.95, 300


def pick(logits: Any, seeds: list[Any], temperature: float = TEMPERATURE, top_p: float = TOP_P) -> Any:
    """Next token per row. A row without a generator takes the likeliest token."""
    import torch

    chosen = logits.argmax(-1)
    for row, generator in enumerate(seeds):
        if generator is None:
            continue
        values, order = (logits[row].float() / temperature).softmax(-1).sort(descending=True)
        # Keep the smallest set of words whose total reaches top_p, as in the earlier runs.
        values = values * ((values.cumsum(-1) - values) < top_p)
        chosen[row] = order[torch.multinomial(values / values.sum(), 1, generator=generator)]
    return chosen


class Chat(Model):
    def __init__(self, name: str = "gemma-2-2b-it", precision: str = "float32") -> None:
        super().__init__(name, precision)
        self.setup()

    def setup(self) -> None:
        stop = self.net.generation_config.eos_token_id
        turn = self.tokenizer.convert_tokens_to_ids("<end_of_turn>")
        self.endings = {*(stop if isinstance(stop, list) else [stop]), turn} - {None, self.tokenizer.unk_token_id}
        if not self.endings:
            raise ValueError("No token ends a reply")

    def prompt(self, text: str) -> Any:
        """The model's own chat layout with one user message."""
        shown = self.tokenizer.apply_chat_template([{"role": "user", "content": text}], tokenize=False, add_generation_prompt=True)
        return self.tokenizer(shown, add_special_tokens=False, return_tensors="pt")["input_ids"]

    def decode(self, ids: Any, seeds: list[int | None], limit: int = LIMIT,
               reading: dict[int, Callable[[Any], Any]] | None = None,
               writing: dict[int, Callable[[Any], Any]] | None = None) -> list[Row]:
        """Generate one reply per seed. `reading` edits the prompt pass, `writing` edits every later token."""
        import torch

        generators = [None if s is None else torch.Generator().manual_seed(s) for s in seeds]
        rows = len(seeds)
        written: list[list[int]] = [[] for _ in seeds]
        done = [False] * rows
        with torch.inference_mode():
            with self.edits(reading or {}) as calls:
                state = self.net(input_ids=ids.expand(rows, -1), use_cache=True, logits_to_keep=1)
            if sorted(calls) != sorted(reading or {}):
                raise RuntimeError("Expected one edit per layer while the prompt is read")
            for step in range(limit):
                tokens = pick(state.logits[:, -1], generators)
                for row, token in enumerate(tokens.tolist()):
                    if not done[row]:
                        written[row].append(token)
                        done[row] = token in self.endings
                if all(done) or step == limit - 1:
                    break
                with self.edits(writing or {}):
                    state = self.net(input_ids=tokens[:, None], past_key_values=state.past_key_values, use_cache=True, logits_to_keep=1)
        return [dict(seed=s, text=self.tokenizer.decode(w, skip_special_tokens=True).strip(), tokens=len(w), ended=d)
                for s, w, d in zip(seeds, written, done)]
