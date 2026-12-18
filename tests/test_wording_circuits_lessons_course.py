"""Exploratory checks of the course index, sources, fixed inputs and verification record."""

import json
import re

from scripts.wording_circuits.lessons import PAGES, ROOT, audit, inputs


def test_full_series_uses_substitutions_for_measured_numbers() -> None:
    book = json.loads((ROOT / "examples.json").read_text())
    lessons = book["lessons"]
    assert sorted(lessons) == [f"{i:02d}" for i in range(1, 13)]
    index = (PAGES / "README.md").read_text()
    assert len(re.findall(r"^\| \[\d+\.", index, re.MULTILINE)) == len(lessons)
    for i, entry in lessons.items():
        path = PAGES / f"lesson_{i}_{entry['short']}.md"
        assert f"]({path.name})" in index
        text = path.read_text()
        assert text.count("\n## ") == 7 and "Stanford CS 221M" in text
        assert ".csv)" in entry["sources"]
        body = "\n".join(p for section in entry["sections"] for p in section)
        # IDs, model names and links identify the inputs. Measured quantities come from the tables.
        plain = re.sub(r"\[Lesson (\d+)\]\(lesson_(\d+)_\w+\.md\)", "", body)
        plain = re.sub(r"\]\([^)]+\)|Gemma-2-2B(?:-it)?|Qwen3-4B", "", plain)
        assert not re.search(r"(?<!\w)\d+(?!\w)", plain), i


def test_committed_pages_do_not_reproduce_any_frozen_prompt() -> None:
    data = inputs()
    prompts = [value for item in data["groups"] for value in item["prompts"].values()]
    prompts.extend(value for item in data["witnesses"] for frame in item["frames"]
                   for value in frame["prompts"].values())
    pages = list(PAGES.glob("*.md"))
    for path in pages:
        page = path.read_text()
        assert "exploratory" in page and "—" not in page
        assert not any(p in page for p in prompts)


def test_handoff_matches_every_charged_job() -> None:
    audit.check_index()
    assert audit.job_table() in (PAGES / "HANDOFF.md").read_text()
