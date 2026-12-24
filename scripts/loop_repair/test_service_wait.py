"""Exercise bounded, out-of-order service waits without a network or a credential."""

import asyncio
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from . import generate, replies
from .generate import STOP_ID, visible
from .replies import overlapping
from .service_wait import pairs


def test_timeout_drains_no_more_work_after_error() -> None:
    visited, outcomes, calls = [], [], []
    out: dict = {"rows": {}}

    async def send(key: str) -> str:
        visited.append(key)
        if key == "1":
            raise TimeoutError("timed out")
        await asyncio.sleep(0.01)
        return "success"

    def accept(key: str, result: str, elapsed: float) -> None:
        assert elapsed >= 0
        outcomes.append((key, result))

    with pytest.raises(TimeoutError):
        asyncio.run(pairs(["1", "2", "3"], out, lambda: calls.append(True), send, accept))
    assert visited == ["1", "2"] and len(calls) == 2
    assert outcomes == [("2", "success")] and out["unsuccessful"] == {"1": "timeout"}


def test_refusal_precedes_timeout_and_no_resubmissions() -> None:
    async def fail(key: str) -> None:
        if key == "b":
            raise ValueError("trusted access required")
        raise TimeoutError("timed out")
    out: dict = {"rows": {"saved": 1}}
    with pytest.raises(ValueError, match="trusted"):
        asyncio.run(pairs(["a", "b", "c"], out, lambda: None, fail, lambda *_: None))
    assert out["unsuccessful"] == {"a": "timeout", "b": "trusted_access_required"}
    for repeated in ([], ["a", "a"], ["saved"]):
        with pytest.raises(ValueError, match="unmeasured"):
            asyncio.run(pairs(repeated, out, lambda: None, fail, lambda *_: None))


def test_paired_order_and_seed_preservation(monkeypatch: pytest.MonkeyPatch) -> None:
    out: dict = dict(rows={}, batches=[], prompts={"x": [3], "y": [2]})
    active = set()

    async def fake(model: Any, ids: list, sample: bool, limit: int, seed: int | None) -> list:
        assert sample == bool(seed) and limit == 600
        active.add(seed)
        assert len(active) <= 2
        if seed is None:
            await asyncio.sleep(0.01)
        active.remove(seed)
        return [dict(answer=[row[0], seed]) for row in ids]

    monkeypatch.setattr(replies, "visible", fake)
    groups = [[f"{s}/{draw}" for s in ("y", "x")] for draw in range(11)]
    asyncio.run(overlapping(None, out, groups, lambda: None))
    assert len(out["rows"]) == 22 and out["batches"][0]["seed"] == 1
    for name, r in out["rows"].items():
        q, seed = name.split("/")
        assert r["answer"] == [out["prompts"][q][0], int(seed) or None]


def test_same_trace_parameter_keys_and_named_saves(monkeypatch: pytest.MonkeyPatch) -> None:
    closed = []

    class Fake:
        def __init__(self, key: str):
            assert key == "model"
            self.host = "https://api.ndif.us"

        async def values(self) -> dict:
            def tensor(x: list) -> Any:
                return SimpleNamespace(tolist=lambda: x)
            return dict(top_ids=tensor([[1]]), top_probs=tensor([[1.]]), greedy=tensor([1]),
                        sequences=tensor([[4, 5, 1, STOP_ID]]))
        def __await__(self):
            return self.values().__await__()

        def close(self) -> None:
            closed.append(True)

    def capture(model: Any, ids: list, settings: dict, backend: Fake) -> None:
        assert isinstance(backend, Fake)
        assert ids == [[4, 5]] and settings["seed"] == 5
        assert settings["top_p"] == 0.95 and settings["top_k"] == 0 and settings["temperature"] == 0.7

    fake = SimpleNamespace(to_model_key=lambda: "model",
                           tokenizer=SimpleNamespace(decode=lambda *args, **kwargs: "word"))
    monkeypatch.setitem(sys.modules, "nnsight.intervention.backends.remote", SimpleNamespace(AsyncRemoteBackend=Fake))
    monkeypatch.setattr(generate, "generated", capture)
    result = asyncio.run(visible(fake, [[4, 5]], True, 600, seed=5))
    assert result == [dict(text="word", tokens=1, stopped=True)] and closed == [True]
