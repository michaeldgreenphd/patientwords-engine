"""Exploratory selection must match every marked source row, including the ambiguous ones."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from . import read
from .inputs import items
from .replies import ARMS, cells
from .report import sourced_table
from .scoring import READERS
from .sources import ORIGINAL, mapping, unique, validate


def test_all_and_only_sourced_verbatim() -> None:
    inventory = validate(read(ORIGINAL))
    marked = [r for r in inventory if r["status"] == "sourced"]
    cases = items("wordings")
    assert len(inventory) == 33 and len(cases) == len(marked) == 15
    assert list(cases) == [r["item_id"] for r in marked]
    for item in marked:
        record = cases[item["item_id"]]
        assert record["sides"]["everyday"]["term"] == item["phrase"]
        assert record["sides"]["medical"]["term"] == item["medical_wording"]
        assert record["family"] == record["rule"] == item["example_id"]
        assert record["sides"]["unrelated"] == items("examples")[record["family"]]["sides"]["unrelated"]
        assert inventory[int(record["source"].rsplit("/", 1)[1])] == item
    assert sum(r["repeats_everyday"] for r in cases.values()) == 3
    assert sum("different" in r["source_meaning"] for r in cases.values()) == 4
    assert len(cells(cases)) == 15 * len(ARMS) and len(set(cells(cases).values())) == 80
    for field in ("frame", "question"):
        row = cases["seizure_2"]["sides"]
        assert " an {term}" in row["everyday"][field] and " a {term}" in row["medical"][field]


def test_phrase_readings_do_not_replace_reply_scores() -> None:
    record = dict(id="seizure_2")
    reply = dict(record, readers={m: dict(action="x") for m in READERS}, seed=None)
    token_row, reply_row = sourced_table([record], [reply])
    assert token_row["phrase_source"] == reply_row["phrase_source"]
    assert "reader1" not in token_row and reply_row["reader1_action"] == "x"
    assert reply_row["phrase_meaning_2"] == "different" and not reply_row["repeats_everyday"]


def test_source_guard(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Duplicate source"):
        json.loads('{"a":1, "a":2}', object_pairs_hook=unique)
    for edit in (dict(status="unknown"), dict(phrase="  "), dict(reader_1={}), dict(item_id="../test"),
                 dict(item_id="stroke_2"), dict(link="none"), dict(other=1)):
        document = read(ORIGINAL)
        document["wordings"][0].update(edit)
        with pytest.raises(ValueError):
            validate(document)
    path = tmp_path / "different.json"
    path.write_bytes(ORIGINAL.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Source bytes"):
        mapping(path)
