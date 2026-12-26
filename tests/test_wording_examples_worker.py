"""Saving results: early and final collection of the same job must agree."""

import json

import pytest

from scripts.wording_examples import request, worker


@pytest.fixture
def folders(tmp_path, monkeypatch):
    monkeypatch.setattr(worker, "RAW", tmp_path / "raw")
    monkeypatch.setattr(worker, "STATUS", tmp_path / "status")
    source = tmp_path / "received" / "wording-examples-next"
    source.mkdir(parents=True)
    (source / "next.json").write_text(json.dumps(dict(value=1)))
    (source / "next.status.json").write_text("{}")
    return tmp_path


def test_the_same_file_is_saved_once_and_a_different_one_beside_it(folders):
    worker.collect(folders / "received", "11111")
    worker.collect(folders / "received", "11111")
    assert [p.name for p in (folders / "raw").iterdir()] == ["next.json"]
    assert [p.name for p in (folders / "status").iterdir()] == ["11111-next.status.json"]
    (folders / "received" / "wording-examples-next" / "next.json").write_text(json.dumps(dict(value=2)))
    worker.collect(folders / "received", "22222")
    assert sorted(p.name for p in (folders / "raw").iterdir()) == ["next.22222.json", "next.json"]
    assert json.loads((folders / "raw" / "next.json").read_text()) == dict(value=1)


def test_earlier_runs_are_numbers_only():
    assert request.earlier(dict(collect_from=[51234154083])) == ["51234154083"]
    assert request.earlier({}) == []
    with pytest.raises(ValueError):
        request.earlier(dict(collect_from=["1; rm -rf /"]))


def test_a_request_may_only_collect():
    assert request.jobs(dict(status="exploratory", jobs=[])) == []


def test_a_kind_that_saves_as_it_goes_does_not_break_the_last_save():
    """Regression: replies carry a meta field of their own, and the last save of two finished jobs failed on it."""
    got = worker.finished(dict(meta=dict(kind="replies"), replies=[1]), dict(kind="replies", seconds=2.0))
    assert got == dict(replies=[1], meta=dict(kind="replies", seconds=2.0))
