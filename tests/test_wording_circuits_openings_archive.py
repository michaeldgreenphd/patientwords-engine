"""Exercise the exploratory collector with isolated test data and compare every archive field."""

from __future__ import annotations

import hashlib
import json
import struct
import zipfile
from pathlib import Path

import pytest

from scripts.wording_circuits import Row, collect, openings
from scripts.wording_circuits.bridge import replies, report
from scripts.wording_circuits.emergency import digest
from scripts.wording_circuits.followups import LAYER, stability
from scripts.wording_circuits.followups import runtime as prior
from scripts.wording_circuits.lessons import FROZEN
from scripts.wording_circuits.openings import RULE, TIMING, audit, design, runtime, validate
from scripts.wording_circuits.worker import save


def sample() -> tuple[Row, Row, list[Row]]:
    cfg = design.config(0)
    # Reuse the archived preliminary check as a fixture. The reply content is a placeholder.
    old, _ = report.observations("timing")
    shared = {k: old[0][k] for k in ("status", "model", "revision", "dtype")}
    shared.update(run="987", commit="a"*40)
    rows = [dict(r, **shared, worker=TIMING, stop_reason="") for r in old[:12]]
    stamp = hashlib.sha256(struct.pack("<2304f", 1., *[0.] * 2303)).hexdigest()
    fit = {"steer": dict(norm=1., sha256=stamp), str(cfg["seeds"][0]): dict(norm=1., sha256="b"*64)}
    worker = dict(shared, stage="timing", plan_sha256=design.PLAN, inputs_sha256=FROZEN, rows=16,
                  action_sha256=RULE, strength=stability.STRENGTH, seeds=cfg["seeds"], reference=None,
                  fitted=[1.] + [0.] * 2303, vectors=fit, agreement=dict(cosine=1., identical=True, max_abs=0.),
                  turn=4, endings=[4], padding=0, pinned=shared["revision"], memory_scope="limited",
                  method_passed=True, outcome="success", item=design.items(cfg)[0], timeout=cfg["timeout"],
                  architecture="aarch64", setup=10, timing=dict(four=5, prefill=2, step=.2, width=24, steps=3, setup=10),
                  batches=[dict(size=4, calls=3, padded_input=7, lengths=[3]*4, zero=0., changed=[0., 0.],
                                seconds=5, prefill=1.)])
    for c, a, v in design.order(TIMING, cfg["seeds"]):
        rows.append(dict(shared, **dict.fromkeys(prior.LABELS, ""), case=c, arm=a, variant=v, worker=TIMING,
                         question=replies.questions()[c, a], split=replies.split(c), input_length=7, position=6,
                         layer=LAYER, self_error=0., detail="{}", reply="One. Two.", completion_ids="[1,2,3]",
                         tokens=3, endings="[4]", stopped="", truncated=0, stop_reason="sentences"))
    return cfg, worker, rows


def test_stale_or_inconsistent_observations_cannot_count() -> None:
    cfg, worker, rows = sample()
    validate.check(cfg, worker, rows)
    for updates in [dict(split="held-out"), dict(completion_ids="[1,4,3]"), dict(tokens=4), dict(truncated=1),
                    dict(worker="unknown"), dict(variant="base"), dict(reply="Short"), dict(stop_reason="limit")]:
        with pytest.raises(ValueError):
            validate.check(cfg, worker, [*rows[:-1], {**rows[-1], **updates}])
    for updates in [dict(method_passed=False), dict(agreement={}), dict(strength=0), dict(action_sha256="other"),
                    dict(seeds=[]), dict(batches=[]), dict(timing=dict(worker["timing"], width=4))]:
        with pytest.raises(ValueError):
            validate.check(cfg, {**worker, **updates}, rows)


def test_collection_and_zip_check_reject_changed_rows_or_digests(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg, worker, rows = sample()
    root = tmp_path / "study"
    root.mkdir()
    (root / "action_rule.json").write_bytes((openings.ROOT / "action_rule.json").read_bytes())
    source = tmp_path / "incoming"
    source.mkdir()
    status = source / (TIMING + ".json")
    raw = status.with_suffix(".jsonl")
    save(status, worker)
    raw.write_text("".join(json.dumps(r) + "\n" for r in rows))
    path = tmp_path / "archive.zip"
    with zipfile.ZipFile(path, "w") as z:
        for file in (status, raw):
            z.write(file, file.name)
    monkeypatch.setattr(collect, "request", lambda: cfg)
    monkeypatch.setattr(collect, "work_items", design.items)
    for mod in (openings, runtime):
        monkeypatch.setattr(mod, "ROOT", root)
    parked = tmp_path / "request.json"
    monkeypatch.setattr(runtime, "REQUEST", parked)
    monkeypatch.setenv("GITHUB_RUN_ID", worker["run"])
    monkeypatch.setenv("GITHUB_SHA", worker["commit"])
    monkeypatch.setenv("OUTPUT_DIR", str(source))
    collect.main()
    assert json.loads(parked.read_text())["stage"] == "park"
    saved = openings.observations(worker["run"], TIMING)
    validate.check(cfg, worker, saved)
    args = path, worker["run"], TIMING
    sha = "sha256:" + digest(path)
    assert audit.verify(*args, sha) == 16
    with pytest.raises(ValueError, match="hash"):
        audit.verify(*args, "sha256:" + "0"*64)
    data = openings.raw_path(worker["run"], TIMING)
    data.write_text(data.read_text().replace("One. Two.", "One. Three."))
    with pytest.raises(ValueError, match="differ"):
        audit.verify(*args, sha)
    with pytest.raises(ValueError, match="overwrite"):
        collect.main()
