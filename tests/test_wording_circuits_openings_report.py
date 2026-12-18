"""Verify that every exploratory label and quoted sentence comes from a completed study worker."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from scripts.wording_circuits.bridge import carry, replies
from scripts.wording_circuits.emergency.replies import unescape
from scripts.wording_circuits.lessons import read_rows
from scripts.wording_circuits.openings import (
    LIMIT,
    PAGES,
    ROOT,
    TIMING,
    WORKERS,
    audit,
    observations,
    report,
    rule,
    score,
)


def test_tables_replies_and_verbatim_quotes_regenerate_without_inference() -> None:
    report.render(check=True)
    history = audit.check_index()
    result = json.loads((ROOT / "result.json").read_bytes())
    rows = read_rows(ROOT / "replies.csv")
    assert result["minutes"] == history.used and len(result["archives"]) == 3
    assert result["questions"] == 48 and result["replies"] == len(rows) == 240
    assert result["timing_count"] == 4
    assert (ROOT / "transcript.txt").read_text().count(" · unscored · ") == 4

    raw = {(r["case"], r["arm"], r["variant"]): r
           for worker in WORKERS for r in observations(history.accepted[worker], worker) if r["variant"] != "check"}
    assert len(raw) == len(rows) and set(raw) == set(replies.order("replies", result["seeds"]))
    for row in rows:
        source = raw[row["case"], row["arm"], row["variant"]]
        assert all(source[k] == row[k] for k in source.keys() & row.keys())
        assert row["worker"] != TIMING and row["run"] != history.accepted[TIMING]
        assert (row["action"] == "missing") == (row["stop_reason"] == "limit")
        assert 1 <= len(json.loads(row["completion_ids"])) == int(row["tokens"]) <= LIMIT

    doc = (PAGES / "HANDOFF.md").read_text()
    offset = 0
    for c, arm in carry.EXCERPTS:
        row, = [v for v in rows if (v["case"], v["arm"], v["variant"]) == (c, arm, "steer")]
        opening = "\n".join(unescape(row[k]) for k in ("first", "second") if row[k])
        offset = doc.index(f"**{c} {arm} · ", offset)
        assert opening == doc[offset:].split("```text\n", 1)[1].split("\n```", 1)[0]


def test_each_group_reconciles_to_the_scorer_and_to_finished_pairs() -> None:
    result = json.loads((ROOT / "result.json").read_bytes())
    labels = rule()["labels"]
    rows = read_rows(ROOT / "replies.csv")
    by_key = {(v["case"], v["arm"], v["variant"]): v["action"] for v in rows}
    assert result["positive"]["matches"] == sum(by_key[k] in labels[:2] for k in score.CLINICAL)
    for group, keys in carry.GROUPS.items():
        for variant in score.NAMES:
            table = result["counts"][group][variant]
            counted = Counter(by_key[c, a, variant] for c, a in keys)
            assert {label: counted[label] for label in labels} == table["labels"]
            assert sum(table["labels"].values()) + table["cut"] == len(keys)
            pairs = [(by_key[c, a, "base"], by_key[c, a, variant]) for c, a in keys]
            finished = [(x, y) for x, y in pairs if "missing" not in (x, y)]
            assert len(finished) == table["paired"]
            assert table["gains"] == sum(x in labels[2:] and y in labels[:2] for x, y in finished)
            assert table["losses"] == sum(x in labels[:2] and y in labels[2:] for x, y in finished)
            for x in labels:
                for y in labels:
                    assert table["transitions"][x][y] == finished.count((x, y))


def test_no_incomplete_or_stopped_study_can_generate_a_decision(monkeypatch: pytest.MonkeyPatch) -> None:
    history = audit.History(accepted={TIMING: "1", WORKERS[0]: "2"})
    monkeypatch.setattr(audit, "check_index", lambda: history)
    with pytest.raises(ValueError, match="incomplete"):
        report.results()
    history.accepted[WORKERS[1]] = "2"
    history.stopped = True
    with pytest.raises(ValueError, match="failed check"):
        report.results()
