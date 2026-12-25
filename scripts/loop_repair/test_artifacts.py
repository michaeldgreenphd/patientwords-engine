"""Round-trip the exploratory artifact envelope without reading an unfinished stage."""

import csv
import io
import json

import pytest

from .artifacts import MANIFEST, PRODUCTS, bundle, csv_bytes, manifest, publish, text


def test_preserve_missing_literal_zero_and_unicode() -> None:
    rows = [{"number": 0, "signal": False, "reading": None, "x": "présent\n\"test\""},
            {"x": ["one", "two"], "other": "=1+1", "reading": "unknown"}]
    data = list(csv.DictReader(io.StringIO(csv_bytes(4, rows).decode())))
    assert data[0]["number"] == "0" and data[0]["signal"] == "false" and data[0]["reading"] == ""
    assert data[0]["x"] == rows[0]["x"] and json.loads(data[1]["x"]) == rows[1]["x"]
    assert json.loads(data[1]["other"]) == "=1+1"
    with pytest.raises(ValueError):
        text(float("nan"))
    with pytest.raises(ValueError):
        csv_bytes(3, [dict(stage=1)])


def test_bundle_rebuild_checks_every_table_and_hash(tmp_path) -> None:
    tables = [({"n": 1}, [dict(row=i)]) for i in range(5)]
    files = bundle(tables, {"status": "exploratory"}, {})
    assert set(files) == PRODUCTS
    files[MANIFEST] = manifest(files, {})
    assert len(files[MANIFEST].splitlines()) == len(PRODUCTS)
    publish(files, tmp_path, False)
    publish(files, tmp_path, True)
    (tmp_path / "stage3.csv").write_bytes(b"changed")
    with pytest.raises(ValueError):
        publish(files, tmp_path, True)
    with pytest.raises(ValueError):
        publish(files, tmp_path, False)
    with pytest.raises(ValueError):
        bundle(tables[:-1], {"status": "exploratory"}, {})
