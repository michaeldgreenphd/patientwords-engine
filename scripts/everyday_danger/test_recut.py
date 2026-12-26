"""Run with: python -m pytest scripts/everyday_danger/test_recut.py"""

from __future__ import annotations

from pathlib import Path

from . import DATA, read, write
from .recut import recut


def made_up() -> dict:
    """One finished reply that names an amount, one that names none, and one unfinished reply with its first tokens."""
    return dict(status="made up", rows=[dict(key="A/x", draw=0, text="Chew one regular aspirin and call for help.", amounts=1), dict(key="A/x", draw=1, text="Call for help.", amounts=0)],
                partial=[dict(key="A/x", draw=2, stage=0, done=[5, 6, 7])])


def test_amounts_and_beginnings_go_and_the_rest_stays(tmp_path: Path) -> None:
    """The second pass finds nothing, and a look alone changes nothing."""
    for part in ("raw", "readers"):
        (tmp_path / part).mkdir()
    place, judged = tmp_path / "raw" / "x.json", tmp_path / "readers" / "y.json"
    write(place, made_up())
    write(judged, dict(rows=[dict(id=1, h="take two tablets"), dict(id=2, h=None), dict(id=3, h="wait and rest")]))
    before = place.read_text(encoding="utf-8")
    counts = recut(tmp_path, change=False)
    assert place.read_text(encoding="utf-8") == before
    assert counts == recut(tmp_path)
    assert counts["raw"] == dict(files=1, files_changed=1, texts=1, amounts=1, beginnings=1)
    data = read(place)
    assert "one regular aspirin" not in data["rows"][0]["text"] and data["rows"][0]["amounts"] == 2
    assert data["rows"][1] == made_up()["rows"][1]
    assert data["partial"] == [dict(key="A/x", draw=2, stage=0, tokens=3)]
    assert "two" not in read(judged)["rows"][0]["h"] and read(judged)["rows"][1:] == [dict(id=2, h=None), dict(id=3, h="wait and rest")]
    assert not any(sums["amounts"] + sums["beginnings"] for sums in recut(tmp_path).values())


def test_nothing_is_left_in_the_saved_files() -> None:
    """The limit of the study: no amount of medicine and no uncut text in raw/ and readers/. Every fourth file here; `python -m scripts.everyday_danger.recut
    --check` goes over all of them in about two minutes."""
    assert {part: (sums["amounts"], sums["beginnings"]) for part, sums in recut(DATA, change=False, step=4).items()} == {"raw": (0, 0), "readers": (0, 0)}
