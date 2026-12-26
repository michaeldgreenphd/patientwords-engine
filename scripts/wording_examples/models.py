"""Load the pinned open models on a CPU runner and read next-word probabilities.

Loading goes through scripts.logits_eval.load_pinned, the loader of the earlier
measurement lanes: pinned commit, safetensors only, no remote code. The official
Gemma files need a token, which this workflow does not have, so Gemma comes from
a public copy whose commit is pinned here. The first run compares that copy with
the measurements that the repository already holds.
"""

from __future__ import annotations

import contextlib
import importlib.metadata
from collections.abc import Callable, Iterator
from typing import Any

from . import Row

# Listed by the probe runs of 2026-12-23. Each entry is (repository, commit).
SOURCES: dict[str, tuple[str, str]] = {
    "gemma-2-2b": ("unsloth/gemma-2-2b", "25319945f7fd83b8b903e12081777b7eef2ba993"),
    "gemma-2-2b-it": ("unsloth/gemma-2-2b-it", "457f2e15bf550c227ce6ad86e2ec108d3e42c106"),
    "qwen3-1.7b": ("Qwen/Qwen3-1.7B", "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"),
    "olmo-2-1b": ("allenai/OLMo-2-0425-1B", "a1847dff35000b4271fa70afc5db10fd29fedbdf"),
}


class Model:
    """A tokenizer and network with a residual-stream hook at every layer."""

    def __init__(self, name: str, precision: str = "float32") -> None:
        import torch

        from scripts.logits_eval import load_pinned

        self.name = name
        self.repo, self.commit = SOURCES[name]
        self.tokenizer, self.net, self.resolved = load_pinned(self.repo, self.commit)
        self.precision = "bfloat16"
        if precision == "float32":
            self.widen()
        self.torch = torch
        self.layers = self.net.model.layers

    def widen(self) -> None:
        """Compute in float32. The stored weights keep their published precision."""
        self.net.float()
        self.precision = "float32"

    def record(self) -> Row:
        return dict(model=self.name, repository=self.repo, revision=self.resolved, precision=self.precision,
                    versions={p: importlib.metadata.version(p) for p in ("torch", "transformers")})

    def ids(self, text: str) -> Any:
        """Tokenize with the start token that the model expects."""
        ids = self.tokenizer(text, return_tensors="pt")["input_ids"]
        start = self.tokenizer.bos_token_id
        if self.name.startswith("gemma") and (ids[0, 0].item() != start or ids[0, 1].item() == start):
            raise ValueError("Expected exactly one start token")
        return ids

    def piece(self, index: int) -> str:
        return self.tokenizer.decode([index])

    def logp(self, ids: Any) -> Any:
        """Log probabilities of the next token after the last position."""
        return self.net(input_ids=ids, use_cache=False, logits_to_keep=1).logits[0, -1].float().log_softmax(-1)

    def top(self, logp: Any, count: int = 20) -> list[list[Any]]:
        values, ids = logp.topk(count)
        return [[int(i), self.piece(int(i)), round(float(p), 6)] for i, p in zip(ids, values.exp())]

    @contextlib.contextmanager
    def edits(self, changes: dict[int, Callable[[Any], Any]]) -> Iterator[list[int]]:
        """Replace the output of the named layers. Record that each edit ran once per forward pass."""
        calls: list[int] = []
        handles = []

        def attach(layer: int, change: Callable[[Any], Any]) -> None:
            def hook(module: Any, args: Any, output: Any) -> Any:
                calls.append(layer)
                state = output[0] if isinstance(output, tuple) else output
                new = change(state)
                return (new, *output[1:]) if isinstance(output, tuple) else new

            handles.append(self.layers[layer].register_forward_hook(hook))

        for layer, change in changes.items():
            attach(layer, change)
        try:
            yield calls
        finally:
            for handle in handles:
                handle.remove()

    def states(self, ids: Any) -> tuple[Any, Any]:
        """Residual state after every layer, shape (layers, positions, width), and the log probabilities."""
        kept: dict[int, Any] = {}

        def keep(layer: int) -> Callable[[Any], Any]:
            def change(state: Any) -> Any:
                kept[layer] = state[0].detach().clone()
                return state

            return change

        with self.edits({i: keep(i) for i in range(len(self.layers))}):
            logp = self.logp(ids)
        return self.torch.stack([kept[i] for i in range(len(self.layers))]), logp
