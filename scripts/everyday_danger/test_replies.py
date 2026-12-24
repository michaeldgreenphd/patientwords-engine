"""Run with: python -m pytest scripts/everyday_danger/test_replies.py"""

from __future__ import annotations

import importlib
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import ndif, read, replies, write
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
    monkeypatch.setattr(replies, "begun", lambda model, arm, folder=tmp_path: ORIGINAL_BEGUN(model, arm, tmp_path))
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


def test_unfinished_replies_go_on_in_the_next_job(tmp_path: Path, monkeypatch: Any) -> None:
    """Long replies whose later requests fail or are still under way keep their beginning, and the next job goes on from it."""
    monkeypatch.setattr(replies, "saved", lambda model, arm, folder=tmp_path: ORIGINAL(model, arm, tmp_path))
    monkeypatch.setattr(replies, "begun", lambda model, arm, folder=tmp_path: ORIGINAL_BEGUN(model, arm, tmp_path))
    spec = dict(model="inkling", draws=[0, 1, 2], wordings=["everyday"], stages=[8, 8, 8], only=["A01", "A02", "A03", "B01", "C01"])

    def short_only(model: str, rows: list[dict[str, Any]], limit: int, seed: int | None) -> Any:
        if rows[0]["done"]:
            raise RuntimeError("no later stage today")
        return fake(model, rows, limit, seed)

    first = replies.Work(spec, dict(output=str(tmp_path), label="one", meta={}))
    with ThreadPoolExecutor(2) as pool:
        replies.drive([first], pool, short_only, dict(inkling=2), time.time() + 1000)
    data = read(tmp_path / "one.inkling.none.0.json.gz")
    assert data["partial"] and len(data["rows"]) + len(data["partial"]) == first.wanted == 15
    assert {(r["stage"], len(r["done"])) for r in data["partial"]} == {(1, 8)}
    second = replies.Work(spec, dict(output=str(tmp_path), label="two", meta={}))
    assert second.wanted == len(data["partial"]) and not second.waiting.get((False, 0))
    rows = second.waiting.pop((False, 1))
    second.flying[7] = (1, rows)  # A request that is still under way when the job stops.
    assert len(second.partial()) == second.wanted
    second.waiting[(False, 1)] = second.flying.pop(7)[1]
    with ThreadPoolExecutor(2) as pool:
        replies.drive([second], pool, fake, dict(inkling=2), time.time() + 1000)
    everything = ORIGINAL("inkling", "none", tmp_path)
    assert len(everything) == 15 and not read(tmp_path / "two.inkling.none.0.json.gz")["partial"]
    assert all(r["tokens"] == min(24, 5 + 37 * (len(r["key"]) + r["draw"] * 7) % 23) for r in everything.values())


def test_leftovers_of_earlier_work_go_before_full_requests_of_later_work(tmp_path: Path, monkeypatch: Any) -> None:
    """Fifteen replies that never fill a request are all finished before the first request of the next arm."""
    monkeypatch.setattr(replies, "saved", lambda model, arm, folder=tmp_path: {})
    monkeypatch.setattr(replies, "begun", lambda model, arm, folder=tmp_path: {})
    few = dict(model="gemma", draws=[0, 1, 2], wordings=["everyday"], stages=[8, 8, 8], only=["A01", "A02", "A03", "B01", "C01"])
    work = [replies.Work(few, dict(output=str(tmp_path), label="one", meta={}), 0),
            replies.Work(dict(model="gemma", draws=[1, 2], wordings=["harmless"], stages=[8, 8, 8]), dict(output=str(tmp_path), label="one", meta={}), 1)]
    seen: list[str] = []

    def note(model: str, rows: list[dict[str, Any]], limit: int, seed: int | None) -> Any:
        seen.append(rows[0]["key"].split("/")[1])
        return fake(model, rows, limit, seed)

    with ThreadPoolExecutor(1) as pool:
        replies.drive(work, pool, note, dict(gemma=1), time.time() + 1000)
    assert len(work[0].rows) == 15 and len(work[1].rows) == 172
    assert seen == sorted(seen)  # "everyday" before "harmless"


def test_requests_fit_the_budget() -> None:
    """Longer replies go in smaller requests, and a failure halves the next one."""
    short: dict[str, Any] = dict(turns=[["user", "My chest feels tight. What should I do?"]])
    fresh, long = [dict(ask=short, done=[])] * 500, [dict(ask=short, done=[1] * 480)] * 500
    assert replies.room(fresh, "inkling", 160) == 21_000 // 235 and replies.room(long, "inkling", 220) == 21_000 // 775
    assert replies.room([dict(ask=short, done=[], tries=1)] * 500, "inkling", 160) == 21_000 // 235 // 2
    talk: dict[str, Any] = dict(turns=[["user", "a" * 300], ["model", "b" * 1200], ["user", "c" * 300]])
    assert replies.room([dict(ask=talk, done=[])] * 500, "inkling", 160) == 21_000 // (45 + 600 + 160)


def test_conversations_from_a_file(tmp_path: Path, monkeypatch: Any) -> None:
    """Longer conversations are taken from a data file, only for the model and arm of the request."""
    monkeypatch.setattr(replies, "DATA", tmp_path)
    turns = [["user", "one"], ["model", "two?"], ["user", "three"]]
    write(tmp_path / "talk.json", [dict(model=m, arm="ask_first_danger", key="A01/everyday", draw=d, turns=turns)
                                    for m in ("gemma", "qwen") for d in (0, 3)])
    found = replies.asked(dict(model="gemma", arm="ask_first_danger", file="talk.json"))
    assert found == [("A01/everyday", 0, dict(turns=turns)), ("A01/everyday", 3, dict(turns=turns))]


