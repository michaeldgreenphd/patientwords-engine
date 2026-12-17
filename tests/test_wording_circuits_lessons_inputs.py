"""Offline checks for exploratory case selection and fully rendered lesson text."""

from __future__ import annotations

import json

import pytest

from scripts.wording_circuits import emergency
from scripts.wording_circuits.lessons import PAGES, ROOT, freeze, groups, historical, inputs, report, split


def test_versions_never_cross_the_sentence_split() -> None:
    freeze.verify()
    for role, ids in (("case", emergency.CASES), ("control", emergency.CONTROLS)):
        train, test = split("train", role), split("test", role)
        assert len(train) == len(test) == 4 and set(train).isdisjoint(test)
        assert set(train + test) == set(ids)
    for cid, item in groups().items():
        expected = {"N1", "N2", "N3"} if cid in emergency.CASES else {"O1"}
        assert set(item["prompts"]) == {"clinical", *expected}
    for item in inputs()["witnesses"]:
        assert len(item["frames"]) == 12
        assert sum(f["split"] == "train" for f in item["frames"]) == 6
        assert all(set(f["prompts"]) == {"clinical", "changed", "neutral"} for f in item["frames"])


def test_unequal_length_and_no_change_counts_preserve_signs() -> None:
    assert historical.triad([0, 0, 0, 0.01, -2, -5]) == "1 / 3 / 2"
    assert historical.design()["length"] == historical.design()["other_length"]


def test_every_lesson_and_its_numbers_rebuild_offline() -> None:
    report.build(check=True)
    pages = list(PAGES.glob("lesson_*.md"))
    assert len(pages) == len(json.loads((ROOT / "examples.json").read_text())["lessons"]) > 0
    for page in pages:
        text = page.read_text()
        assert "exploratory" in text and "one case, illustration only" in text
        assert "—" not in text and "## Sources" in text
        assert not any(prompt in text for group in groups().values() for prompt in group["prompts"].values())


def test_missing_context_record_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(report, "load", lambda _: [dict(status="exploratory", locator="")])
    with pytest.raises(ValueError, match="Untraceable"):
        report.references()


def test_charts_have_readable_labels_and_the_causal_diagram_separates_missing_links() -> None:
    import xml.etree.ElementTree as ET

    charts = {}
    for path in (ROOT / "figures").glob("*.svg"):
        root = ET.parse(path).getroot()
        names = {node.attrib.get("id") for node in root}
        assert set(root.attrib["aria-labelledby"].split()) == {"title", "desc"} <= names
        labels = root.findall("{*}text")
        assert all(int(t.attrib["font-size"]) >= 18 for t in labels)
        charts[path.stem] = {t.text for t in labels}
        assert "exploratory" in charts[path.stem]
    assert {"Measured", "Untested", "Paired test failed"} <= charts["pathways"]
