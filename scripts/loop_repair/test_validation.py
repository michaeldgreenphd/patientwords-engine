"""The exploratory audit can run offline with only the saved receipts and payloads."""

import pytest

from . import DATA, read
from .validation import coverage, minutes, request


def test_request_chain_and_minutes() -> None:
    data = read(DATA / "runs.json")
    head, second = data["runs"][:2]
    assert minutes(head) == sum(j["minutes"] for j in head["jobs"])
    with pytest.raises(ValueError):
        minutes(dict(head, minutes=head["minutes"]+1))
    prefix = dict(data, runs=[head])
    assert request(second, prefix, DATA)["nonce"] == second["nonce"]
    altered = dict(head, minutes=0)
    with pytest.raises(ValueError):
        request(second, dict(prefix, runs=[altered]), DATA)


def test_failed_job_partial_results_still_count() -> None:
    r = dict(operation="copy", conclusion="failure")
    w = dict(operation="copy", keys=["a", "b"])
    seen: set[str] = set()
    partial = dict(outcome="interrupted", rows=dict(a=[]))
    assert coverage(r, partial, w, seen) == 1
    with pytest.raises(ValueError):
        coverage(r, partial, w, seen)
    with pytest.raises(ValueError):
        coverage(dict(r, conclusion="success"), dict(partial, outcome="complete"), w, set())
    with pytest.raises(ValueError):
        coverage(r, dict(partial, rows=dict(c=[])), w, set())
    assert coverage(r, dict(partial, rows=dict(b=[])), dict(w, keys=["b"]), seen) == 1
    assert seen == {"a", "b"}


def test_final_upstream_files_have_verified_provenance(monkeypatch) -> None:
    from . import reserve, validation

    observed = validation.upstream()
    assert len(observed["files"]) == 7
    assert observed["files"]["replies"]["records"] == 297
    assert "design_sha256" in observed["files"]["fit"]
    monkeypatch.setattr(reserve, "from_git", lambda sha, path: b"different")
    with pytest.raises(ValueError, match="Newer hosted"):
        validation.upstream(True)
