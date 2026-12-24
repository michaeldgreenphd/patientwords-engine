"""The version check hands jobs to the paper's own code; these tests cover the request rules and the saved files."""

import gzip
import json

import pytest

from scripts import version_check
from scripts.version_check import collect, request

JOB = {"suite": "paper", "env": "old", "label": "next-gemma", "kind": "nextword", "minutes": 20, "args": {}}


def test_matrix_names_the_pins_and_python_of_each_environment():
    rows = request.matrix({"status": "exploratory", "jobs": [JOB, dict(JOB, env="new")]})
    assert [(r["python"], r["pins"]) for r in rows] == [("3.11", "old.txt"), ("3.13", "new.txt")]
    assert all("args" not in r for r in rows)


@pytest.mark.parametrize("change", [{"env": "other"}, {"suite": "other"}, {"label": "a; rm"}, {"minutes": 9999}, {"extra": 1}])
def test_matrix_refuses(change):
    with pytest.raises(ValueError):
        request.matrix({"status": "exploratory", "jobs": [dict(JOB, **change)]})


def test_matrix_refuses_a_repeated_job():
    with pytest.raises(ValueError):
        request.matrix({"status": "exploratory", "jobs": [JOB, JOB]})


def test_collect_keeps_results_by_environment(tmp_path, monkeypatch):
    monkeypatch.setattr(collect, "RAW", tmp_path / "raw")
    source = tmp_path / "received/graphs-new__graphs-urine"
    source.mkdir(parents=True)
    (source / "graph-urine-medical.json").write_text('{"a": "é"}', encoding="utf-8")
    collect.main(tmp_path / "received")
    saved = tmp_path / "raw/graphs-new/graph-urine-medical.json.gz"
    assert json.loads(gzip.decompress(saved.read_bytes())) == {"a": "é"}


def test_the_measured_commits_are_full_hashes():
    """actions/checkout cannot fetch a short one, so a whole run of 24 jobs failed at once."""
    assert all(len(c) == 40 for c in (version_check.PAPER, version_check.CONCEPT))


def test_an_earlier_run_is_saved_without_new_jobs():
    assert request.save_run({"jobs": []}) == ""
    assert request.save_run({"jobs": [], "save_run": 51500291885}) == "51500291885"
    for bad in ({"jobs": [JOB], "save_run": 51500291885}, {"jobs": [], "save_run": "1; rm"}):
        with pytest.raises(ValueError):
            request.save_run(bad)


def test_two_patch_jobs_keep_both_results(tmp_path, monkeypatch):
    monkeypatch.setattr(collect, "RAW", tmp_path / "raw")
    for job in ("patch-gemma", "patch-qwen"):
        folder = tmp_path / "received" / f"graphs-new__{job}"
        folder.mkdir(parents=True)
        (folder / "batch_summary.part_01.json").write_text(json.dumps({"job": job}))
    collect.main(tmp_path / "received")
    names = sorted(p.name for p in (tmp_path / "raw" / "graphs-new").iterdir())
    assert names == ["batch_summary.part_01__patch-gemma.json.gz", "batch_summary.part_01__patch-qwen.json.gz"]
