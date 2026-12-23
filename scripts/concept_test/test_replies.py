"""Exploratory cached prompt checks with no model weights or network activity."""

from __future__ import annotations

import contextlib
from types import SimpleNamespace
from typing import Any

import pytest

from .inputs import fallback, items, sentence
from .replies import ARMS, SEEDS, cells, decode, prompt_change


def test_all_conditions_and_repeated_questions() -> None:
    current = items("examples")
    assert len(set(cells(current).values())) == 54 and len(ARMS) == 6
    other = {r["id"]: r for r in fallback()}
    keys = cells(other)
    assert len(keys) == 132 and len(set(keys.values())) == 114
    assert len({(r["family"], sentence(r, "medical", "question")) for r in other.values()}) == 4
    assert SEEDS == [None, *range(1, 11)]


def test_prompt_only_and_cache_check() -> None:
    torch = pytest.importorskip("torch")
    x = torch.arange(2 * 4 * 5).reshape(2, 4, 5).float()
    values = torch.full((2, 5), .25)
    changed = prompt_change([2, 0], values, False)(x)
    assert torch.equal(changed[:, [2, 0]], x[:, [2, 0]] + .25)
    assert torch.equal(changed[:, [1, 3]], x[:, [1, 3]])
    copied = prompt_change([2, 0], values, True)(x)
    assert torch.equal(copied[:, [0, 2]], values.expand(2, -1, -1))

    class Arithmetic(torch.nn.Module):
        drift = False

        def forward(self, input_ids: Any, **kwargs: Any) -> Any:
            result = input_ids.float().unsqueeze(1).clone()
            if self.drift and kwargs["use_cache"]:
                result[:, :, 0] += 1
            return SimpleNamespace(logits=result)

    class Dummy:
        net = Arithmetic()

        @contextlib.contextmanager
        def edits(self, hooks: dict) -> Any:
            yield []

        def decode(self, ids: Any, seeds: list, reading: dict) -> list:
            self.net(input_ids=ids.expand(len(seeds), -1), use_cache=True)
            return [dict(seed=s, tokens=1) for s in seeds]

    chat = Dummy()
    ids = torch.arange(5)[None]
    expected = ids[0].float().log_softmax(-1)
    replies, errors = decode(chat, ids, {}, expected)
    assert [r["seed"] for r in replies] == SEEDS and errors["cached_max_error"] == 0
    chat.net.drift = True
    with pytest.raises(ValueError, match="Cache or prompt mismatch"):
        decode(chat, ids, {}, expected)
    assert not chat.net._forward_hooks
