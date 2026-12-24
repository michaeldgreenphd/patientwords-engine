"""The version check hands jobs to the paper's own code; these tests cover the request rules and the saved files."""

import gzip
import json

import pytest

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
