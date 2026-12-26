"""Checks of the records for other everyday wordings."""

from __future__ import annotations

from scripts.wording_examples import examples, read, write


def test_a_wording_keeps_the_fields_of_its_example(tmp_path, monkeypatch):
    monkeypatch.setattr(examples, "DATA", tmp_path)
    write(tmp_path / "other.json", dict(examples=[dict(id="stroke-x", like="stroke", everyday="a crooked smile")]))
    (row,) = examples.load(["stroke-x"], "other.json")
    (first,) = examples.load(["stroke"])
    assert row["everyday"] == "a crooked smile" and row["id"] == "stroke-x"
    assert {k: v for k, v in row.items() if k not in ("id", "like", "everyday")} == {k: v for k, v in first.items() if k not in ("id", "everyday")}
    assert read(examples.FILE)["examples"][0]["id"] == examples.load()[0]["id"]
