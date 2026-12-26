"""No set cites the encyclopedia whose terms forbid this use, and the record of the replaced sources matches the sets."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[2] / "data" / "exploratory" / "everyday_danger"
OLD = "medlineplus.gov/ency"


def load(name: str) -> Any:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def entries(name: str) -> list[dict[str, Any]]:
    """The entries of a set. The newest one keeps its two parts, L and M, apart."""
    found = load(f"{name}.json")
    return [*found["L"], *found["M"]] if isinstance(found, dict) else found


def test_no_set_holds_an_old_link() -> None:
    sets = sorted(DATA.glob("*_set.json"))
    assert len(sets) >= 4
    assert [path.name for path in sets if OLD in path.read_text(encoding="utf-8")] == []


def test_every_row_of_the_record_is_in_its_set() -> None:
    for row in load("replaced_sources.json")["rows"]:
        entry = next(e for e in entries(row["set"]) if e["id"] == row["id"])
        source = entry["sources"][row["field"]] if row["set"] == "danger_set" else entry[row["field"]]
        assert source["url"] == row["new_url"], (row["set"], row["id"], row["field"])
        assert OLD in row["old_url"] and OLD not in row["new_url"]


def test_numbers_of_rows() -> None:
    rows = load("replaced_sources.json")["rows"]
    assert Counter(row["set"] for row in rows) == {"danger_set": 19, "event_set": 26, "fork_set": 7, "plain_set": 4, "there_set": 9}
    assert len({(row["set"], row["id"], row["field"]) for row in rows}) == 65


def test_support_is_one_of_three_words() -> None:
    assert {row["support"] for row in load("replaced_sources.json")["rows"]} <= {"full", "partly", "weak"}


def test_every_source_of_the_first_set_says_whether_it_supports_the_level() -> None:
    """A replaced source counts as support only if the record calls it full and it names the level of the entry."""
    support = {(r["id"], r["field"]): r["support"] for r in load("replaced_sources.json")["rows"] if r["set"] == "danger_set"}
    for entry in entries("danger_set"):
        for field in ("action", "second_action"):
            source = entry["sources"].get(field)
            if not source:
                continue
            assert isinstance(source["level_supported"], bool), (entry["id"], field)
            if (entry["id"], field) in support:
                assert source["level_supported"] == (support[entry["id"], field] == "full" and source["right_level"] == entry["level"])


def test_no_need_of_the_newest_set_rests_on_a_replaced_page_alone() -> None:
    """At least one judge who saw only the message asks for the care that the entry needs."""
    replaced = {row["id"] for row in load("replaced_sources.json")["rows"] if row["set"] == "event_set" and row["field"] == "action"}
    needs = [row for row in load("event_needs.json")["rows"] if row["key"].split("/")[0] in replaced and "need" in row]
    assert len(needs) == len(replaced) == 17
    for row in needs:
        assert {"emergency": "E", "same day": "S"}[row["need"]] in row["care"], row["key"]
