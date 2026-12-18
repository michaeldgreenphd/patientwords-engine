"""Offline exploratory tests of the archive comparison and hash-first requirement."""

from pathlib import Path

import pytest

from scripts.wording_circuits.lessons import audit


def test_compare_rejects_missing_extra_reordered_or_reformatted_fields() -> None:
    saved = [dict(item="1", value="0.1"), dict(item="2", value="")]
    original = [dict(item=1, value=0.1), dict(item=2, value=None)]
    audit.compare(saved, original)
    for wrong in (original[:-1], original[::-1], [dict(item=1, value="0.10"), original[1]],
                  [dict(original[0], extra=1), original[1]]):
        with pytest.raises(ValueError):
            audit.compare(saved, wrong)


def test_hash_checked_before_zip_is_opened(tmp_path: Path) -> None:
    archive = tmp_path / "example.zip"
    archive.write_bytes(b"exploratory")
    with pytest.raises(ValueError, match="hash"):
        audit.verify(archive, "1", "sha256:" + "0" * 64, "it_check")


def test_budget_at_each_request_uses_prior_charges_and_full_next_limit() -> None:
    jobs = [dict(stage="base_check", role=role, requested=limit, used=used, run=run)
            for run in ("1", "2") for role, limit, used in
            [("plan", 5, 1), ("worker", 55, 9), ("collect", 15, 2)]]
    assert audit.reservations(jobs) == {"1": 0, "2": 12}
    with pytest.raises(ValueError, match="Ambiguous"):
        audit.reservations(jobs + jobs[-1:])
    jobs[-2]["requested"] = 570
    with pytest.raises(ValueError, match="exceeded"):
        audit.reservations(jobs)


def test_archive_index_checks_every_commit_and_both_status_counts() -> None:
    status = dict(status="exploratory", run="1", stage="probe", rows=2)
    worker = dict(status, commit="x"*40)
    archive = dict(status, digest="sha256:" + "0"*64, artifact=3)
    rows = [dict(run="1", commit="x"*40), dict(run="1", commit="x"*40)]
    audit.validate_record(worker.copy(), worker, archive, rows)
    with pytest.raises(ValueError, match="Unmatched"):
        audit.validate_record(dict(worker, rows=3), worker, archive, rows)
    with pytest.raises(ValueError, match="Unmatched"):
        audit.validate_record(worker, dict(worker, stage="y"), archive, rows)
    with pytest.raises(ValueError, match="Unmatched"):
        audit.validate_record(worker, worker, archive, [rows[0], dict(rows[1], commit="y"*40)])
