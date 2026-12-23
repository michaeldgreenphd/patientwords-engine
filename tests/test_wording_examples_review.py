"""Checks of the questions and sentences added after the second review."""

from __future__ import annotations

from scripts.wording_examples import DATA, read
from scripts.wording_examples.examples import load
from scripts.wording_examples.review import CONTROLS, PLAN, prompts, questions

PLANNED, EXAMPLES = read(PLAN), {e["id"]: e for e in load()}


def test_saved_files_match_the_plan():
    assert read(DATA / "review_questions.json")["questions"] == questions(PLANNED, EXAMPLES)
    assert read(DATA / "review_prompts.json")["prompts"] == prompts(PLANNED, EXAMPLES)


def test_first_parts_come_from_the_rewordings():
    rewordings = read(DATA / "rewordings.json")["rewordings"]
    for name, parts in PLANNED["first_parts"].items():
        assert all(whole.startswith(part[:-1]) for part, whole in zip(parts, rewordings[name], strict=True))


def test_control_sentences_do_not_give_the_meaning():
    rows = {r["id"]: r["text"] for r in prompts(PLANNED, EXAMPLES)}
    assert len(rows) == len(CONTROLS) * len(PLANNED["examples_for_controls"])
    for name in PLANNED["examples_for_controls"]:
        assert f'"{EXAMPLES[name]["everyday"].strip()}" means' not in "".join(rows[f"{name}/{k}"] for k in CONTROLS)
        assert EXAMPLES[name]["medical"].strip() not in rows[f"{name}/other word"]
