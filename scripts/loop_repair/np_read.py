"""Free Neuronpedia depth-only measurements. Reuse stored observations before scheduling."""

from __future__ import annotations

import http.client
import json
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import DATA, REQUEST, Row, digest, encode, read
from .bank import code
from .generate import chat
from .request import runtime, validate
from .work import WORK, outstanding, schedule

ENDPOINT = "www.neuronpedia.org"
PACE = 15.4
PLANS = ("hosted_facts", "hosted_clinical", "hosted_checks")


def body(item: Row) -> Row:
    config = read(DATA / "protocol.json")
    if not item["text"].strip() or "<|" in item["text"] or not set(item["types"]) <= set(config["lenses"]):
        raise ValueError("Unexpected lens input")
    req = dict(modelId=config["hosted_id"], type=item["types"], topN=8, temperature=0,
               numCompletionTokens=0, filterNonWordTokens=False, stream=False)
    if item["chat"]:
        return dict(req, chat=[dict(role="user", content=item["text"])], enableThinking=False)
    return dict(req, prompt=item["text"])


def locate(tokens: list[str], text: str, span: list[int]) -> tuple[int, int]:
    if "".join(tokens) != text or not 0 <= span[0] < span[1] <= len(text):
        raise ValueError("tokenization")
    offset = 0
    for i, piece in enumerate(tokens):
        offset += len(piece)
        if offset >= span[1]:
            return i, len(tokens)-1
    raise ValueError("position")


def reduce(item: Row, a: Row) -> Row:
    prompt = item["text"]
    text = chat(prompt) if item["chat"] else prompt
    span = [n + text.index(prompt) for n in item["span"]]
    length = a["meta"]["prompt_len"]
    seq = a["tokens"][:length]
    if a["meta"]["model"] != read(DATA / "protocol.json")["hosted_id"] or len(seq) != length:
        raise ValueError("model")
    tokens = [t["token"] for t in seq]
    positions = locate(tokens, text, span)
    readings = []
    for i in positions:
        if seq[i]["position"] != i or seq[i]["is_generated"]:
            raise ValueError("position")
        lens = {r["type"]: [r["top_tokens"], r["top_probs"]] for r in seq[i]["results"]}
        for kind in item["types"]:
            if (kind not in lens or a["meta"]["layers_by_type"][kind] != list(range(48))
                    or not all(len(part) == 48 and all(len(v) == 8 for v in part) for part in lens[kind])):
                raise ValueError("coverage")
        readings.append(lens)
    return dict(tokens=tokens, ids=[t["id"] for t in seq], positions=positions, readings=readings)


def request(payload: Row) -> tuple[int, Any]:
    """A fixed public endpoint. No redirects, key, cookies, request or response logging."""
    connection = http.client.HTTPSConnection(ENDPOINT, timeout=150)
    try:
        connection.request("POST", "/api/lens/prompt", json.dumps(payload).encode(),
                           {"Content-Type": "application/json", "User-Agent": "research-script"})
        response = connection.getresponse()
        if response.status != 200:
            return response.status, None
        return 200, json.loads(response.read(25_000_000))
    except (OSError, ValueError, http.client.HTTPException):
        return 0, None
    finally:
        connection.close()


def prepare(name: str, size: int = 120) -> None:
    if name not in PLANS or not 1 <= size <= 160:
        raise ValueError("Unknown hosted plan")
    path = DATA / (name + ".json")
    schedule("lens", outstanding("lens", list(read(path)["items"]))[:size], plan=name, sha256=digest(path))


def collect(out: Row, save: Callable) -> None:
    work = read(WORK)
    if work["operation"] != "lens" or work["plan"] not in PLANS:
        raise ValueError("Rejected operation")
    path = DATA / (work["plan"] + ".json")
    questions = read(path)["items"]
    keys = work["keys"]
    if not keys or len(set(keys)) != len(keys) or len(keys) > 160 or work["sha256"] != digest(path):
        raise ValueError("Unverified plan")
    out.update(plan=work["plan"], sha256=work["sha256"], rows={}, attempts=[], phase="depth")
    save()
    start = 0.0
    for k in keys:
        item = questions[k]
        if k != code(chat(item["text"]) if item["chat"] else item["text"]):
            raise ValueError("Prompt mismatch")
        for i in range(3):
            time.sleep(max(0, start+PACE-time.monotonic()))
            if time.time() > float(os.environ["STOP_AT"]) - 155:
                return
            start = time.monotonic()
            status, response = request(body(item))
            out["attempts"].append(dict(key=k, status=status, duration=round(time.monotonic()-start, 3)))
            if status == 200:
                out["rows"][k] = reduce(item, response)
                save()
                break
            save()
            if status not in (0, 429, 500, 502, 503, 504) or i == 2:
                return
            time.sleep(30*(i+1))
    out.update(phase="complete", outcome="complete")
    save()


def main() -> int:
    runtime()
    op, _ = validate(read(REQUEST), read(DATA / "runs.json"))
    if op != "lens":
        raise ValueError("Unexpected job")
    path = Path(os.environ["RUNNER_TEMP"]) / "loop-measurements.json"
    out = dict(status="exploratory", operation=op, run=int(os.environ["GITHUB_RUN_ID"]),
               commit=os.environ["GITHUB_SHA"], request_sha256=digest(REQUEST), outcome="incomplete",
               model=read(DATA / "protocol.json")["hosted_id"], revision=None, precision=None)

    def save() -> None:
        p = path.with_suffix(".tmp")
        p.write_bytes(encode(out))
        p.replace(path)

    try:
        collect(out, save)
    except (Exception, KeyboardInterrupt) as e:
        out.update(outcome="invalid_response" if isinstance(e, (ValueError, KeyError)) else "interrupted")
        save()
        return 1
    return int(out["outcome"] != "complete")


if __name__ == "__main__":
    raise SystemExit(main())
