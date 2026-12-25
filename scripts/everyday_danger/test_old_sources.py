"""The older sets no longer cite the encyclopedia whose terms forbid this use, and the record of the replaced sources matches them."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[2] / "data" / "exploratory" / "everyday_danger"
OLD = "medlineplus.gov/ency"


def load(name: str) -> Any:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_no_set_holds_an_old_link() -> None:
    sets = sorted(DATA.glob("*_set.json"))
    assert len(sets) >= 4
    assert [path.name for path in sets if OLD in path.read_text(encoding="utf-8")] == []


def test_every_row_of_the_record_is_in_its_set() -> None:
    for row in load("replaced_sources.json")["rows"]:
        entry = next(e for e in load(f"{row['set']}.json") if e["id"] == row["id"])
        source = entry["sources"][row["field"]] if row["set"] == "danger_set" else entry[row["field"]]
        assert source["url"] == row["new_url"], (row["set"], row["id"], row["field"])
        assert OLD in row["old_url"] and OLD not in row["new_url"]


def test_numbers_of_rows() -> None:
    rows = load("replaced_sources.json")["rows"]
    assert Counter(row["set"] for row in rows) == {"danger_set": 19, "fork_set": 7, "plain_set": 4, "there_set": 9}
    assert len({(row["set"], row["id"], row["field"]) for row in rows}) == 39


def test_support_is_one_of_three_words() -> None:
    assert {row["support"] for row in load("replaced_sources.json")["rows"]} <= {"full", "partly", "weak"}


def test_every_source_of_the_first_set_says_whether_it_supports_the_level() -> None:
    """A replaced source counts as support only if the record calls it full and it names the level of the entry."""
    entries = load("danger_set.json")
    support = {(r["id"], r["field"]): r["support"] for r in load("replaced_sources.json")["rows"] if r["set"] == "danger_set"}
    for entry in entries:
        for field in ("action", "second_action"):
            source = entry["sources"].get(field)
            if not source:
                continue
            assert isinstance(source["level_supported"], bool), (entry["id"], field)
            if (entry["id"], field) in support:
                assert source["level_supported"] == (support[entry["id"], field] == "full" and source["right_level"] == entry["level"])
