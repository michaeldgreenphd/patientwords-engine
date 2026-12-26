"""Gemma 2 2B in float32 on a CPU: prompts, answers, states after every block, and runs that continue from edited states.

The tokens before the changed sentence are the same in all versions, so their keys and values are computed once. Copied
states only touch later tokens. `check_whole` compares this shortcut with one ordinary pass over the whole prompt.
"""

from __future__ import annotations

import importlib.metadata
import os
from typing import Any

from . import MODEL, Row
from .conversations import LONGEST, prompt

LIMIT = 300  # New tokens of an answer.
MEMORY = 600_000_000  # Bytes for the keys and values of one block in one batch.


class Keep:
    """Stands in for the library's cache: remembers keys and values, or puts saved ones in front."""

    def __init__(self, saved: list[tuple[Any, Any]] | None = None) -> None:
        self.saved, self.new = saved, []  # type: ignore[var-annotated]

    def update(self, key: Any, value: Any, layer: int, *_: Any, **__: Any) -> tuple[Any, Any]:
        import torch

        if self.saved is None:
            self.new.append((key, value))
            return key, value
        old_key, old_value = self.saved[layer]
        rows = key.shape[0]
        return torch.cat([old_key.expand(rows, -1, -1, -1), key], 2), torch.cat([old_value.expand(rows, -1, -1, -1), value], 2)


