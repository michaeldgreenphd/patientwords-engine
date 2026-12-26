"""Freeze the exploratory, independently supplied phrases as inert data, in source order."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from . import DATA, REPO, Row, digest, read, write
from .inputs import examples, fallback

ORIGINAL = DATA / "everyday_wordings.json"
MAPPING = DATA / "wordings.json"
SOURCE = "data/exploratory/chil_sources/everyday_wordings.json"
REVISION = "7c1a435483d1f7f93cd7864f81aabc0bd98c0933"
SHA256 = "f2f5683b11fa88643327af0c8dcad02632a422b7b7c6fd88e745b922e6743f17"
BLOB = "d58a7e5d11bcc8905001bf97a17f5695556bc4b1"
TEXT_FIELDS = {"item_id", "example_id", "medical_wording", "phrase", "status", "source_tier",
               "full_reference", "link", "place_in_source", "date_opened", "region_or_group", "doubt"}
OPTIONAL = {"doi", "pmc_link", "secondary_link"}
READERS = ("reader_1", "reader_2")
CODES = {"same_meaning", "meaning_explanation", "other_meanings", "other_meaning_likelihood"}


def unique(pairs: list[tuple[str, object]]) -> Row:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate source field")
    return obj


def validate(data: Row) -> list[Row]:
    """Check all 33 rows before filtering. Never dereference source links or evaluate free text."""
    if (data["status"] != "exploratory" or data["branch"] != "gemini/chil-sources"
            or data["base_commit"] != read(DATA / "pins.json")["base"] or not isinstance(data["wordings"], list)):
        raise ValueError("Wrong source or missing wordings")
    seen = set()
    for row in data["wordings"]:
        required = TEXT_FIELDS | set(READERS)
        if not required <= set(row) <= required | OPTIONAL:
            raise ValueError("Unexpected wording schema")
        for k in set(row) - set(READERS):
            if not isinstance(row[k], str) or not row[k].strip():
                raise ValueError("Missing text field")
        uid = row["item_id"]
        if (not re.fullmatch(r"[A-Za-z0-9]+_[1-9][0-9]*", uid) or uid in seen
                or uid.split("_")[0] != row["example_id"] or row["status"] not in {"sourced", "adapted"}):
            raise ValueError("Unexpected wording ID, duplicate or status")
        seen.add(uid)
        date.fromisoformat(row["date_opened"])
        for field in {"link", "pmc_link", "secondary_link"} & set(row):
            url = urlsplit(row[field])
            if url.scheme != "https" or not url.hostname:
                raise ValueError("Invalid reference link")
        for key in READERS:
            if set(row[key]) != CODES or not all(isinstance(v, str) and v.strip() for v in row[key].values()):
                raise ValueError("Missing source reading")
    rows = data["wordings"]
    if (not rows or Counter(r["example_id"] for r in rows) != data["counts_by_example"]
            or sum(data["counts_by_example"].values()) != len(rows)):
        raise ValueError("Incorrect wording inventory")
    return rows


def mapping(source: Path) -> Row:
    if digest(source) != SHA256:
        raise ValueError("Source bytes differ from the frozen GitHub file")
    inventory = validate(json.loads(source.read_bytes(), object_pairs_hook=unique))
    original = {v["id"]: v for v in examples()}
    words = read(DATA / "words.json")
    third = next(v for v in fallback() if v["family"] == "S3")
    rows = []
    for i, entry in enumerate(inventory):
        uid, family = entry["item_id"], entry["example_id"]
        medical = entry["medical_wording"]
        if family == third["family"]:
            if not third["sides"]["medical"]["term"].endswith(medical) or entry["status"] != "adapted":
                raise ValueError("Unexpected emergency source")
            continue
        case = original[family]
        old = case["sides"]
        expected = old["medical"]["term"]
        if family in words["unknown"]:
            expected = words["condition_and_text_name"][family][1]
        if medical != expected:
            raise ValueError("Unrecognized medical referent")
        if entry["status"] != "sourced":
            continue
        everyday = dict(old["everyday"], term=entry["phrase"])
        # Change only the external indefinite article for the one vowel-initial noun.
        if uid == "seizure_2":
            for field in ("frame", "question"):
                if everyday[field].count(" a {term}") != 1:
                    raise ValueError("Expected one article before the term")
                everyday[field] = everyday[field].replace(" a {term}", " an {term}")
        sides = dict(old, medical=dict(old["medical"], term=medical), everyday=everyday)
        rows.append(dict(case, id=uid, category="sourced", sides=sides,
                         source=f"{ORIGINAL.name}#/wordings/{i}", repeats_everyday=everyday == old["everyday"],
                         source_meaning=[entry[r]["same_meaning"] for r in READERS]))
    selected = [r["item_id"] for r in inventory if r["status"] == "sourced"]
    if not selected or [r["id"] for r in rows] != selected:
        raise ValueError("Sourced rows missing, repeated or reordered")
    provenance = dict(branch="gemini/chil-sources", revision=REVISION, blob=BLOB, sha256=SHA256,
                      url=f"https://github.com/{REPO}/blob/{REVISION}/{SOURCE}",
                      checked_utc="2026-12-23T22:20:15Z", source=ORIGINAL.name, counts=dict(Counter(
                          r["status"] for r in inventory)), selected=selected,
                      rule="Every sourced item, including ambiguous and repeated phrases. Source medical term, "
                           "original frame and question. Indefinite article corrected for seizure_2.")
    return dict(status="exploratory", provenance=provenance, rows=rows)


def checked_rows() -> list[Row]:
    value = read(MAPPING)
    if value != mapping(ORIGINAL):
        raise ValueError("Changed source mapping")
    return value["rows"]


def freeze(source: Path) -> None:
    result = mapping(source)
    if ORIGINAL.exists() and digest(ORIGINAL) != SHA256:
        raise ValueError("Refusing to overwrite the source")
    if MAPPING.exists() and read(MAPPING) != result:
        raise ValueError("Refusing to change the selected rows")
    if not ORIGINAL.exists():
        with ORIGINAL.open("xb") as out:
            out.write(source.read_bytes())
    if not MAPPING.exists():
        write(MAPPING, result, indent=2)
    rows = checked_rows()
    print(len(rows), "sourced,", dict(Counter(r["family"] for r in rows)), digest(ORIGINAL))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    freeze(parser.parse_args().source)
