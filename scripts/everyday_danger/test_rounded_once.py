"""Run with: python -m pytest scripts/everyday_danger/test_rounded_once.py"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from . import DATA, Row, read
from .result import FOLDER, fill, reader, text
from .rounded_once import PROGRAMS, count_again, order, printed_differently

COUNT = """
from concurrent.futures import ProcessPoolExecutor
import numpy

def one(share):
    return [round(share, 4), round(2.6), round(0.156, 2), numpy.round([share], 4).tolist(), numpy.round([2.6]).tolist()]

if __name__ == "__main__":
    with ProcessPoolExecutor(1) as pool:
        open("found.txt", "w").write(str(list(pool.map(one, [0.15049]))))
"""
SAVED: Row = {"a": {"gain": [0.1505, 0.0841, 0.2233], "half": [0.0375, 0.0, 0.1], "n": 3, "kept": 0.4865}}
EXACT: Row = {"a": {"gain": [31 / 206, 0.08414, 0.2233], "half": [0.0375, 0.0, 0.1], "n": 3, "kept": 0.4844}}


def test_a_share_is_rounded_once() -> None:
    """15.049% is saved as 0.1505 and printed as 15.0, not as 15.1. A true half still goes up, and a count stays as it is."""
    template = "{{a > gain : points %}}, {{a > half : first %1}}, {{a > n}}"
    found, other = printed_differently(template, SAVED.__getitem__, EXACT.__getitem__)
    assert found == {"a > gain": EXACT["a"]["gain"]} and not other
    assert fill(template, SAVED.__getitem__)[0] == "+15.1 [8.4, 22.3], 3.8, 3"
    assert fill(template, SAVED.__getitem__, found)[0] == "+15.0 [8.4, 22.3], 3.8, 3"


def test_a_number_that_a_rule_decided_at_four_places_stays_as_saved() -> None:
    """Without rounding a draw that lies on a limit can fall on its other side. That is no matter of printing."""
    assert printed_differently("{{a > kept : %1}}", SAVED.__getitem__, EXACT.__getitem__) == ({}, ["a > kept"])


def test_an_old_exact_value_stops_the_report() -> None:
    """After a new count the exact values have to be made again."""
    with pytest.raises(ValueError, match="rounded_once"):
        fill("{{a > gain : first %1}}", {"a": {"gain": [0.1507, 0.0841, 0.2233]}}.__getitem__, {"a > gain": EXACT["a"]["gain"]})


def test_the_counts_run_without_rounding_to_four_places(tmp_path: Path) -> None:
    """Whole numbers and two places are rounded as before, and all of it holds in the processes that a program starts too."""
    package = tmp_path / PROGRAMS
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "count.py").write_text(COUNT)
    count_again(tmp_path, ["count"])
    assert (tmp_path / "found.txt").read_text() == "[[0.15049, 3, 0.16, [0.15049], [3.0]]]"


def test_all_counts_of_the_report_are_run() -> None:
    """The order stands in the report. The two programs after the counts are not among them."""
    names = order((FOLDER / "result_template.md").read_text(encoding="utf-8"))
    assert names[0] == "score" and names[-1] == "page" and len(names) == len(set(names)) == 38
    assert all(importlib.util.find_spec(f"{__package__}.{name}") for name in names)


def test_every_saved_value_changes_what_is_printed() -> None:
    """The file holds nothing that the report does not need, and the report uses it."""
    exact, files = read(DATA / "rounded_once.json"), reader(DATA)
    template = (FOLDER / "result_template.md").read_text(encoding="utf-8")
    for path, value in exact.items():
        assert fill(template, files, exact)[0] != fill(template, files, {k: v for k, v in exact.items() if k != path})[0], (path, value)
    assert "12.8 [8.2, 17.7]" in text() and "12.8 [8.3, 17.7]" not in text()
