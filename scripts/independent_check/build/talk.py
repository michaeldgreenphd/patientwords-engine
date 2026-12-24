"""The chat model with a written opening, states at named places, fixed continuations and pushes."""

from __future__ import annotations

import contextlib
import copy
from collections.abc import Callable, Iterator
from typing import Any

from scripts.wording_examples.chat import Chat

from . import Row

TOP = 40


class Talk(Chat):
    """One user message, and if wanted the first words of the model's own reply."""

    def shown(self, text: str, opening: str = "") -> str:
        extra = {"enable_thinking": False} if self.name.startswith("qwen3") else {}
        layout = self.tokenizer.apply_chat_template([{"role": "user", "content": text}], tokenize=False,
                                                    add_generation_prompt=True, **extra)
        if layout.count(text) != 1:
            raise ValueError("The layout changed the message")
        return layout + opening

    def coded(self, shown: str) -> tuple[Any, list[tuple[int, int]]]:
        """Token ids and the character span of every token."""
        found = self.tokenizer(shown, add_special_tokens=False, return_offsets_mapping=True)
        return self.torch.tensor([found["input_ids"]]), found["offset_mapping"]

    def places(self, text: str, mark: str | None) -> Row:
        """Positions of the last token of the marked words, of the last token before the closing question, and of the prompt."""
        shown = self.shown(text)
        ids, spans = self.coded(shown)
        start = shown.index(text)
        out: Row = dict(last=ids.shape[1] - 1)
        ends = dict(end=start + closing(text))
        if mark:
            if text.count(mark) != 1:
                raise ValueError(f"The marked words must occur once: {mark!r} in {text!r}")
            ends["mark"] = start + text.index(mark) + len(mark)
        for name, stop in ends.items():
            out[name] = max(i for i, (a, b) in enumerate(spans) if b > a and a < stop and b > start)
        return dict(ids=ids, at=out)

    def read_prompt(self, ids: Any, at: dict[str, int], layers: list[int]) -> tuple[Any, Any, Any]:
        """One pass over the prompt: states (places, layers, width), next-word log probabilities, and the memory of the pass."""
        torch = self.torch
        kept: dict[int, Any] = {}
        where = torch.tensor(list(at.values()))

        def keep(layer: int) -> Callable[[Any], Any]:
            def change(state: Any) -> Any:
                kept[layer] = state[0, where].detach().clone()
                return state

            return change

        with torch.inference_mode(), self.edits({i: keep(i) for i in layers}):
            out = self.net(input_ids=ids, use_cache=True, logits_to_keep=1)
        return torch.stack([kept[i] for i in layers], dim=1), out.logits[0, -1].float().log_softmax(-1), out.past_key_values

    def pushed(self, ids: Any, vector: Any, layer: int) -> tuple[Any, Any]:
        """One pass over the prompt with a vector added at its last position: next-word log probabilities and the memory."""

        def change(state: Any) -> Any:
            new = state.clone()
            new[:, -1] = state[:, -1] + vector
            return new

        with self.torch.inference_mode(), self.edits({layer: change}) as calls:
            out = self.net(input_ids=ids, use_cache=True, logits_to_keep=1)
        if calls != [layer]:
            raise RuntimeError("Expected one push while the prompt is read")
        return out.logits[0, -1].float().log_softmax(-1), out.past_key_values

    def parts(self, text: str, cue: str) -> dict[str, tuple[int, int | None]]:
        """Token ranges of the cue at the start of the text, of the message after it, and of everything that comes later."""
        if not text.startswith(cue + " "):
            raise ValueError(f"The text does not begin with the cue: {text!r}")
        shown = self.shown(text)
        _, spans = self.coded(shown)
        start = shown.index(text)
        first = min(i for i, (a, b) in enumerate(spans) if b > start and b > a)
        message = min(i for i, (a, b) in enumerate(spans) if b > start + len(cue) and b > a)
        answer = min(i for i, (a, b) in enumerate(spans) if a >= start + len(text))
        return dict(cue=(first, message), message=(message, answer), answer=(answer, None))

    @contextlib.contextmanager
    def blocked(self, hidden: tuple[int, int], readers: list[tuple[int, int | None]]) -> Iterator[None]:
        """Cut the attention from the tokens of the readers to the hidden tokens, in every layer and in every later pass."""
        torch = self.torch

        def before(module: Any, args: Any, kwargs: Any) -> tuple[Any, Any]:
            memory = kwargs.get("past_key_values")
            past = memory.get_seq_length() if memory is not None else 0
            count = kwargs["input_ids"].shape[1]
            rows, columns = torch.arange(past, past + count), torch.arange(past + count)
            closed = columns[None, :] > rows[:, None]
            for a, b in readers:
                reads = (rows >= a) & (rows < (b if b is not None else past + count))
                closed |= reads[:, None] & (columns >= hidden[0]) & (columns < hidden[1])[None, :]
            mask = torch.zeros((1, 1, count, past + count)).masked_fill(closed, torch.finfo(torch.float32).min)
            return args, dict(kwargs, attention_mask={"full_attention": mask, "sliding_attention": mask})

        handle = self.net.model.register_forward_pre_hook(before, with_kwargs=True)
        try:
            yield
        finally:
            handle.remove()

    def paths(self, opening: str, endings: list[str], heads: bool = False) -> tuple[list[int], dict[str, tuple[int, ...]]]:
        """Token paths of the endings after the opening. With `heads`, only up to the first token of the noun:
        " a heart attack" is read as " a", " heart", and " meningitis" as its first piece."""
        first = self.tokenizer(opening, add_special_tokens=False)["input_ids"]
        tails = {}
        for e in endings:
            ids = self.tokenizer(opening + e, add_special_tokens=False)["input_ids"]
            if ids[: len(first)] != first or len(ids) == len(first):
                raise ValueError(f"The opening is not a prefix in tokens: {opening + e!r}")
            tail = tuple(ids[len(first):])
            if heads:
                tail = tail[: 2 if e.split()[0] in ("a", "an") else 1]
            tails[e] = tail
        return first, tails

    def scored(self, memory: Any, opening: str, endings: list[str], heads: bool = False) -> tuple[dict[str, float], Row]:
        """Log probability of fixed endings after an opening, read as a tree so that shared words run once."""
        torch = self.torch
        first, tails = self.paths(opening, endings, heads)
        rows: list[tuple[int, ...]] = []
        for stem in sorted({t[:-1] for t in tails.values() if len(t) > 1}, key=len, reverse=True):
            if not any(r[: len(stem)] == stem for r in rows):
                rows.append(stem)
        after: dict[tuple[int, ...], Any] = {}
        with torch.inference_mode():
            state = self.net(input_ids=torch.tensor([first]), past_key_values=copy.deepcopy(memory), use_cache=True, logits_to_keep=1)
            after[()] = state.logits[0, -1].float().log_softmax(-1)
            if rows:
                # Shorter rows are filled on the right. A filler comes after the last word that is read, so it changes nothing.
                block = torch.zeros((len(rows), max(map(len, rows))), dtype=torch.long)
                for i, row in enumerate(rows):
                    block[i, : len(row)] = torch.tensor(row)
                wide = copy.deepcopy(state.past_key_values)
                wide.batch_repeat_interleave(len(rows))
                logits = self.net(input_ids=block, past_key_values=wide, use_cache=True).logits
                for i, row in enumerate(rows):
                    for n in range(1, len(row) + 1):
                        after.setdefault(row[:n], logits[i, n - 1].float().log_softmax(-1))
        found = {e: round(float(sum(after[t[:n]][t[n]] for n in range(len(t)))), 5) for e, t in tails.items()}
        return found, {self.tokenizer.decode(list(k)): self.top(v, TOP) for k, v in after.items()}

    def direct(self, text: str, opening: str, ending: str) -> float:
        """The same log probability from one whole pass without memory, to check the tree."""
        torch = self.torch
        first, tails = self.paths(opening, [ending])
        ids, _ = self.coded(self.shown(text, opening + ending))
        count = len(tails[ending])
        if tuple(ids[0, -count:].tolist()) != tails[ending] or ids[0, -count - len(first):-count].tolist() != first:
            raise ValueError("The opening is split differently after the prompt")
        with torch.inference_mode():
            logits = self.net(input_ids=ids, use_cache=False, logits_to_keep=count + 1).logits[0, :-1].float().log_softmax(-1)
        return round(float(sum(logits[n, t] for n, t in enumerate(tails[ending]))), 5)

    def answer(self, text: str, opening: str, seeds: list[int | None], limit: int,
               push: Callable[[Any], Any] | None = None, layer: int | None = None) -> tuple[list[Row], int]:
        """Replies that begin with the opening. A push acts on the last position of the prompt and on every later token."""
        ids, _ = self.coded(self.shown(text, opening))
        edit = {} if push is None or layer is None else {layer: push}
        return self.decode(ids, seeds, limit=limit, reading=edit, writing=edit), ids.shape[1]


def closing(text: str) -> int:
    """Index of the end of the description: the message without its last sentence."""
    body = text.rstrip()
    cut = max(body.rfind(mark, 0, len(body) - 1) for mark in (". ", "? ", "! "))
    return cut + 1 if cut >= 0 else len(body)
