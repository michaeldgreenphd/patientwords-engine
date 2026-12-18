"""Exploratory pages, plots and reported arithmetic must still match the hosted evidence."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree

import pytest

from scripts.wording_circuits.followups import PAGES, ROOT, audit, existing, report, runtime
from scripts.wording_circuits.lessons import inputs


def test_complete_ledger_and_reproducible_reports() -> None:
    records = audit.check_index()
    assert runtime.spent() <= 250 and records
    for stage in runtime.LIMITS:
        rows = existing(stage)
        assert len(rows) == sum(r["rows"] for r in records if r["stage"] == stage
                                and not audit.record(r["run"], "request")["partial"])
        report.render(stage, True)
        result = report.summarize(stage)
        assert result["decision"] in ("passed", "missed", "not run")
        assert set(result["method"]) == {"D15", "I20"}
        if result["decision"] == "not run":
            assert len(rows) == 12
        else:
            assert all(float(r["self_error"]) == 0 for r in rows)
        plot = ElementTree.parse(ROOT / f"figures/{stage}.svg")
        assert plot.getroot().attrib["role"] == "img"


def test_links_and_prompt_boundary() -> None:
    rendered = list(PAGES.glob("*.md"))
    assert {p.name for p in rendered} >= {f"{kind}_{i}.md" for kind in ("plan", "test") for i in range(1, 4)} | {
        "HANDOFF.md"}
    examples = [p for g in inputs()["groups"] for p in g["prompts"].values()]
    examples.extend(p for w in inputs()["witnesses"] for f in w["frames"] for p in f["prompts"].values())
    index = (PAGES.parents[1] / "README.md").read_text()
    for path in rendered:
        text = path.read_text()
        assert "exploratory" in text.lower() and not any(sentence in text for sentence in examples)
        assert f"{PAGES.name}/{path.name}" in index
        for url in re.findall(r"\]\(([^)]+)\)", text):
            if "://" not in url:
                assert (path.parent / Path(url.split("#")[0])).is_file()
        if path.name.startswith("test_"):
            assert text.count("![") == 1
            assert len(re.findall(r"^\|---.*$", text, re.M)) == 1
            assert "**Exploratory test" in text or "**Not run." in text


def test_a_missing_individual_intervention_or_worker_baseline_invalidates_the_result() -> None:
    stage = "stability"
    rows = existing(stage)
    worker = audit.record(rows[0]["run"], "cs-" + stage)
    if worker["method_passed"]:
        with pytest.raises(ValueError):
            runtime.validate(stage, rows, dict(worker, checks=worker["checks"][:1]))
        altered = [*rows[:-1], dict(rows[-1], run="0")]
        with pytest.raises(ValueError):
            runtime.validate(stage, altered, worker)
        altered = [*rows[:-1], dict(rows[-1], self_error="1e-10")]
        with pytest.raises(ValueError):
            runtime.validate(stage, altered, worker)


def test_every_job_blocks_an_unbudgeted_run_attempt_and_admission_requires_all_charges(
        monkeypatch: pytest.MonkeyPatch) -> None:
    import yaml

    workflow = Path(".github/workflows/wording_circuits.yml")
    for job in yaml.safe_load(workflow.read_text())["jobs"].values():
        assert "github.run_attempt == 1" in job["if"]
    jobs = existing("jobs")
    assert jobs[-1]["role"] == "collect"
    monkeypatch.setattr(runtime, "existing", lambda name: jobs[:-1])
    with pytest.raises(ValueError, match="Missing"):
        runtime.spent()


def test_completed_public_file_matches_the_listing_fetched_before_the_request() -> None:
    from scripts.wording_circuits.followups import rebuild, release

    source = audit.record(existing("midpoint")[0]["run"], "cs-midpoint")["next_release"]
    assert source["file"] == release.FILENAME
    assert source["revision"] == rebuild.PIN["dictionary_revision"]
    assert source["sha256"] == rebuild.PIN["dictionary_sha256"]
    assert source["counts"] == list(release.COUNTS)
