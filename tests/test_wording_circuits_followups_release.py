"""Check the exploratory layer 20 catalogue and immutable file choice with no network."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from scripts.wording_circuits.followups import release


def test_catalogue_choice_breaks_ties_downward_and_requires_a_pinned_public_file() -> None:
    assert release.nearest((71, 69, 80)) == 69
    assert release.FILENAME == "layer_20/width_16k/average_l0_71/params.npz"
    entries = [SimpleNamespace(rfilename=f"layer_20/width_16k/average_l0_{n}/params.npz",
                               size=1000, lfs=SimpleNamespace(sha256=f"{n:064x}")) for n in release.COUNTS]
    info = SimpleNamespace(private=False, gated=False, id=release.REPOSITORY, sha=release.REVISION, siblings=entries)
    assert release.identify(info)["sha256"] == f"{71:064x}"
    for key, value in [("private", True), ("gated", "auto"), ("sha", "0"*40), ("siblings", entries[1:])]:
        with pytest.raises(ValueError):
            release.identify(SimpleNamespace(**{**vars(info), key: value}))
    entries[2].lfs.sha256 = "invalid"
    with pytest.raises(ValueError, match="digest"):
        release.identify(info)