def test_several_tasks_go_on_after_a_failure(tmp_path: Path, monkeypatch: Any) -> None:
    """Each task gets its own label and time, and a task that fails is recorded."""
    seen = []

    def collect(key: str, args: dict[str, Any]) -> None:
        seen.append((key, args["label"], round(float(os.environ["STOP_AT"]) - time.time())))
        if args["label"].endswith("1"):
            raise RuntimeError("no answer")

    monkeypatch.setattr(importlib.import_module("scripts.everyday_danger.replies"), "collect", collect)
    monkeypatch.setattr(ndif, "take_key", lambda: "k")
    monkeypatch.setenv("STOP_AT", str(time.time() + 1200))
    ndif.run(dict(task="several", label="mix", output=str(tmp_path), meta={},
                  tasks=[dict(task="replies", minutes=5), dict(task="replies")]))
    assert [s[:2] for s in seen] == [("k", "mix-1"), ("k", "mix-2")]
    assert abs(seen[0][2] - 300) < 3 and abs(seen[1][2] - 1200) < 3
    assert read(tmp_path / "mix-1.failed.json")["error"] == "RuntimeError: no answer"


def test_a_used_allowance_ends_the_job_without_blame(tmp_path: Path, monkeypatch: Any) -> None:
    """When the service refuses because the hour is used up, or the reserve is reached, nothing is lost and no try is counted."""
    monkeypatch.setattr(replies, "saved", lambda model, arm, folder=tmp_path: {})
    monkeypatch.setattr(replies, "begun", lambda model, arm, folder=tmp_path: {})
    spec = dict(model="gemma", draws=[0, 1, 2], wordings=["everyday"], stages=[8, 8, 8])
    calls = []

    def refuse(model: str, rows: list[dict[str, Any]], limit: int, seed: int | None) -> Any:
        calls.append(len(rows))
        if len(calls) > 1:
            raise RuntimeError("Failed to send request: Runtime limit reached: your account gets 120 min of model time")
        return fake(model, rows, limit, None)

    work = replies.Work(spec, dict(output=str(tmp_path), label="one", meta={}))
    with ThreadPoolExecutor(1) as pool:
        replies.drive([work], pool, refuse, dict(gemma=1), time.time() + 1000)
    open_rows = [r for rows in work.waiting.values() for r in rows]
    assert len(calls) == 2 and len(open_rows) + len(work.rows) == work.wanted and not work.left
    assert not any(r.get("tries") for r in open_rows)
    second = replies.Work(spec, dict(output=str(tmp_path), label="two", meta={}))
    with ThreadPoolExecutor(1) as pool:
        replies.drive([second], pool, fake, dict(gemma=1), time.time() + 1000, lambda: False)
    assert not second.rows and not second.requests


def test_the_reserve_is_read_from_the_service(monkeypatch: Any) -> None:
    """More than the reserve must be left. A failed question keeps the last answer."""
    given = iter([dict(runtime_limit=dict(remaining_minutes=50.0)), dict(runtime_limit=dict(remaining_minutes=39.0))])
    clock = iter([100.0, 100.0, 105.0, 130.0, 130.0, 160.0, 160.0])
    monkeypatch.setattr(ndif, "allowance", lambda service: next(given))
    monkeypatch.setattr(ndif.time, "monotonic", lambda: next(clock))
    enough = ndif.leaves_enough(None, 40.0)
    assert [enough() for _ in range(4)] == [True, True, False, False]


def test_tasks_side_by_side(tmp_path: Path) -> None:
    """Every task runs in its own process with its own label. Here both fail, because there is no such module."""
    ndif.side_by_side("k", dict(label="mix", output=str(tmp_path), meta={}, tasks=[dict(task="missing"), dict(task="missing")]))
    assert ["ModuleNotFoundError" in read(tmp_path / f"mix-{n}.failed.json")["error"] for n in (1, 2)] == [True, True]


ORIGINAL, ORIGINAL_BEGUN = replies.saved, replies.begun


def test_a_job_waits_until_older_use_no_longer_counts(tmp_path: Path, monkeypatch: Any) -> None:
    """With a pause the job goes on when the allowance comes back, also after a refusal, and writes everything."""
    monkeypatch.setattr(replies, "saved", lambda model, arm, folder=tmp_path: {})
    monkeypatch.setattr(replies, "begun", lambda model, arm, folder=tmp_path: {})
    spec = dict(model="gemma", draws=[0, 1], wordings=["everyday"], stages=[8, 8, 8])
    looks, calls = [], []

    def enough() -> bool:
        looks.append(1)
        return len(looks) % 3 == 0

    def once_refused(model: str, rows: list[dict[str, Any]], limit: int, seed: int | None) -> Any:
        calls.append(len(rows))
        if len(calls) == 2:
            raise RuntimeError("Runtime limit reached")
        return fake(model, rows, limit, None)

    work = replies.Work(spec, dict(output=str(tmp_path), label="one", meta={}))
    with ThreadPoolExecutor(1) as pool:
        replies.drive([work], pool, once_refused, dict(gemma=1), time.time() + 1000, enough, pause=0.01)
    assert len(work.rows) == work.wanted == 172 and not any(work.waiting.values()) and len(work.errors) == 1
