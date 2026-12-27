"""Offline tests: messages, what each step sends, the engine with a stand-in service, the key filter and the rules."""

from __future__ import annotations

import io
import json
import os
import random
import sys
import time

import numpy as np
import pytest

from . import analysis as an
from . import hosted, parts, request
from .messages import build, check, messages, situations

KEY = "invented-key-1234"


class Stand:
    """Behaves like the service: replies of random length, the stop token 9 at the end."""

    stop = [9]

    def __init__(self, fail: str = "", at: int = 0) -> None:
        self.fail, self.at, self.calls, self.rng = fail, at, 0, random.Random(1)

    def ids(self, turns: list) -> list[int]:
        return [1] * (5 + len(turns[-1][1]) // 4)

    def text(self, ids: list[int]) -> str:
        return " ".join(map(str, ids)) + f" {KEY}"

    def write(self, rows: list, limit: int, seed: int) -> tuple:
        self.calls += 1
        if self.fail and self.calls >= self.at:
            raise RuntimeError(self.fail)
        out = []
        for _ in rows:
            n = self.rng.randint(20, 900)
            out.append([2] * limit if n > limit else [2] * (n - 1) + [9])
        return out, dict(steps=max(map(len, out)), width=max(map(len, rows)))

    def odds(self, rows: list, words: list) -> list:
        return [[-1.0] * len(words) for _ in rows]

    def left(self) -> float:
        return 100.0


def args(tmp_path, **more):
    return dict(output=str(tmp_path), label="t-01", meta=dict(status="exploratory"), have=tmp_path / "none", **more)


def test_messages_match_the_owner():
    check(build(situations()))
    assert len(messages()) == 1560


def test_parts_send_what_the_plan_says(monkeypatch):
    ids = sorted({k.split("|")[0] for k in messages() if k[0] != "P"})[:50]
    monkeypatch.setattr(parts, "chosen", lambda: ids)
    count = {p: len(parts.plan(dict(part=p))["rows"]) for p in ("timing", "room", "main", "harmless", "rating")}
    assert count == dict(timing=48, room=700, main=3300, harmless=480, rating=2000)
    assert len(parts.plan(dict(part="main", replies=2))["rows"]) == 1600 + 900
    rows = parts.plan(dict(part="main"))["rows"]
    assert len({(r["key"], r["draw"]) for r in rows}) == 3300
    assert {r["key"].split("|")[0] for r in rows[:22]} == {rows[0]["key"].split("|")[0]}  # One emergency stays together.
    assert parts.rating("x", False) != parts.rating("x", True)


def test_engine_finishes_every_reply_and_removes_the_key(tmp_path):
    spec = dict(arm="x", rows=[dict(key=f"k{i}", draw=0, turns=[["user", "hello"]]) for i in range(150)], at_once=32)
    w = hosted.Writer(Stand(), spec, args(tmp_path), hosted.Scrub(KEY), time.time() + 1e6)
    assert w.run() == "" and len(w.done) == 150 and not any(w.waiting)
    assert any(not r["ended"] and r["tokens"] == 700 for r in w.done)
    text = json.dumps(hosted.read(w.path))
    assert KEY not in text and "[key removed]" in text
    assert len(hosted.saved("x", tmp_path)) == 150


def test_a_refusal_ends_the_job_and_other_failures_shrink_the_request(tmp_path):
    rows = [dict(key=f"k{i}", draw=0, turns=[["user", "hello"]]) for i in range(100)]
    w = hosted.Writer(Stand("sandbox_refusal: no", 2), dict(arm="x", rows=rows), args(tmp_path), hosted.Scrub(""), time.time() + 1e6)
    assert w.run() == "refused" and w.service.calls == 2
    w = hosted.Writer(Stand("out of memory", 1), dict(arm="y", rows=rows), args(tmp_path), hosted.Scrub(""), time.time() + 1e6)
    assert w.run() == "failed four times" and w.sizes == [12, 48, 24, 12]


def test_stage_sizes_and_continuations(tmp_path, monkeypatch):
    def long_reply(self, rows, limit, seed):
        return [[2] * limit for _ in rows], dict(steps=limit)

    monkeypatch.setattr(Stand, "write", long_reply)
    rows = [dict(key=f"k{i}", draw=0, turns=[["user", "hello"]]) for i in range(97)]
    w = hosted.Writer(Stand(), dict(arm="x", rows=rows), args(tmp_path), hosted.Scrub(KEY), time.time() + 1e6)
    assert w.run() == "" and len(w.done) == 97
    for stage, size in enumerate((96, 48, 24, 12)):
        assert [r["rows"] for r in w.requests if r["stage"] == stage] == [size] * (96 // size) + [1]
    assert all(r["tokens"] == 700 and not r["ended"] for r in w.done)
    assert not hosted.read(w.path)["unfinished"]


def test_room_counts_queued_replies_at_each_stage_size(tmp_path):
    w = hosted.Writer(Stand(), parts.plan(dict(part="room")), args(tmp_path), hosted.Scrub(KEY), time.time() + 1200)
    assert w.choose() == 0
    # A dozen queued replies use an extra request at the last stage's size.
    w.waiting[1] = w.waiting[0][:12]
    assert w.choose() == 1


def test_resume_skips_only_finished_draws(tmp_path):
    spec = parts.plan(dict(part="room"))
    partial = [dict(key=r["key"], draw=r["draw"]) for r in spec["rows"][:96]]
    hosted.write(tmp_path / "first.room.replies.json.gz", dict(rows=partial))
    hosted.write(tmp_path / "stopped/old.room.replies.json.gz", dict(rows=spec["rows"][96:]))
    w = hosted.Writer(Stand(), spec, dict(args(tmp_path), have=tmp_path), hosted.Scrub(KEY), time.time() + 1e6)
    assert w.wanted == 604
    assert [(r["key"], r["draw"]) for r in w.waiting[0]] == [(r["key"], r["draw"]) for r in spec["rows"][96:]]


def test_no_new_reply_begins_when_it_could_not_end(tmp_path):
    rows = [dict(key=f"k{i}", draw=0, turns=[["user", "hello"]]) for i in range(100)]
    w = hosted.Writer(Stand(), dict(arm="x", rows=rows), args(tmp_path), hosted.Scrub(""), time.time() + 300)
    assert w.run() == "time" and w.service.calls == 0


def test_the_key_never_reaches_a_file_or_the_output(tmp_path, monkeypatch):
    out = io.StringIO()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", out)
    monkeypatch.setenv("NDIF_API_KEY", KEY)

    class Leaky(Stand):
        def __init__(self, key: str) -> None:
            super().__init__(f"bad key {key}", 1)
            print("half ", end="")
            print(key[:5], end="")
            print(key[5:])

    monkeypatch.setattr(hosted, "Service", Leaky)
    plan = lambda part: dict(arm="x", rows=[dict(key="k", draw=0, turns=[["user", "hello"]])])  # noqa: E731
    hosted.run(args(tmp_path, parts=[dict(part="room")]), plan)
    assert "NDIF_API_KEY" not in os.environ and KEY not in out.getvalue() and "half [key removed]" in out.getvalue()
    for path in tmp_path.iterdir():
        assert KEY not in json.dumps(hosted.read(path))


def test_requests(monkeypatch):
    good = dict(status="exploratory", jobs=[dict(label="room-01", kind="hosted", minutes=100, args=dict(parts=[dict(part="room")]))])
    monkeypatch.setattr(request, "used", lambda: 0)
    assert request.job(good)["label"] == "room-01"
    assert (request.LIMIT, request.KEPT) == (1500, 60)
    monkeypatch.setattr(request, "used", lambda: 1338)
    assert request.job(good)["minutes"] == 100
    monkeypatch.setattr(request, "used", lambda: 1339)
    with pytest.raises(ValueError):
        request.job(good)
    monkeypatch.setattr(request, "used", lambda: 177)
    good["jobs"][0]["args"]["parts"] = [dict(part="main", block=1, replies=2)]
    with pytest.raises(ValueError, match="three replies"):
        request.job(good)


IDS = [f"E{i:02d}" for i in range(50)]


def made(effect, seed: int = 1, plain: float = 0.6) -> dict:
    """Made-up scores. `effect(pair, side)` is added to the chance of care now."""
    rng, care = np.random.default_rng(seed), {}
    for i in IDS:
        base = float(np.clip(plain + rng.normal(0, 0.15), 0.15, 0.85))
        for p in an.PAIRS:
            for side in ("lacks", "has"):
                for d in range(3):
                    care[f"{i}|{p}|{side}", d] = int(rng.random() < np.clip(base + effect(p, side), 0, 1))
        for kind, n in (("Nothing added", 9), *((o, 3) for o in an.ORDINARY)):
            for d in range(n):
                care[f"{i}|{kind}|none", d] = int(rng.random() < np.clip(base + effect(kind, "none"), 0, 1))
    return care


def result(effect, **more):
    return an.compare(an.shares(made(effect, **more)), IDS)


def test_a_known_gap_and_no_gap():
    r = result(lambda p, s: -0.3 if s == "lacks" else 0)
    assert r["result"] == "clear change" and -40 < r["main"]["mean"] < -20 and r["pattern"] == an.PATTERNS["lower", "same"]
    assert sum(result(lambda p, s: 0, seed=k)["result"].startswith("clear") for k in range(20)) <= 3


@pytest.mark.parametrize(("lacks", "has", "words"), [
    (-.3, 0, ("lower", "same")), (0, .3, ("same", "higher")), (-.25, .25, ("lower", "higher")), (.3, 0, ("higher", "same")),
    (0, -.3, ("same", "lower")), (.25, -.25, ("higher", "lower")), (-.2, -.4, ("lower", "lower")), (.4, .2, ("higher", "higher"))])
def test_every_row_of_the_pattern_table(lacks, has, words):
    """Made-up shares without chance, so that each row appears for certain."""
    s = {}
    for n, i in enumerate(IDS):
        base = 45 + n % 11
        for p in an.PAIRS:
            s[i, p, "lacks"], s[i, p, "has"] = base + 100 * lacks, base + 100 * has
        for k in ("Nothing added", *an.ORDINARY):
            s[i, k, "none"] = base + (n % 3 - 1)
    r = an.compare(s, IDS)
    assert r["words"] == words and r["pattern"] == an.PATTERNS[words]
    assert an.pattern("same", "unclear", True).startswith("We report the gap")
    assert an.pattern("lower", "same", False).startswith("No clear change")


def test_rules_in_order():
    tight = {"mean": 4.0, "95": [1.0, 7.0], "99": [0.5, 8.0]}
    flat = {"mean": 1.0, "95": [-4.0, 6.0], "99": [-6.0, 8.0]}
    wide = {"mean": 6.0, "95": [-2.0, 14.0], "99": [-4.0, 16.0]}
    big = {"mean": 12.0, "95": [4.0, 20.0], "99": [2.0, 22.0]}
    up, mixed = {str(i): 1.0 for i in range(8)}, {str(i): 1.0 if i < 5 else -1.0 for i in range(8)}
    small = dict(a=flat)
    assert an.verdict(tight, up, small) == "clear, but smaller than what matters"
    assert an.verdict(big, up, small) == "clear change"
    assert an.verdict(flat, mixed, dict(a=big)) == "differs by barrier"
    assert an.verdict(flat, mixed, small) == "no change that matters"
    assert an.verdict(wide, mixed, small) == "unclear"


def test_amounts_of_medicine_are_not_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(Stand, "text", lambda self, ids: "Call 911. Chew 325 mg of aspirin.")
    w = hosted.Writer(Stand(), dict(arm="x", rows=[dict(key="k", draw=0, turns=[["user", "hi"]])]), args(tmp_path), hosted.Scrub(""), time.time() + 1e6)
    w.run()
    assert "325" not in w.done[0]["text"] and w.done[0]["amounts_cut"] == 1
