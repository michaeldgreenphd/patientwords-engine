"""The exploratory audit verifies every cell against the download and every rounded job cost."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.followups import audit


def jobs(run: int, stage: str = "stability") -> list[Row]:
    limits = [5, audit.runtime.LIMITS[stage], 15]
    return [dict(status="exploratory", run=str(run), stage=stage, job=str(10*run+i), role=role, used="2",
                 started="2026-12-18T01:31:00Z", finished="2026-12-18T01:32:01Z",
                 outcome="success", requested=str(limits[i]))
            for i, role in enumerate(("plan", "worker", "collect"))]


def test_whole_limits_are_reserved_and_elapsed_time_is_rounded_per_job() -> None:
    assert audit.runtime.reservations(jobs(1) + jobs(2)) == {"1": 0, "2": 6}
    with pytest.raises(ValueError, match="balance"):
        audit.runtime.reservations([row for n in range(26) for row in jobs(n)])
    with pytest.raises(ValueError):
        audit.runtime.reservations(jobs(1)[:-1])
    with pytest.raises(ValueError):
        audit.runtime.reservations(jobs(1) * 2)
    for bad in [dict(used="1"), dict(requested="80")]:
        block = jobs(1)
        block[1].update(bad)
        with pytest.raises(ValueError):
            audit.runtime.reservations(block)


def test_even_partial_worker_rows_must_match_in_order_and_at_full_precision(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "status"
    folder.mkdir()
    monkeypatch.setattr(audit, "ROOT", tmp_path)
    worker = dict(run="12", stage="stability", commit="a"*40, rows=2)
    status = json.dumps(worker)
    readings = [dict(run="12", commit="a"*40, mass=x) for x in (0.1000000001, None)]
    (folder / "12-cs-stability.json").write_text(status)
    (folder / "12-request.json").write_text(json.dumps(dict(worker, partial=True)))
    csv = folder / "12-partial.csv"
    header = "run,commit,mass\n"
    a, b = [f"12,{'a'*40},{x}\n" for x in ("0.1000000001", "")]
    csv.write_text(header + a + b)
    path = tmp_path / "file.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("cs-stability.json", status)
        archive.writestr("cs-stability.jsonl", "\n".join(map(json.dumps, readings)))
    digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    assert audit.verify(path, "12", digest, "stability") == 2
    with pytest.raises(ValueError, match="hash"):
        audit.verify(path, "12", digest[:-1] + "z", "stability")
    for change in [a, b + a, a + b + b, a.replace("0.1000000001", "0.1") + b, a + b.replace(",\n", ",0\n")]:
        csv.write_text(header + change)
        with pytest.raises(ValueError):
            audit.verify(path, "12", digest, "stability")
    csv.write_text(header + a + b)
    (folder / "12-cs-stability.json").write_text(json.dumps(dict(worker, rows=3)))
    with pytest.raises(ValueError, match="status"):
        audit.verify(path, "12", digest, "stability")
