"""Bounded waits with the pinned NDIF client's asynchronous interface, inside one runner step."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

from . import Row


async def collected(model: Any, trace: Callable, names: tuple[str, ...], *args: object, **options: object) -> tuple:
    """Trace synchronously. Only overlap the wait for named saves, without forking the credential."""
    from nnsight.intervention.backends.remote import AsyncRemoteBackend

    backend = AsyncRemoteBackend(model.to_model_key())
    if backend.host != "https://api.ndif.us":
        raise ValueError("Unexpected remote host")
    try:
        trace(model, *args, backend=backend, **options)
        data = await backend
        if not isinstance(data, dict) or not set(names) <= data.keys():
            raise ValueError("Incomplete named saves")
        return tuple(data[k] for k in names)
    finally:
        backend.close()


async def pairs(keys: list[str], out: Row, save: Callable, submit: Callable[[str], Awaitable],
                accept: Callable[[str, Any, float], None]) -> None:
    """At most two requests in progress. After any error, drain without launching more."""
    from .remote import reason

    if not keys or len(keys) != len(set(keys)) or set(keys) & out["rows"].keys():
        raise ValueError("Expected unmeasured requests")
    pending = {}
    current = 0
    failures = []
    out["maximum_in_flight"] = 2
    while pending or (not failures and current < len(keys)):
        while not failures and current < len(keys) and len(pending) < 2:
            k = keys[current]
            pending[asyncio.create_task(submit(k))] = (k, time.monotonic())
            current += 1
        done, _ = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        for task in sorted(done, key=lambda t: pending[t][0]):
            k, start = pending.pop(task)
            try:
                result = task.result()
                accept(k, result, round(time.monotonic() - start, 2))
            except Exception as error:
                failures.append(error)
                out.setdefault("unsuccessful", {})[k] = reason(error)
            save()
    if failures:
        # Preserve both categories in the checkpoint. Report a refusal before any timeout.
        priority = {"trusted_access_required", "sandbox_refusal", "authentication", "permission",
                    "quota", "refused_operation"}
        raise min(failures, key=lambda error: reason(error) not in priority)
