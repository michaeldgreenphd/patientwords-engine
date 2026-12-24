"""Run with: python -m pytest scripts/everyday_danger/test_replies.py"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import read, replies
from .prompts import messages


def fake(model: str, rows: list[dict[str, Any]], limit: int, seed: int | None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Writes `need` tokens per row, which depends on the row, and fails once for a full batch."""
    if len(rows) == 40 and not any(r.get("tries") for r in rows) and seed is not None and seed % 5 == 0:
        raise RuntimeError("too much at once")
    out = []
    for row in rows:
        need = 5 + 37 * (len(row["key"]) + row["draw"] * 7) % 23
        done = (row["done"] + [1] * limit)[:need]
        out.append(dict(row, done=done, ended=len(done) == need and need < 22, text=f"take 2 tablets {row['key']}<|end_message|>"))
    return out, dict(runtime=1.0)


def test_every_reply_is_written_once(tmp_path: Path, monkeypatch: Any) -> None:
    """Stages, failures and a second job together give each message and draw exactly once."""
    monkeypatch.setattr(replies, "MOST", 40)
    monkeypatch.setattr(replies, "saved", lambda model, arm, folder=tmp_path: ORIGINAL(model, arm, tmp_path))
    spec = dict(model="inkling", draws=[0, 1, 2], wordings=["everyday", "plain"], stages=[8, 8, 8])
    first = replies.Work(spec, dict(output=str(tmp_path), label="one", meta={}))
    total = len(messages(["everyday", "plain"])) * 3
    assert first.wanted == total
    first.waiting[(False, 0)] = first.waiting[(False, 0)][:100]  # As if the time had run out.
    with ThreadPoolExecutor(3) as pool:
        replies.drive([first], pool, fake, dict(inkling=3), time.time() + 1000)
    data = read(tmp_path / "one.inkling.none.0.json.gz")
    assert data["meta"]["finished"] == len(data["rows"]) == 100 + total // 3
    second = replies.Work(spec, dict(output=str(tmp_path), label="two", meta={}))
    assert second.wanted == total - len(data["rows"])
    with ThreadPoolExecutor(3) as pool:
        replies.drive([second], pool, fake, dict(inkling=3), time.time() + 1000)
    everything = ORIGINAL("inkling", "none", tmp_path)
    assert len(everything) == total
    row = next(iter(everything.values()))
    assert row["text"].startswith("take [amount removed]") and row["amounts"] == 1 and "<|" not in row["text"]
    assert {r["ended"] for r in everything.values()} == {True, False}


def test_requests_fit_the_budget() -> None:
    """Longer replies go in smaller requests, and a failure halves the next one."""
    fresh, long = [dict(done=[])] * 500, [dict(done=[1] * 480)] * 500
    assert replies.room(fresh, "inkling", 160) == 21_000 // 235 and replies.room(long, "inkling", 220) == 21_000 // 775
    assert replies.room([dict(done=[], tries=1)] * 500, "inkling", 160) == 21_000 // 235 // 2


ORIGINAL = replies.saved