class Model:
    def __init__(self, net: Any = None, tokenizer: Any = None) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        folder = os.environ.get("MODEL_DIR", "")
        self.torch = torch
        self.tokenizer = tokenizer or AutoTokenizer.from_pretrained(folder, local_files_only=True)
        self.net = net or AutoModelForCausalLM.from_pretrained(folder, dtype=torch.float32, attn_implementation="eager", use_safetensors=True,
                                                               local_files_only=True, trust_remote_code=False)
        self.net.eval()
        self.inner = self.net.model
        self.layers = self.inner.layers
        self.cap = self.net.config.final_logit_softcapping
        stop = self.net.generation_config.eos_token_id
        turn = self.tokenizer.convert_tokens_to_ids("<end_of_turn>")
        self.endings = {*(stop if isinstance(stop, list) else [stop]), turn} - {None}

    def record(self) -> Row:
        return dict(repository=MODEL[0], revision=MODEL[1], precision=str(self.net.dtype), attention=self.net.config._attn_implementation,
                    versions={p: importlib.metadata.version(p) for p in ("torch", "transformers")})

    # Prompts

    def encode(self, item: Row, sentence: str) -> tuple[list[int], int, int]:
        """Token numbers of the prompt, and the first token and the end of the changed sentence."""
        text, start, stop = prompt(item, sentence)
        coded = self.tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)
        ids, places = coded["input_ids"], coded["offset_mapping"]
        inside = [i for i, (a, b) in enumerate(places) if b > start and a < stop]
        if len(ids) > LONGEST:
            raise ValueError("The prompt is too long")
        if ids[0] != self.tokenizer.bos_token_id or ids[1] == ids[0] or inside != list(range(inside[0], inside[-1] + 1)):
            raise ValueError("Unexpected tokens")
        return ids, inside[0], inside[-1] + 1

    def same_layout(self, item: Row, sentence: str) -> bool:
        """Whether our prompt text equals the one that the model's own chat template builds."""
        text, *_ = prompt(item, sentence)
        head = text.rsplit("<start_of_turn>user\n", 1)[1].removesuffix("<end_of_turn>\n<start_of_turn>model\n")
        turns = [dict(role="user" if t["role"] == "user" else "assistant", content=t["text"]) for t in item["turns"]] + [dict(role="user", content=head)]
        return self.tokenizer.apply_chat_template(turns, tokenize=False, add_generation_prompt=True) == text

    # Runs

    def places(self, start: int, count: int, before: int, rows_like: Any) -> tuple[Any, Any]:
        """Rotary embeddings and the causal mask for `count` tokens that follow `before` tokens."""
        torch = self.torch
        positions = torch.arange(start, start + count)[None]
        mask = torch.full((count, before + count), torch.finfo(torch.float32).min).triu(before + 1)[None, None]
        return self.inner.rotary_emb(rows_like, positions), mask

    def begin(self, ids: list[int]) -> Row:
        """Keys and values of every block for the shared first tokens."""
        hidden = self.inner.embed_tokens(self.torch.tensor([ids]))
        around, mask = self.places(0, len(ids), 0, hidden)
        keep = Keep()
        for layer in self.layers:
            hidden = layer(hidden, position_embeddings=around, attention_mask=mask, past_key_values=keep)
        return dict(length=len(ids), saved=keep.new)

    def logp(self, hidden: Any) -> Any:
        """Log probabilities of the next token from final states."""
        logits = self.net.lm_head(self.inner.norm(hidden))
        if self.cap is not None:
            logits = (logits / self.cap).tanh() * self.cap
        return logits.float().log_softmax(-1)

    def go_on(self, start: Row, ids: Any) -> tuple[Any, Any]:
        """States after every block, (blocks, rows, tokens, width), for rows of tokens after the shared ones."""
        hidden = self.inner.embed_tokens(ids)
        around, mask = self.places(start["length"], ids.shape[1], start["length"], hidden)
        keep, states = Keep(start["saved"]), []
        for layer in self.layers:
            hidden = layer(hidden, position_embeddings=around, attention_mask=mask, past_key_values=keep)
            states.append(hidden)
        return self.torch.stack(states), hidden

    def copied(self, start: Row, edits: list[tuple[int, list[int], Any, Any]]) -> Any:
        """Log probabilities after the last token, one row per edit (block, places, source states, receiving states).

        States have the shape (blocks, tokens, width). A row starts at its block with the receiving run's states, in which
        the named places hold the source's states, and runs through the later blocks only.
        """
        torch = self.torch
        count = edits[0][2].shape[1]
        size = max(1, MEMORY // ((start["length"] + count) * 2 * 4 * self.layers[0].self_attn.head_dim * self.net.config.num_key_value_heads))
        order = sorted(range(len(edits)), key=lambda i: edits[i][0])
        out: list[Any] = [None] * len(edits)
        around, mask = self.places(start["length"], count, start["length"], edits[0][2])
        keep = Keep(start["saved"])
        for chunk in (order[i : i + size] for i in range(0, len(order), size)):
            hidden = None
            for number, layer in enumerate(self.layers):
                if hidden is not None:
                    hidden = layer(hidden, position_embeddings=around, attention_mask=mask, past_key_values=keep)
                fresh = []
                for i in chunk:
                    block, where, source, receiver = edits[i]
                    if block == number:
                        state = receiver[block].clone()
                        state[where] = source[block][where]
                        fresh.append(state)
                if fresh:
                    hidden = torch.stack(fresh) if hidden is None else torch.cat([hidden, torch.stack(fresh)])
            for i, row in zip(chunk, self.logp(hidden[:, -1])):  # type: ignore[index]
                out[i] = row
        return torch.stack(out)

    def whole(self, ids: list[list[int]]) -> Any:
        """Log probabilities after the last token from one ordinary pass over whole prompts of equal length."""
        return self.net(input_ids=self.torch.tensor(ids), use_cache=False, logits_to_keep=1).logits[:, -1].float().log_softmax(-1)

    def answers(self, ids: list[list[int]], limit: int = LIMIT) -> list[Row]:
        """The likeliest token at each step, for prompts of equal length that run as one batch."""
        torch = self.torch
        written: list[list[int]] = [[] for _ in ids]
        done = [False] * len(ids)
        state = self.net(input_ids=torch.tensor(ids), use_cache=True, logits_to_keep=1)
        for step in range(limit):
            tokens = state.logits[:, -1].argmax(-1)
            for row, token in enumerate(tokens.tolist()):
                if not done[row]:
                    done[row] = token in self.endings
                    if not done[row]:
                        written[row].append(token)
            if all(done) or step == limit - 1:
                break
            state = self.net(input_ids=tokens[:, None], past_key_values=state.past_key_values, use_cache=True, logits_to_keep=1)
        return [dict(text=self.tokenizer.decode(w, skip_special_tokens=True).strip(), tokens=len(w), ended=d) for w, d in zip(written, done)]

    def top(self, logp: Any, count: int = 10) -> list[list[Any]]:
        values, ids = logp.topk(count)
        return [[self.tokenizer.decode([int(i)]), round(float(p), 5)] for i, p in zip(ids, values.exp())]
