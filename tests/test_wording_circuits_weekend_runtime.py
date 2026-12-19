"""Test the exploratory planner, bounded decoding and archive checks without importing torch."""

from __future__ import annotations

import json
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from scripts.wording_circuits import Row, collect, openings, weekend
from scripts.wording_circuits.bridge.replies import split
from scripts.wording_circuits.emergency import digest
from scripts.wording_circuits.request import authorize, work_items
from scripts.wording_circuits.weekend import audit, design, generate, runtime, validate
from scripts.wording_circuits.worker import save


class FakeTokens:
    pad_token_id = 0

    def decode(self, ids: list[int], **kwargs: bool) -> str:
        return " ".join(map(str, ids))


def test_short_cap_and_turn_keep_only_the_actual_generated_tokens() -> None:
    tok = FakeTokens()
    row = generate.bounded([3, 4, 0, 0], [4], tok)
    assert row["tokens"] == 2 and row["completion_ids"] == "[3,4]" and row["stopped"] == 4
    assert generate.bounded([3] * 200, [4], tok)["truncated"] == 1
    assert generate.bounded([3] * 199 + [4], [4], tok)["truncated"] == 0
    for bad in [[3] * 199, [3] * 201, [], [3, 4, 1]]:
        with pytest.raises(ValueError):
            generate.bounded(bad, [4], tok)


def test_only_the_exact_plan_and_remaining_budget_are_authorized(monkeypatch: pytest.MonkeyPatch,
                                                                tmp_path: Path) -> None:
    h = audit.History()
    cfg = h.request("a")
    monkeypatch.setattr(runtime, "ROOT", tmp_path)
    monkeypatch.setattr(audit, "history", lambda: h)
    monkeypatch.setenv("GITHUB_REF_NAME", weekend.BRANCH)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    now = datetime.now()
    authorize(cfg, now)
    assert work_items(cfg) == design.items(cfg)
    assert list(cfg["estimates"].values()) == [9]
    for k, val in [("minutes_before", False), ("plan_sha256", "bad"), ("timeout", 200), ("workers", [])]:
        with pytest.raises(ValueError):
            work_items({**cfg, k: val})
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(ValueError):
        authorize(cfg, now)
    h.used = 1151
    with pytest.raises(ValueError):
        h.request("a")
    h.used = 1150
    assert h.request("a") == dict(cfg, minutes_before=1150)
    h.fail("a")
    h.fail("a")
    with pytest.raises(ValueError):
        h.request("a")


def example() -> tuple[Row, Row, list[Row]]:
    cfg = audit.History().request("a")
    old, label = openings.WORKERS[0], cfg["workers"][0]
    worker = openings.record("50380096735", old)
    source = openings.observations("50380096735", old)
    shared = {k: worker[k] for k in ("status", "model", "revision", "dtype")}
    shared.update(run="123", commit="a"*40)
    worker.update(shared, stage="a", batches=[], rows=60, item=design.items(cfg)[0], reference=None,
                  timeout=cfg["timeout"], plan_sha256=cfg["plan_sha256"], rule_sha256=cfg["rule_sha256"],
                  manifest_sha256=cfg["manifest_sha256"], window_sha256=None)
    rows = [{**{k: r.get(k, "") for k in generate.FIELDS}, **shared, "worker": label} for r in source[:12]]
    for i, b in enumerate(design.manifest("a")[label]):
        worker["batches"].append(dict(size=24, calls=2, lengths=[2]*24, padded_input=5,
                                      zero=0., changed=[], seconds=1., prefill=1., **design.describe(b)))
        for j, item in enumerate(b.items):
            rows.append({**dict.fromkeys(generate.FIELDS, ""), **shared, **design.describe(b),
                         "worker": label, "case": item.case, "arm": item.arm, "question": item.question,
                         "clause": item.clause, "batch": i, "row": j, "split": split(item.case),
                         "input_length": 5, "position": 4, "detail": "{}", "self_error": 0,
                         "stop": "turn", **generate.bounded([3, 107], worker["endings"], FakeTokens())})
    return cfg, worker, rows


def test_every_downloaded_field_and_worker_is_checked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg, worker, rows = example()
    label = cfg["workers"][0]
    root, incoming = tmp_path / "output", tmp_path / "incoming"
    incoming.mkdir()
    stamp = incoming / f"{label}.json"
    save(stamp, worker)
    values = stamp.with_suffix(".jsonl")
    values.write_text("".join(json.dumps(v) + "\n" for v in rows))
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for path in (stamp, values):
            z.write(path, path.name)
    monkeypatch.setattr(collect, "request", lambda: cfg)
    monkeypatch.setattr(collect, "work_items", design.items)
    monkeypatch.setattr(weekend, "ROOT", root)
    for module in (weekend, runtime):
        monkeypatch.setattr(module, "STATUS", root / "status")
    monkeypatch.setattr(runtime, "REQUEST", tmp_path / "request.json")
    monkeypatch.setenv("GITHUB_RUN_ID", worker["run"])
    monkeypatch.setenv("GITHUB_SHA", worker["commit"])
    monkeypatch.setenv("OUTPUT_DIR", str(incoming))
    collect.main()
    assert json.loads(runtime.REQUEST.read_bytes())["stage"] == "park"
    sha = "sha256:" + digest(archive)
    assert audit.verify(archive, "123", label, sha) == 60
    req = weekend.record("123", "request")
    data = weekend.raw("123", label)
    for k, v in [("question", "Wrong"), ("position", "9"), ("truncated", "1"), ("seed", "1")]:
        with pytest.raises(ValueError):
            validate.check(req, worker, [*data[:-1], {**data[-1], k: v}])
    with pytest.raises(ValueError, match="hash"):
        audit.verify(archive, "123", label, "sha256:" + "0"*64)
    file = root / "status" / f"123-{label}.csv"
    file.write_text(file.read_text().replace("3 107", "changed"))
    with pytest.raises(ValueError, match="differ"):
        audit.verify(archive, "123", label, sha)
