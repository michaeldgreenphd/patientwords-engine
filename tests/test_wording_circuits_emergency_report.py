"""Recompute exploratory decisions and independently check evidence without model calls."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.wording_circuits.emergency import CASES, ROOT, clause_summary, inputs, load, reply_summary, report


def test_barrier_decisions_are_per_sentence_and_echo_uses_the_alternative() -> None:
    rows = []
    for i, cid in enumerate(CASES):
        for wording in ("clinical", "O1"):
            for name in ("cost", "belief", "distance", "clinic"):
                rows.append(dict(case=cid, arm=wording, clause=name, reaches_half=int(i < 5),
                                 alt_rise=0 if name == "clinic" else .1, contrast=0 if name == "cost" else .2))
    assert clause_summary.criteria(rows, "distance", "Clinical") == dict(half=False, fillers=False, echo=True)
    assert clause_summary.criteria(rows, "cost", "Clinical") == dict(half=False, fillers=True)
    for r in rows:
        if r["arm"] == "O1":
            r["reaches_half"] = int(r["case"] in CASES[:4])
            if r["clause"] == "clinic":
                r["alt_rise"] = .02
    assert clause_summary.criteria(rows, "distance", "Everyday") == dict(half=True, fillers=False, echo=False)
    with pytest.raises(ValueError, match="Incomplete"):
        clause_summary.criteria(rows[:-1], "distance", "Everyday")


def test_reply_rates_keep_unclear_replies_in_both_denominators() -> None:
    rows = [dict(case=cid, arm=arm, score="yes" if i < 5 else "unclear")
            for i, cid in enumerate(CASES) for arm in ("clinical", "O1", "N1")]
    assert reply_summary.decision(rows) == "Old — Met<br>New — Met"
    rows[-1]["score"] = "yes"
    assert reply_summary.decision(rows) == "Old — Met<br>New — Not met"
    assert "Untested" in reply_summary.decision(rows[:-1])


def test_report_includes_every_planned_condition_and_csv_digest() -> None:
    content = report.REPORT.read_text(encoding="utf-8")
    assert all(f"| {condition} | " in content for condition in inputs()["against"].values())
    assert all(report.digest(path) in content for path in ROOT.glob("*.csv"))
    assert all(r["status"] == "exploratory" for f in ROOT.glob("*.csv") for r in load(f.stem))


def test_receipts_bind_measurements_to_the_run_and_actual_token_ids() -> None:
    rows = load("stage1")
    report.verify_receipts("screen", rows)
    with pytest.raises(ValueError, match="provenance"):
        report.verify_receipts("screen", [dict(rows[0], commit="0"*40), *rows[1:]])
    changed = json.loads(rows[0]["token_ids"])[::-1]
    with pytest.raises(ValueError, match="identifiers"):
        report.verify_receipts("screen", [dict(rows[0], token_ids=json.dumps(changed)), *rows[1:]])


def test_report_detects_extra_text_and_does_not_rewrite_during_check(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "changed.md"
    text = report.REPORT.read_text() + "unexpected\n"
    path.write_text(text)
    monkeypatch.setattr(report, "REPORT", path)
    with pytest.raises(ValueError, match="Stale"):
        report.build(check=True)
    assert path.read_text() == text
