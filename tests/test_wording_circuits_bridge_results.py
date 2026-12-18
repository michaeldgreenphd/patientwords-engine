"""Regenerate the exploratory pages, readings and quoted evidence offline on every PR."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from scripts.wording_circuits.bridge import PAGES, ROOT, RULE, actions, audit, carry, existing, record, report, rule, runtime
from scripts.wording_circuits.emergency.replies import unescape
from scripts.wording_circuits.followups import TRAIN


def test_plans_action_rule_and_split_have_their_original_digests() -> None:
    files = {
        PAGES / "plan_1.md": "b17327f6e30f3324f9809833584a27fafda7532dd36c68ee3985747891311fe6",
        PAGES / "plan_2.md": "a7ec18485c75e304f692ce115adc13ad70fa354e22d268e2bacae30d481af182",
        Path(actions.__file__): "bf8e2a0e9cd0b4eabb21330ef32c0be7ca2909d76c32ff8f9a3b89bb199072ce",
        ROOT / "action_rule.json": RULE,
        ROOT.parent / "cs221m" / "cases.json": runtime.FROZEN,
    }
    for path, expected in files.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def test_charged_requests_archives_and_worker_limits_match_including_timeouts() -> None:
    receipts = audit.check_index()
    jobs = existing("jobs")
    assert [a["stage"] for a in receipts] == ["timing", "replies", "rank"]
    assert len(jobs) == 3 * len(receipts)
    assert all(re.fullmatch(r"sha256:[a-f0-9]{64}", a["digest"]) for a in receipts)
    assert all(a["artifact"] > 0 and a["rows"] == record(a["run"], "request")["rows"] for a in receipts)
    assert runtime.spent() == sum(int(j["used"]) for j in jobs) <= 151
    assert [int(j["requested"]) for j in jobs] == [5, 20, 15, 5, 100, 15, 5, 7, 15]
    assert runtime.limit("rank", runtime.spent()) < 1


@pytest.mark.parametrize("stage", ["replies", "rank"])
def test_stored_scores_and_reports_follow_checked_worker_rows(stage: str) -> None:
    report.render(stage, True)
    data = json.loads((ROOT / f"{stage}_result.json").read_bytes())
    assert data["status"] == "exploratory"
    assert data["revision"] == record(data["run"], f"cs-{stage}")["pinned"]
    if data.get("partial"):
        assert data["decision"] == "incomplete"


def test_only_saved_replies_are_shown_and_unfinished_turns_never_become_negative_examples() -> None:
    data = report.summarize("replies")
    body = [r for r in report.observations("replies")[0] if r["variant"] != "check"]
    clock = [r for r in runtime.timing_rows() if r["variant"] != "check"]
    assert data["replies"] == len(body) == 24
    assert data["missing"] == sum(int(r["truncated"]) for r in body) == 7
    assert data["unavailable"] == 120 and data["decision"] == "incomplete"
    assert len(clock) == 4 and "differences" not in data
    transcript = (ROOT / "transcript.txt").read_text()
    assert transcript.count("===== timing ·") == 4 and transcript.count("===== replies ·") == len(body)
    for row in clock + body:
        text = "\n".join(line.rstrip() for line in unescape(row["reply"]).splitlines())
        assert text.strip() in transcript
    opening = {}
    for raw, detail in zip(body, data["details"], strict=True):
        assert (detail["action"] is None) == bool(int(raw["truncated"]))
        if detail["action"] == rule()["labels"][0]:
            assert detail["evidence"] in unescape(raw["reply"])
        if raw["variant"] == "steer":
            opening[raw["case"], raw["arm"]] = unescape(raw["reply"])
    assert [(x["case"], x["arm"]) for x in data["excerpts"]] == list(carry.EXCERPTS)
    for item in data["excerpts"]:
        key = item["case"], item["arm"]
        if key in opening:
            assert all(s in opening[key] for s in item["sentences"])
        else:
            assert item["unavailable"] and "sentences" not in item
    metric = data["counts"]["held-out everyday"]
    assert metric["steer"]["matches"] == 0 and metric["base"]["matches"] is None
    assert metric["steer"]["paired"] == 0 and data["counts"]["controls"]["steer"]["gains"] is None


def test_two_infrastructure_failures_leave_only_the_reserved_base_worker(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    req = dict(record("50320449063", "request"))
    monkeypatch.setattr(runtime, "spent", lambda: 124)
    index = [r for r in existing("jobs") if r["stage"] != "rank"]
    monkeypatch.setattr(runtime, "existing", lambda name: index if name == "jobs" else [])
    req.update(minutes_before=124, timeout=7)
    with pytest.raises(ValueError, match="Two unsuccessful"):
        runtime.work(req)
    req.update(stage="rank", seeds=list(range(20261218, 20261238)))
    with pytest.raises(ValueError, match="Cannot replace"):
        runtime.work(req)
    # Recreate the moment before the rank results were collected.
    monkeypatch.setattr(runtime, "ROOT", tmp_path / ROOT.name)
    assert runtime.work(req)[0]["label"] == "cs-rank"
    for changes in [dict(timeout=8), dict(minutes_before=123), dict(seeds=[20261218])]:
        with pytest.raises(ValueError):
            runtime.work({**req, **changes})


def test_held_out_pairs_and_controls_cover_every_size_and_refit_on_a_single_worker() -> None:
    rows = existing("rank")
    worker = record(rows[0]["run"], "cs-rank")
    assert len(rows) == 12 + 32 * 177
    assert worker["architecture"] == "aarch64" and worker["threads"] == 4
    assert {r["run"] for r in rows} == {worker["run"]}
    report_rows = report.summarize("rank")
    assert report_rows["seeds"] == list(range(20261218, 20261238))
    assert report_rows["selected"] is None and report_rows["blocked"] == [1, 2, 4]
    assert [r["k"] for r in report_rows["curve"]] == [1, 2, 4, 8]
    assert [r["fit"] for r in report_rows["refits"]] == [f"omit-{c}" for c in TRAIN]
    for size in report_rows["curve"] + report_rows["refits"]:
        assert len(size["pairs"]) == 12 and size["omitted"] == 0
        assert size["joint"] == size["half"] == 0
        assert all(len(p["random_closed"]) == 20 for p in size["pairs"])
        assert all(p["case"] in ("S2", "S3", "S4", "S5") for p in size["pairs"])


def test_handoff_reuses_the_exact_counts_curve_and_five_prespecified_slots() -> None:
    text = (PAGES / "HANDOFF.md").read_text()
    one = report.summarize("replies")
    two = report.summarize("rank")
    assert report.counts(one) in text and report.curve(two) in text
    assert two["decision"] in text
    for item in one["excerpts"]:
        tag = f"**{item['case']} {item['arm']}**"
        assert tag in text
        if item.get("unavailable"):
            assert f"{tag} was unavailable" in text
        else:
            assert " ".join(item["sentences"]) in text
    assert f"{runtime.spent()} of {runtime.BUDGET}" in text


def test_unrequested_seed_or_misclassified_timeout_breaks_the_offline_audit(monkeypatch: pytest.MonkeyPatch) -> None:
    run = "50320449063"
    for change in (dict(seeds=[20261219]), dict(partial=False), dict(timeout=101)):
        def wrong(key: str, suffix: str) -> dict:
            data = record(key, suffix)
            return {**data, **change} if key == run and suffix == "request" else data

        monkeypatch.setattr(audit, "record", wrong)
        with pytest.raises(ValueError, match="measurement mismatch"):
            audit.check_index()
