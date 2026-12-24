"""Offline evidence checks for exploratory remote jobs."""

import io
import zipfile

import pytest

from . import encode
from .collect import cost, hash_bytes, preserve, verify


def test_failed_and_skipped():
    job = dict(id=12, status="completed", name="test", run_attempt=1, conclusion="failure",
               started_at="2026-12-24T00:01:00Z", completed_at="2026-12-24T00:02:01Z")
    assert cost(job)["minutes"] == 2
    assert cost(job | {"conclusion": "skipped"})["minutes"] == 0
    with pytest.raises(ValueError):
        cost(job | {"run_attempt": 2})


def test_archive_and_preservation(tmp_path):
    identity = dict(run=10, commit="a" * 40, status="exploratory")
    content = encode(identity | {"outcome": "complete"})
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w") as z:
        z.writestr("loop-measurements.json", content)
    raw = memory.getvalue()
    item = dict(name="exploratory-loop-10", digest="sha256:" + hash_bytes(raw), size_in_bytes=len(raw),
                workflow_run=dict(id=10, head_sha=identity["commit"]))
    assert verify(raw, item, identity) == content
    for change in (dict(run=12), dict(commit="b" * 40), dict(status="other")):
        with pytest.raises(ValueError):
            verify(raw, item, identity | change)
    with pytest.raises(ValueError):
        verify(raw + b"x", item, identity)
    path = tmp_path / "test"
    preserve(path, raw)
    preserve(path, raw)
    with pytest.raises(ValueError):
        preserve(path, b"other")


def test_check_only_is_allowed_only_when_parked() -> None:
    from .collect import check_artifact

    jobs = [dict(name="check", conclusion="success"), dict(name="ndif", conclusion="skipped")]
    parked = dict(jobs=jobs, operation="park", conclusion="success", artifact=None)
    check_artifact(parked)
    with pytest.raises(ValueError):
        check_artifact(dict(parked, operation="advice"))
    with pytest.raises(ValueError):
        check_artifact(dict(parked, artifact={"unexpected": True}))
    jobs[-1]["conclusion"] = "success"
    with pytest.raises(ValueError):
        check_artifact(parked)
