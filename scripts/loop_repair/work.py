"""Select only outstanding rows. Offline helper for an exploratory request."""

from __future__ import annotations

import gzip
import json
from collections.abc import Iterator

from . import DATA, Row, digest, encode, read

WORK = DATA / "work.json"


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
