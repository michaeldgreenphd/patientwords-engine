"""Verify exploratory output against the complete saved jobs and fixed choice. No model import."""

from __future__ import annotations

import json

from scripts.wording_circuits.emergency import digest
from scripts.wording_circuits.lessons import read_rows
from scripts.wording_circuits.weekend import ROOT, RULE, audit, jobs, report, windows


def test_closed_stages_reproduce_exactly_from_archived_rows() -> None:
    # A workflow collector also runs this while its new files still await receipts.
    report.render(check=True, strict=False)
    h = audit.history(strict=False)
    assert h.used == sum(int(j["used"]) for j in jobs()) <= 1200
    verified = {(a["run"], a["label"]) for a in h.receipts}
    assert {(j["run"], j["label"]) for j in jobs() if j["role"] == "worker" and j["outcome"] == "success"} <= verified
    assert len(verified) == len(h.receipts)


def test_the_selected_window_and_both_closed_phrase_lists_are_frozen() -> None:
    rows = audit.history(strict=False).rows("a")
    spec = windows.frozen()
    selection = ROOT / "window.json"
    assert digest(selection) == "7ce9932cf053f3491e1c930f86d42e473ac2ef5df9d33a59dd8e95559ed189e0"
    assert digest(ROOT / "window_rule.json") == RULE
    assert spec["action_sha256"] == "d2ad69833b013c45ba46da1d30fa482437b3de56cfa6cb3367a90702231f598a"
    assert json.loads(selection.read_bytes()) == windows.choose(rows, spec)
    labels = read_rows(ROOT / "labels_a.csv")
    assert len(labels) == len({(r["case"], r["arm"], r["window"]) for r in labels}) == 48 * 3
    assert {r["window"] for r in labels} == set(spec["order"])
