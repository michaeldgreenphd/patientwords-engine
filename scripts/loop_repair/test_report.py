"""Preconditions and membership of the final exploratory report."""

from pathlib import Path

import pytest

from . import DATA, ROOT, encode
from . import report as build
from .artifacts import inputs
from .bank import build as inventory
from .bank import unpack


def test_verify_source_files_and_rebuild_inventory() -> None:
    assert encode(inventory()) == encode(unpack())
    paths = inputs()
    assert str((DATA / "inventory.json.gz").relative_to(ROOT)) in paths
    assert str((DATA / "scope.json").relative_to(ROOT)) in paths
    assert any(Path(n).parts[:2] == ("data", "simulated") for n in paths)
    assert "data/exploratory/wording_circuits/cases.json" in paths
    assert not any(n.endswith(("/results.json", "/SHA256SUMS")) for n in paths)


def test_report_requires_collected_check_only_park(monkeypatch: pytest.MonkeyPatch) -> None:
    for operation, conclusion in [("copy", "success"), ("park", "failure")]:
        data = dict(runs=[dict(operation=operation, conclusion=conclusion)])
        monkeypatch.setattr(build.validation, "ledger", lambda d=data: d)
        with pytest.raises(ValueError, match="parked"):
            build.archive()


def test_anchor_does_not_certify_a_transfer() -> None:
    groups = dict(qualifying=[], anchors=["a"], restricted=[], parallel=[])
    rank = dict(candidates=[dict(setting="abc", advances=True), dict(setting="other", advances=False)])
    sets, certified = build.choices(groups, rank)
    assert not certified and sets["anchors"] == ["a"]
    sets, certified = build.choices(dict(groups, qualifying=["b", "a"], original=["b"], parallel=["a"]), rank)
    assert certified == {"abc"} and sets["original"] == ["b"] and sets["parallel"] == ["a"]
