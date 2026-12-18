"""The exploratory attempt is kept even when a method check stops the whole worker."""

from __future__ import annotations

import hashlib
import json
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from scripts.logits_eval import resolve_pinned_model
from scripts.wording_circuits import Row, bridge
from scripts.wording_circuits.bridge import audit, runtime
from scripts.wording_circuits.lessons import steer
from scripts.wording_circuits.worker import save


def test_failed_exact_check_prevents_replies_but_the_archive_still_has_to_match(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bridge, "ROOT", tmp_path)
    monkeypatch.setattr(runtime, "ROOT", tmp_path)
    monkeypatch.setattr(runtime.prior, "REQUEST", tmp_path / "park.json")

    def terms(*args: Any, native: bool) -> Iterator[Row]:
        assert native
        for i, (cid, a) in enumerate(steer.check_order()):
            yield dict(case=cid, arm=a, layer=0, position=1, gap=1, remaining=.5, random_remaining=.75,
                       recovery=.5, advantage=.25, norm=1, random_norm=1, seed=steer.SEED, vector_sha256="a"*64,
                       self_error=1e-9 if i == 11 else 0)

    monkeypatch.setattr(steer, "check_method", terms)
    model, revision = resolve_pinned_model(runtime.CHAT)
    common = dict(status="exploratory", run="12", commit="b"*40, model=model, revision=revision, dtype="bfloat16")
    worker = dict(common, stage="timing", pinned=revision, outcome="success", rows=12)
    rows = [dict(common, **r) for r in runtime.measurements("timing", None, None, worker)]
    assert len(rows) == 12 and not worker["method_passed"]
    folder = tmp_path / "status"
    folder.mkdir()
    save(folder / "12-cs-timing.json", worker)
    runtime.finish(dict(worker, failed=[], missing=[], minutes_before=0), rows)
    assert json.loads((tmp_path / "park.json").read_bytes())["stage"] == "park"
    archive = tmp_path / "test.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("cs-timing.json", json.dumps(worker))
        stream.writestr("cs-timing.jsonl", "\n".join(map(json.dumps, rows)))
    digest = "sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest()
    assert audit.verify(archive, "12", digest, "timing") == 12
    with pytest.raises(ValueError, match="hash"):
        audit.verify(archive, "12", "sha256:"+"0"*64, "timing")
    path = tmp_path / "timing.csv"
    path.write_text(path.read_text().replace("1e-09", "0"))
    with pytest.raises(ValueError, match="differ"):
        audit.verify(archive, "12", digest, "timing")
