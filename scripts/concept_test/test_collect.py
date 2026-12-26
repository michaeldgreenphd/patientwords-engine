"""Offline tests for exploratory CI artifact verification."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from scripts.wording_examples.minutes import rows_of

from .collect import hashed, store, verify_zip


def test_exact_archive_and_no_replacement(tmp_path: Path) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("job.json", b"{}")
    data = buffer.getvalue()
    entry = dict(digest="sha256:" + hashed(data), size_in_bytes=len(data))
    assert verify_zip(data, entry, "job") == b"{}"
    with pytest.raises(ValueError):
        verify_zip(data, entry, "other")
    with pytest.raises(ValueError):
        verify_zip(data + b"junk", entry, "job")
    dest = tmp_path / "dest.json"
    store(dest, b"{}")
    store(dest, b"{}")
    with pytest.raises(ValueError):
        store(dest, b"[]")
    assert dest.read_bytes() == b"{}"


def test_minutes_include_failure() -> None:
    job = dict(status="completed", started_at="2026-12-23T21:00:00Z", completed_at="2026-12-23T21:01:01Z")
    rows = rows_of("1", [dict(job, name="a", conclusion="failure"), dict(job, name="b", conclusion="skipped")])
    assert [r["minutes"] for r in rows] == [2]


def test_metadata_transport_requires_original_run_and_job(tmp_path: Path) -> None:
    from . import BRANCH, write
    from .collect import WORKFLOW, collect

    info = dict(id=123, head_branch=BRANCH, path=WORKFLOW, event="push", run_attempt=1, status="completed")
    write(tmp_path / "123/run.json", dict(info, id=234))
    with pytest.raises(ValueError, match="completed first attempt"):
        collect("123", metadata=tmp_path)
    write(tmp_path / "123/run.json", info)
    write(tmp_path / "123/jobs.json", dict(total_count=1, jobs=[dict(run_id=234)]))
    with pytest.raises(ValueError, match="job listing"):
        collect("123", metadata=tmp_path)
