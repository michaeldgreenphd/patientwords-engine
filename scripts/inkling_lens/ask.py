"""Send a list of requests to Neuronpedia, one at a time and under its public limit, and keep every answer.

    python -m scripts.inkling_lens.ask REQUESTS.json OUTPUT_DIR

REQUESTS.json: {"plans": [{"name": ..., "path": "/api/lens/prompt", "every": seconds, "keep": "all", "items": [{"id": ..., "body": {...}}]}]}.
The public limit of the lens route is 240 requests an hour for each address, so one job runs at a time.
Answers are appended to OUTPUT_DIR/NAME.jsonl, so a stopped run keeps what it has. An error answer is
kept with its status and text; it is never turned into an empty reading.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests

BASE = "https://www.neuronpedia.org"
RETRY = {429, 500, 502, 503, 504}
PATHS = ("/api/lens/prompt", "/api/activation/source", "/api/search-all", "/api/search-topk-by-token")


def slim(path: str, answer: dict[str, Any], keep: str) -> dict[str, Any]:
    """Drop what no analysis reads. ``keep``: "all"; "last" = the readings at the end of the prompt; "text" = no readings."""
    if path != "/api/lens/prompt" or keep == "all":
        return answer
    if keep == "last":
        tokens, end = answer["tokens"], answer["meta"]["prompt_len"] - 1
        return dict(meta=answer["meta"], done=answer["done"], tokens=[t["token"] for t in tokens], ids=[t["id"] for t in tokens], last=tokens[end])
    return dict(meta=answer.get("meta"), done=answer.get("done"), tokens=[t["token"] for t in answer.get("tokens", [])])


def ask(session: requests.Session, path: str, body: dict[str, Any], tries: int = 6) -> tuple[int, Any]:
    wait = 20.0
    for attempt in range(tries):
        try:
            got = session.post(BASE + path, json=body, timeout=200)
        except requests.RequestException as error:
            status, text = 0, type(error).__name__
        else:
            if got.status_code == 200:
                return 200, got.json()
            status, text = got.status_code, got.text[:500]
        if status and status not in RETRY:
            return status, text
        if attempt < tries - 1:
            pause = wait
            if status == 429:
                pause = max(wait, float(got.headers.get("Retry-After") or 0))
            print("wait", round(pause), "s after", status or text, flush=True)
            time.sleep(min(pause, 900))
            wait = min(wait * 2, 600)
    return status, text


def main(source: Path, folder: Path) -> None:
    plans = json.loads(source.read_text(encoding="utf-8"))["plans"]
    if any(p["path"] not in PATHS for p in plans):
        raise SystemExit("Unknown route")
    folder.mkdir(parents=True, exist_ok=True)
    for plan in plans:
        send(plan, folder)


def send(plan: dict[str, Any], folder: Path) -> None:
    stop = float(os.environ.get("STOP_AT", "inf"))
    out = folder / f"{plan['name']}.jsonl"
    every = max(float(plan["every"]), 3.0)
    session = requests.Session()
    session.headers["User-Agent"] = "research-script"
    failed = 0
    with out.open("a", encoding="utf-8") as stream:
        for number, item in enumerate(plan["items"], 1):
            clock = time.time()
            if clock > stop:
                print("no time left at", item["id"], flush=True)
                break
            status, answer = ask(session, plan["path"], item["body"])
            row = dict(id=item["id"], asked=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock)), status=status, body=item["body"])
            row["answer" if status == 200 else "error"] = slim(plan["path"], answer, plan.get("keep", "all")) if status == 200 else answer
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            failed = failed + 1 if status in RETRY or not status else 0  # a refused request is an answer, not an outage
            print(number, "of", len(plan["items"]), item["id"], status, round(time.time() - clock, 1), "s", flush=True)
            if failed >= 5:
                raise SystemExit("Five failures in a row; stopping")
            time.sleep(max(0.0, every - (time.time() - clock)))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
