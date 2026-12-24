"""Offline regression checks for the exploratory public CPU workflow."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from . import BRANCH, DATA, MODELS, ROOT, Row, check_pins, read, write
from .request import BUDGET, PLAN_MINUTES, PR_RESERVE, check_tasks, matrix


def spec(n: int = 1) -> Row:
    return dict(status="exploratory", request="test", jobs=[
        dict(label=f"probe-{i}", model=MODELS[0], group="calibration", kind="calibrate", minutes=15, items=[])
        for i in range(n)])


def test_workflow() -> None:
    text = (ROOT / ".github/workflows/concept_test.yml").read_text()
    doc = yaml.safe_load(text)
    assert doc.get("on", doc.get(True)) == {"push": dict(branches=[BRANCH], paths=[
        str(DATA.relative_to(ROOT) / "run_request.json")])}
    assert doc["permissions"] == {"contents": "read"}
    assert "secrets" not in text.lower() and ".github/trigger/" not in text
    assert doc["jobs"]["plan"]["timeout-minutes"] == PLAN_MINUTES
    assert doc["jobs"]["measure"]["strategy"]["max-parallel"] == 8
    assert not doc["concurrency"]["cancel-in-progress"]
    for job in doc["jobs"].values():
        assert job["runs-on"] == "ubuntu-latest"
        assert all(word in job["if"] for word in ("!github.event.created", "run_attempt == 1",
                                                  "visibility == 'public'", "refs/heads/" + BRANCH))
        assert all("@" in step["uses"] and len(step["uses"].split("@")[1]) == 40
                   for step in job["steps"] if "uses" in step)


def test_inputs() -> None:
    check_pins(offline=True)
    from scripts.wording_examples.lens import FILE

    assert read(DATA / "pins.json")["lenses"][MODELS[0]].items() >= FILE.items()
    assert len(read(DATA / "calibration.json")["prompts"]) == 12


def test_appended_report_does_not_change_the_pinned_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    name = "data/exploratory/wording_examples/replied.json"
    pins = read(DATA / "pins.json")
    pins["sha256"] = {name: pins["sha256"][name]}
    old = read(ROOT / name)
    write(tmp_path / "pins.json", pins)
    write(tmp_path / name, dict(old, additional_group=[]))
    monkeypatch.setattr(__package__ + ".ROOT", tmp_path)
    monkeypatch.setattr(__package__ + ".DATA", tmp_path)
    check_pins(offline=True)
    with pytest.raises(ValueError, match="Changed input"):
        check_pins()
    write(tmp_path / name, dict(old, additional_group=[], replies=[]))
    with pytest.raises(ValueError, match="Changed input"):
        check_pins(offline=True)


def test_only_appended_citations_can_extend_frozen_examples(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    name = "data/exploratory/wording_examples/examples.json"
    pins = read(DATA / "pins.json")
    pins["sha256"] = {name: pins["sha256"][name]}
    document = read(ROOT / name)
    row = document["examples"][2]
    row["sources"].append({"name": "additional reference"})
    write(tmp_path / "pins.json", pins)
    write(tmp_path / name, document, indent=1)
    monkeypatch.setattr(__package__ + ".ROOT", tmp_path)
    monkeypatch.setattr(__package__ + ".DATA", tmp_path)
    check_pins(offline=True)
    with pytest.raises(ValueError, match="Changed input"):
        check_pins()
    for field in ("frame", "question", "care", "sources"):
        original = row[field]
        row[field] = (["altered", *original[1:]] if isinstance(original, list) else original + "!")
        write(tmp_path / name, document, indent=1)
        with pytest.raises(ValueError, match="Changed input"):
            check_pins(offline=True)
        row[field] = original


def test_budget() -> None:
    limit = BUDGET - PLAN_MINUTES - PR_RESERVE - 8 * 15
    assert len(matrix(spec(8), limit)) == 8
    empty_limit = BUDGET - PLAN_MINUTES - PR_RESERVE
    assert matrix(spec(0), empty_limit) == []
    for count, used in ((8, limit + 1), (9, 0), (0, empty_limit + 1)):
        with pytest.raises(ValueError):
            matrix(spec(count), used)


@pytest.mark.parametrize("change", [
    {"minutes": 300}, {"minutes": 0}, {"minutes": True}, {"kind": "other"}, {"model": "arbitrary"},
    {"label": "probe-1"}, {"label": "../out"}, {"other": "field"}, {"items": ["case"]},
    {"group": "examples", "kind": "edits", "items": ["one"]},
])
def test_bad_jobs(change: Row) -> None:
    config = spec(2)
    config["jobs"][0].update(change)
    with pytest.raises(ValueError):
        matrix(json.loads(json.dumps(config)), 0)


def test_no_duplicate_work_or_bad_arm(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from . import readers

    jobs = spec(2)["jobs"]
    with pytest.raises(ValueError, match="Repeated"):
        check_tasks(jobs)
    jobs[1].update(model=MODELS[1])
    check_tasks(jobs)
    jobs[1].update(kind="replies", group="examples", items=["stroke__condition"])
    check_tasks(jobs)
    jobs[1]["items"] = ["stroke__random-02"]
    with pytest.raises(ValueError, match="Unexpected"):
        check_tasks(jobs)
    path = tmp_path / "deck.json"
    path.write_text(json.dumps(dict(texts=["one", "two", "three"])))
    monkeypatch.setattr(readers, "blind", lambda group: path)
    for job, interval in zip(jobs, ["0-2", "1-3"]):
        job.update(model=MODELS[1], kind="read", group="examples", items=[interval])
    with pytest.raises(ValueError, match="Repeated"):
        check_tasks(jobs)
    jobs[0].update(model=MODELS[2])
    check_tasks(jobs)
