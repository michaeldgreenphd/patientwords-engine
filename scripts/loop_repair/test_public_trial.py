"""Offline checks for public trial coverage, pacing and visible-only parsing."""

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone

import pytest

from . import DATA, digest, encode, read
from . import public_trial as trial
from .bank import code
from .generate import END, REPLY, THINKING, chat
from .request import make


def test_assignments_remain_exact() -> None:
    assert encode(trial.assignments()) == trial.PATH.read_bytes()
    rows = read(trial.PATH)["items"]
    assert Counter(item["arm"] for item in rows.values()) == dict(name=740, explain=740, think=740, base=377)
    assert len({(r["prompt"], r["draw"]) for r in rows.values()}) == len(rows)
    assert trial.COUNT <= trial.ATTEMPTS < 240 and trial.PERIOD >= 3600
    assert set(rows).isdisjoint(read(DATA / "hosted_remaining.json")["items"])
    with pytest.raises(ValueError):
        trial.prepare(trial.COUNT + 1)
    for op in ("ordinary", "probe"):
        with pytest.raises(ValueError):
            make(op, 5, "forbidden-resumption")


def response(body: dict, text: str, n: int) -> dict:
    t = chat(body["chat"][0]["content"], body["enableThinking"])
    return dict(meta=dict(model=body["modelId"], temperature=body["temperature"],
                          num_completion_tokens=body["numCompletionTokens"], prompt_len=1),
                done=dict(prompt_len=1, seq_len=n+1, completion=text),
                tokens=[dict(token=t)]+[dict(token="x")]*n)


@pytest.mark.parametrize("draw", [0, 1, 10])
@pytest.mark.parametrize("arm", ["name", "explain", "think"])
def test_only_visible_content_survives(arm: str, draw: int) -> None:
    high = arm == "think"
    key = f"rival/a/{arm}/{draw}"
    item = dict(trial="a", arm=arm, draw=draw, text="hello", prompt=code(chat("hello", high)))
    body = trial.payload(key, item)
    assert body["enableThinking"] == high and body["temperature"] == (0.7 if draw else 0)
    assert body["numCompletionTokens"] == (1024 if high else 600)
    prefix = THINKING+"unshown"+END+REPLY if high else ""
    r = trial.answer(key, body, response(body, prefix+"visible"+END+"tail", 8), "date")
    assert r["text"] == "visible" and r["stopped"] and b"unshown" not in encode(r)
    wrong = response(body, prefix, 8)
    wrong["tokens"][0] = chat("hello", not high)
    with pytest.raises(ValueError):
        trial.answer(key, body, wrong, "date")
    with pytest.raises(ValueError):
        trial.payload(key, dict(item, text="different"))
    if high:
        assert r["thinking_header"] and r["answer_header"]
        for value in (THINKING+"unshown"+REPLY+"unshown", THINKING+"unshown"+END, "unshown"):
            e = trial.answer(key, body, response(body, value, 1024), "date")
            assert not e["answer_header"] and not e["text"] and not e["stopped"] and b"unshown" not in encode(e)
        cut = trial.answer(key, body, response(body, prefix+"answer fragment", 1024), "date")
        assert cut["text"] == "answer fragment" and not cut["stopped"]


def test_no_overlap_with_earlier_window(monkeypatch) -> None:
    ledger = read(DATA / "runs.json")["runs"]
    turn = trial.allowed_after(ledger)
    work = dict(plan=trial.PATH.stem, operation="lens", sha256=digest(trial.PATH), keys=["a"])
    monkeypatch.setattr(trial, "pending", lambda: ["a", "b"])
    monkeypatch.setattr(trial.time, "time", lambda: turn-0.01)
    with pytest.raises(ValueError, match="hour"):
        trial.guard(work)
    monkeypatch.setattr(trial.time, "time", lambda: turn)
    trial.guard(work)
    with pytest.raises(ValueError, match="order"):
        trial.guard(dict(work, keys=["b"]))


def test_checkpoints_keep_one_ordered_prefix_and_stop_on_rate_limit(monkeypatch) -> None:
    from . import np_read
    records = read(trial.PATH)["items"]
    keys = list(records)[:3]
    work = dict(plan=trial.PATH.stem, operation="lens", sha256=digest(trial.PATH), keys=keys)
    old_read = trial.read
    monkeypatch.setattr(trial, "guard", lambda w: None)
    monkeypatch.setattr(trial, "read", lambda path: work if path == trial.WORK else old_read(path))
    monkeypatch.setenv("STOP_AT", "9999999999")
    times = iter(datetime.fromtimestamp(2_000_000_000+i, timezone.utc) for i in (0, 30, 35))
    clock = type("Clock", (), {"now": staticmethod(lambda tz: next(times))})
    monkeypatch.setattr(trial, "datetime", clock)
    monkeypatch.setattr(trial.time, "sleep", lambda _: None)
    schedule = iter((503, 200, 429))

    def fake(body):
        return next(schedule), response(body, REPLY+"ok" if body["enableThinking"] else "ok", 5)

    state = dict(model=read(DATA / "protocol.json")["hosted_id"], outcome="incomplete")
    monkeypatch.setattr(np_read, "request", fake)
    trial.collect(state, lambda: None)
    monkeypatch.setattr(trial, "datetime", datetime)
    assert list(state["rows"]) == keys[:1] and [r["status"] for r in state["attempts"]] == [503, 200, 429]
    np_read.verify_returned(work, state)
    changed = deepcopy(state)
    changed["attempts"][0]["status"] = 429
    with pytest.raises(ValueError, match="retry"):
        np_read.verify_returned(work, changed)
    changed = deepcopy(state)
    changed["attempts"][2]["asked"] = changed["attempts"][1]["asked"]
    with pytest.raises(ValueError, match="pace"):
        np_read.verify_returned(work, changed)
    with pytest.raises(ValueError, match="Missing"):
        np_read.verify_returned(work, dict(state, outcome="complete"))
