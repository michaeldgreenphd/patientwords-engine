"""Publication safeguards for the frozen control. Only synthetic prompts are used in failure cases."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.wording_examples import background as bg


def test_public_rows_have_no_text_or_scores_when_sealed() -> None:
    control = bg.clauses(set())
    labels = [set(r) == {"label"} for r in control["rows"]]
    assert control["pairs"] == len(labels) == 50
    assert sum(labels) == 8
    assert len({r.get("label") for r in control["rows"] if "label" in r}) == 8
    assert all(ok or set(r) == {"clinical", "everyday", "clause", "words"}
               for ok, r in zip(labels, control["rows"], strict=True))
    # Compare as a boolean so assertion output cannot reveal an input, even on failure.
    saved = bg.read(bg.DATA / "background.json")["clauses"]
    matches = saved["rows"] == control["rows"] and saved["changed"] == control["changed"]
    assert matches


def _fake_rows() -> dict:
    return {"results": [
        {"index": i, "prompts": {"clinical": "source", "patient": "other"},
         "predictive_spread": {"clinical": [["A"]], "patient": [["B" if i <= 8 else "A"]]}}
        for i in range(1, 51)
    ]}


def test_withheld_rows_still_contribute_to_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bg, "read", lambda path: _fake_rows())
    monkeypatch.setattr(bg, "sealed_pair", lambda batch, index, prompt: index <= 8)
    control = bg.clauses({"A"})
    assert control["pairs"] == control["start_with_emergency"] == 50
    assert control["changed"] == control["lost_emergency"] == {"everyday": 8, "clause": 8}
    assert control["rows"][:8] == [{"label": f"sealed-{n:02d}"} for n in range(1, 9)]
    assert control["rows"][8]["words"] == ["A", "A", "A"]


def test_wrong_number_of_labels_stops_export(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bg, "read", lambda path: _fake_rows())
    monkeypatch.setattr(bg, "sealed_pair", lambda *args: False)
    with pytest.raises(bg.SealError, match="seal count"):
        bg.clauses(set())


@pytest.mark.parametrize("registry", [{}, {"blocked sample": "test"}])
def test_no_write_if_registry_empty_or_another_field_matches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, registry: dict[str, str]
) -> None:
    monkeypatch.setattr(bg, "DATA", tmp_path)
    monkeypatch.setattr(bg, "read", lambda path: {"classes": {"emergency care": []}})
    monkeypatch.setattr(bg, "clauses", lambda emergency: {})
    monkeypatch.setattr(bg, "situations", lambda: {"rows": [{"other": "BLOCKED   SAMPLE"}]})
    monkeypatch.setattr(bg, "lost_words", lambda emergency: {})
    monkeypatch.setattr(bg, "signs", lambda: {})
    monkeypatch.setattr(bg.seal_check, "sealed_registry", lambda *paths: registry)
    original = tmp_path / "background.json"
    original.write_text(json.dumps({"kept": True}), encoding="utf-8")
    with pytest.raises(bg.SealError):
        bg.main()
    assert json.loads(original.read_bytes()) == {"kept": True}
    assert list(tmp_path.iterdir()) == [original]
