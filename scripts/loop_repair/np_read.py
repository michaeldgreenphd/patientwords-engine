"""Free Neuronpedia readouts and reserved chat draws. Reuse stored observations before scheduling."""

from __future__ import annotations

import http.client
import json
import os
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import DATA, REQUEST, Row, digest, encode, read
from .bank import code
from .generate import chat
from .landed import reply
from .request import runtime, validate
from .work import WORK, outstanding, schedule

ENDPOINT = "www.neuronpedia.org"
PACE = 15.4
PLANS = ("hosted_facts", "hosted_clinical", "hosted_checks", "hosted_advice", "hosted_remaining", "hosted_rivals")
CAPS = {"hosted_advice": 172, "hosted_remaining": 768}
TRANSIENT = (0, 429, 500, 502, 503, 504)


def question(key: str, item: Row) -> Row:
    """Use the exact format and sampler of the archived Neuronpedia replies."""
    text, draw = item["text"], item["draw"]
    if (not text.strip() or "<|" in text or type(draw) is not int or not 0 <= draw <= 10
            or key != f"{code(text)}/{draw}"):
        raise ValueError("Unplanned chat draw")
    return dict(modelId=read(DATA / "protocol.json")["hosted_id"], chat=[dict(role="user", content=text)],
                type=["LOGIT_LENS"], topN=1, temperature=0.7 if draw else 0, numCompletionTokens=600,
                enableThinking=False, stream=False)


def visible_answer(key: str, payload: Row, response: Row, asked: str) -> Row:
    """Parse the same visible answer fields as the stored upstream rows. Discard incidental lenses."""
    meta = response["meta"]
    if (meta["model"] != payload["modelId"] or meta["temperature"] != payload["temperature"]
            or meta["num_completion_tokens"] != payload["numCompletionTokens"]):
        raise ValueError("Unexpected hosted generation settings")
    tokens = [v["token"] if isinstance(v, dict) else v for v in response["tokens"]]
    record = reply(dict(id=key, body=payload, answer=dict(response, tokens=tokens), asked=asked))
    if not 0 <= record["tokens"] <= payload["numCompletionTokens"]:
        raise ValueError("Unexpected generation length")
    return record


def verify_returned(work: Row, result: Row) -> None:
    """Require an ordered, nonduplicated prefix of the original public request."""
    name = work["plan"]
    if name == "hosted_rivals":
        from .public_trial import verify
        verify(work, result)
        return
    if (name not in PLANS or name != result["plan"]
            or work["sha256"] != result["sha256"] or work["sha256"] != digest(DATA / f"{name}.json")
            or result["model"] != read(DATA / "protocol.json")["hosted_id"]):
        raise ValueError("Changed public task")
    items = read(DATA / f"{name}.json")["items"]
    keys = work["keys"]
    if (not 1 <= len(keys) <= CAPS.get(name, 160) or not set(keys) <= set(items)
            or len(set(keys)) != len(keys)):
        raise ValueError("Unknown public question")
    done = retries = 0
    attempts = result["attempts"]
    for i, attempt in enumerate(attempts):
        if done == len(keys) or keys[done] != attempt["key"]:
            raise ValueError("Out-of-order public attempt")
        if attempt["status"] == 200:
            retries = 0
            done += 1
        else:
            retries += 1
            if (attempt["status"] not in TRANSIENT or retries >= 3) and i+1 < len(attempts):
                raise ValueError("Unexpected public retry")
    if list(result["rows"]) != keys[:done] or (result["outcome"] == "complete" and done != len(keys)):
        raise ValueError("Missing or reordered public result")
    if name in CAPS:
        for k, r in result["rows"].items():
            b = question(k, items[k])
            limit = b["numCompletionTokens"]
            if (r["id"] != k or r["temperature"] != b["temperature"] or r["top_p"] is not None
                    or r["seed"] is not None or not 0 <= r["tokens"] <= limit
                    or (r["tokens"] < limit and r["stopped"] is not True)):
                raise ValueError("Changed public chat conditions")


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
    if name not in PLANS or not 1 <= size <= CAPS.get(name, 160):
        raise ValueError("Unknown hosted plan")
    path = DATA / (name + ".json")
    schedule("lens", outstanding("lens", list(read(path)["items"]))[:size], plan=name, sha256=digest(path))


def collect(out: Row, save: Callable) -> None:
    work = read(WORK)
    if work["operation"] != "lens" or work["plan"] not in PLANS:
        raise ValueError("Rejected operation")
    if work["plan"] == "hosted_rivals":
        from . import public_trial
        public_trial.collect(out, save)
        return
    path = DATA / (work["plan"] + ".json")
    questions = read(path)["items"]
    keys = work["keys"]
    answering = work["plan"] in CAPS
    if answering:
        from .replies import held, remaining
        expected = held if work["plan"] == "hosted_advice" else remaining
        if expected() != read(path):
            raise ValueError("Changed draw assignments")
    if (not keys or len(set(keys)) != len(keys) or len(keys) > CAPS.get(work["plan"], 160)
            or work["sha256"] != digest(path)):
        raise ValueError("Unverified plan")
    out.update(plan=work["plan"], sha256=work["sha256"], rows={}, attempts=[], phase="chat" if answering else "depth")
    save()
    start = 0.0
    for k in keys:
        item = questions[k]
        if not answering and k != code(chat(item["text"]) if item["chat"] else item["text"]):
            raise ValueError("Prompt mismatch")
        payload = question(k, item) if answering else body(item)
        for i in range(3):
            time.sleep(max(0, start+PACE-time.monotonic()))
            if time.time() > float(os.environ["STOP_AT"]) - 155:
                return
            start = time.monotonic()
            asked = datetime.now(timezone.utc).isoformat()
            status, response = request(payload)
            out["attempts"].append(dict(key=k, status=status, duration=round(time.monotonic()-start, 3)))
            if status == 200:
                out["rows"][k] = visible_answer(k, payload, response, asked) if answering else reduce(item, response)
                save()
                break
            save()
            if status not in TRANSIENT or i == 2:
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
