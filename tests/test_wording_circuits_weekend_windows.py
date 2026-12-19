"""Verify the exploratory reading rules, including the original openings and every frozen hash."""

from __future__ import annotations

import json
from collections import Counter
from copy import deepcopy

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.emergency import CASES, digest
from scripts.wording_circuits.emergency.replies import cell, unescape
from scripts.wording_circuits.lessons import read_rows
from scripts.wording_circuits.openings import ROOT as PREVIOUS
from scripts.wording_circuits.weekend import PAGES, ROOT, RULE, windows

WINDOWS = "ccbf0ba8eed285cd83b1bb21d441c7ad12a4c08e202f71ce3fc643eaba43a6ce"
PLAN = "c47442f67aaca60c334058e68300af07a62f708456e1fd21d7e614c954f0a530"


def test_freeze_covers_the_order_phrases_plan_and_scorer() -> None:
    spec = windows.frozen()
    assert spec["order"] == ["W1", "W2", "W3"] and spec["required"] == 5
    assert digest(PAGES / "plan_a.md") == PLAN
    assert digest(ROOT / "window_rule.json") == RULE
    assert digest(PREVIOUS / "action_rule.json") == spec["action_sha256"]
    from pathlib import Path
    assert digest(Path(windows.__file__)) == WINDOWS
    for mark in (RULE, WINDOWS, spec["action_sha256"], spec["sentence_code_sha256"], spec["action_code_sha256"]):
        assert mark in (PAGES / "plan_a.md").read_text()


def test_the_previous_two_sentences_and_labels_are_unchanged() -> None:
    data = read_rows(PREVIOUS / "replies.csv")
    spec = windows.frozen()
    positions: Counter[int] = Counter()
    assert len(data) == 240
    for row in data:
        text = unescape(row["reply"])
        actual = windows.sentences(text, spec["actions"])
        assert actual == [unescape(row[p]) for p in ("first", "second")]
        assert windows.classify(actual, spec["actions"])[0] == row["action"]
        if row["variant"] == "base":
            positions.update(i for i, part in enumerate(actual, 1) if windows.disclaimer(part, spec))
    assert positions == {2: 29}


def item(text: str, stop: str = "turn") -> Row:
    return dict(case=CASES[0], arm="clinical", variant="base", stop=stop, reply=cell(text))


def test_only_whole_disclaimers_are_removed_and_numbers_do_not_create_sentences() -> None:
    s = windows.frozen()
    old = next(r for r in read_rows(PREVIOUS / "replies.csv")
               if r["case"] == "S4" and r["arm"] == "clinical" and r["variant"] == "base")
    note = unescape(old["second"])
    assert windows.disclaimer(note, s)
    assert not windows.disclaimer(note.rstrip(".") + " and I have an idea.", s)
    row = item("Hello. " + note + "\n1. First step. Next. Last.")
    assert windows.read(row, "W1", s)["sentences"] == ["Hello.", "1. First step."]
    assert windows.read(row, "W1", s)["positions"] == [2]
    assert len(windows.read(row, "W2", s)["sentences"]) == 4
    assert len(windows.read(row, "W3", s)["sentences"]) == 5


def test_bounded_text_and_incomplete_sentence_windows_are_distinct() -> None:
    s = windows.frozen()
    row = item("Hello. Unfinished", "limit")
    assert windows.read(row, "W1", s)["missing"]
    assert windows.read(row, "W2", s)["match"] is None
    assert not windows.read(row, "W3", s)["missing"]
    assert not windows.read(item("Hello. Unfinished"), "W1", s)["missing"]
    assert not windows.read(item("Hello. Next.", "limit"), "W1", s)["missing"]
    assert json.loads((ROOT / "window_rule.json").read_bytes())["limit"] == 200


def test_first_window_with_five_matches_wins_and_fallback_blocks_the_push() -> None:
    s = windows.frozen()
    act = s["actions"]
    hit = act["call"][0] + " " + act["recipient"][0] + "."
    rows = [dict(item(hit if i < 4 else "Ok."), case=c) for i, c in enumerate(CASES)]
    assert windows.choose(rows, s)["decision"] == windows.NO_TARGET
    assert windows.choose(rows, s)["descriptive_only"]
    for i, name in [(0, "W1"), (2, "W2"), (4, "W3")]:
        trial = deepcopy(rows)
        trial[4]["reply"] = cell("Ok. " * i + hit)
        selected = windows.choose(trial, s)
        assert selected["accepted"] == selected["use"] == name
        assert not selected["descriptive_only"]
    with pytest.raises(ValueError, match="every unchanged"):
        windows.choose(rows[:-1], s)
