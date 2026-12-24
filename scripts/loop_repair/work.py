"""Select only outstanding rows. Offline helper for an exploratory request."""

from __future__ import annotations

import gzip
import json
import os
import time
from collections.abc import Callable, Iterator
from typing import TypeVar

from . import DATA, Row, digest, encode, read

WORK = DATA / "work.json"
T = TypeVar("T")


def transmission(out: Row, save: Callable, part: str, fn: Callable[..., T], *args: object, **kwargs: object) -> T:
    """Allow one more attempt only for a bare socket timeout on an unanswered batch."""
    try:
        return fn(*args, **kwargs)
    except TimeoutError as exc:
        # Positive allowlist. Never retry a service response, permission decision,
        # rate or runtime limit, remote exception, or the runner's own interruption.
        if type(exc) is not TimeoutError or str(exc).lower() not in {
            "timed out", "[errno 110] connection timed out", "the read operation timed out"
        }:
            raise
        prior = out.get("transport_timeouts", [])
        if (len(prior) >= 3 or part in prior or part in out["rows"]
                or time.time() + 240 >= float(os.environ.get("STOP_AT", 0))):
            raise
        out["transport_timeouts"] = [*prior, part]
        save()
        time.sleep(15)
    return fn(*args, **kwargs)


def runs(operation: str) -> Iterator[tuple[int, Row]]:
    for receipt in read(DATA / "runs.json")["runs"]:
        if receipt["operation"] == operation and receipt["artifact"]:
            folder = DATA / "raw" / str(receipt["id"])
            path = folder / "measurements.json.gz"
            body = gzip.decompress(path.read_bytes()) if path.exists() else (folder / "measurements.json").read_bytes()
            from .collect import hash_bytes
            d = json.loads(body)
            if (hash_bytes(body) != receipt["artifact"]["json_sha256"] or d["commit"] != receipt["commit"]
                    or d["run"] != receipt["id"] or d["operation"] != operation
                    or d["request_sha256"] != digest(folder / "request.json")):
                raise ValueError("Record mismatch")
            yield d["run"], d


def outstanding(operation: str, keys: list[str]) -> list[str]:
    done = set()
    for _, d in runs(operation):
        new = set(d.get("rows", {}))
        if new & done:
            raise ValueError("Duplicate measurement")
        done.update(new)
    return [k for k in keys if k not in done]


def schedule(operation: str, keys: list[str], **settings: object) -> None:
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("Empty or duplicate request")
    WORK.write_bytes(encode(dict(status="exploratory", operation=operation, keys=keys, **settings)))
    print(operation, len(keys), "readings")


if __name__ == "__main__":
    plan = read(DATA / "screen_plan.json")
    schedule("screen", outstanding("screen", plan["keys"]), batch_size=plan["batch_size"])
