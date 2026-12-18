"""Check that exploratory retries cannot replace, duplicate or silently drop earlier observations."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.wording_circuits import CONTROL, COUNT
from scripts.wording_circuits import request as jobs
from scripts.wording_circuits.collect import combine_missing


def test_a_lost_worker_can_only_supply_completely_missing_planned_cases(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    coverage = {"stage1": dict(case_ids=["I04", "I24", CONTROL], partial=True)}
    (tmp_path / "status").mkdir()
    path = tmp_path / "status/coverage.json"
    path.write_text(json.dumps(coverage), encoding="utf-8")
    monkeypatch.setattr(jobs, "DATA", tmp_path)
    monkeypatch.setattr(jobs, "read_csv", lambda stage: [dict(case=CONTROL, frame="1")])
    config = dict(status="exploratory", stage="stage1", timeout=30, minutes_before=250,
                  fill_missing=True, case_ids=["I04", "I24"])
    assert jobs.missing_cases("stage1") == {"I04", "I24"}
    assert [item["ids"] for item in jobs.work_items(config)] == [["I04"], ["I24"]]
    for cases in ([CONTROL], ["B1"], ["I04", CONTROL]):
        with pytest.raises(ValueError, match="cannot replace"):
            jobs.work_items(dict(config, case_ids=cases))
    coverage["stage1"]["partial"] = False
    path.write_text(json.dumps(coverage), encoding="utf-8")
    with pytest.raises(ValueError, match="complete stage"):
        jobs.work_items(config)


def test_collector_keeps_the_previous_source_and_all_original_frames() -> None:
    original = [dict(case=CONTROL, frame=str(i), run="early") for i in range(1, COUNT + 1)]
    fresh = [dict(case="I04", frame=i, run="later") for i in range(1, COUNT + 1)]
    coverage = dict(case_ids=["I04", CONTROL], partial=True, note="The runner stopped.")
    config = dict(case_ids=["I04"], note="The retry recovered the missing case.")
    rows, state = combine_missing("stage1", original, fresh, coverage, config)
    assert not state["partial"] and state["case_ids"] == ["I04", CONTROL]
    assert [r for r in rows if r["case"] == CONTROL] == original
    assert [r for r in rows if r["case"] == "I04"] == fresh
    assert state["note"] == coverage["note"] + " " + config["note"]
    assert combine_missing("stage1", original, fresh[:-1], coverage, config)[1]["partial"]
    with pytest.raises(ValueError, match="Overlapping"):
        combine_missing("stage1", original, original[:1], coverage, dict(config, case_ids=[CONTROL]))
    with pytest.raises(ValueError, match="unexpected"):
        combine_missing("stage1", original, [dict(case="B2", frame=2)], coverage, config)
