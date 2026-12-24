"""The hosted Inkling readings: visit numbering, what is kept, and the shape of a request. No network."""

import json

import pytest

from scripts.inkling_lens import ask, build, place, save


def test_visits_reuse_twelve_stored_layers_three_times():
    assert [place(v) for v in (5, 6, 17, 18, 36, 41, 42, 47)] == [
        ("before the loop", 5), ("pass 1", 6), ("pass 1", 17), ("pass 2", 6), ("pass 3", 12), ("pass 3", 17), ("after the loop", 18), ("after the loop", 23)]


def test_slim_keeps_the_reading_at_the_end_of_the_prompt():
    tokens = [{"token": t, "id": i, "results": [i]} for i, t in enumerate("abc")]
    answer = {"meta": {"prompt_len": 2}, "done": {}, "tokens": tokens}
    assert ask.slim("/api/lens/prompt", answer, "last")["last"]["token"] == "b"
    assert ask.slim("/api/lens/prompt", answer, "text")["tokens"] == ["a", "b", "c"]
    assert ask.slim("/api/activation/source", answer, "text") is answer


def test_a_plan_refuses_repeated_names():
    with pytest.raises(ValueError):
        build.plan("x", [build.prompt("a", "t", ["LOGIT_LENS"])] * 2)


def test_an_unfinished_line_is_not_saved(tmp_path, monkeypatch):
    import gzip

    monkeypatch.setattr(save, "RAW", tmp_path / "raw")
    (tmp_path / "x.jsonl").write_text(json.dumps({"id": 1}) + "\n" + '{"id": 2, "ans', encoding="utf-8")
    save.main(tmp_path)
    assert gzip.decompress((tmp_path / "raw/x.jsonl.gz").read_bytes()).decode().splitlines() == ['{"id": 1}']
