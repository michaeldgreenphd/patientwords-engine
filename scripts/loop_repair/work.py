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


def remote_timeout(exc: Exception) -> bool:
    """Only an isolated service timeout. In particular never repeat any access or limit response."""
    if type(exc).__name__ != "RemoteError" or type(exc).__module__ != "nnsight.intervention.backends.remote":
        return False
    from .remote import reason
    unsafe = ("access", "trust", "deni", "deny", "allow", "sandbox", "auth", "credential", "key required",
              "permission", "capability", "restrict", "limit", "quota", "tier", "exceed", "banned", "blocked",
              "reject", "forbid", "not support", "refus", "invalid", "too many", "not permit", "privilege",
              "run time", "runtime", "execution time", "maximum", "not authorized", "prohibit", "operation disabled")
    return reason(exc) == "timeout" and not any(term in str(exc).lower() for term in unsafe)


def disconnected(exc: Exception) -> bool:
    """Only a literal break in transport, never an HTTP response or a service rejection."""
    if type(exc) is ConnectionResetError:
        return str(exc) == "[Errno 104] Connection reset by peer"
    if type(exc) is OSError:
        return str(exc) in {"[Errno 101] Network is unreachable", "[Errno 113] No route to host"}
    if type(exc).__module__ != "websocket._exceptions":
        return False
    closed = {"WebSocketConnectionClosedException": {"Connection to remote host was lost."},
              "WebSocketProtocolException": {"Header not received", "Length not received", "Mask not received"}}
    return str(exc) in closed.get(type(exc).__name__, set())


def transmission(out: Row, save: Callable, part: str, fn: Callable[..., T], *args: object, **kwargs: object) -> T:
    """One delayed retry per unanswered part. Retain only categorical connection information."""
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        long_form = out.get("operation") in ("advice", "written")
        serial = out.get("maximum_in_flight", 1) == 1 and not out.get("overlap")
        if not serial:
            raise
        socket = type(exc) is TimeoutError and str(exc).lower() in {
            "timed out", "[errno 110] connection timed out", "the read operation timed out"
        }
        if socket:
            key = "transport_timeouts"
        elif (long_form or out.get("operation") == "copy") and remote_timeout(exc):
            key = "read_timeouts"
        elif (long_form or out.get("operation") == "copy") and disconnected(exc):
            key = "disconnections"
        else:
            raise
        counts = out.get("read_timeouts", []) + out.get("disconnections", [])
        prior = out.get("transport_timeouts", []) + counts
        exhausted = len(prior) >= 2 if long_form else (len(out.get(key, [])) >= 3 if socket else len(counts) >= 10)
        if (exhausted or part in prior or part in out["rows"]
                or time.time() + (720 if long_form else 240) >= float(os.environ.get("STOP_AT", 0))):
            raise
        out.setdefault(key, []).append(part)
        save()
        time.sleep(15 if socket else 30)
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
