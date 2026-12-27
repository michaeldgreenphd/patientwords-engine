"""Exact values for the numbers of RESULT.md that would otherwise be rounded twice.

The counts are saved to four places. A share of 0.15049 is saved as 0.1505 and was printed as 15.1%, although it is 15.0%. This program runs all counts
again in a temporary copy of the study, where nothing is rounded to three or four places, and saves the exact value of every number of the report that is
printed differently then. The saved counts, the rules and the verdicts stay as they are.

Run after all counts and before result: python -m scripts.everyday_danger.rounded_once (about 45 minutes)
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from . import DATA, ROOT, Row, write
from .result import FOLDER, FORMS, LET, PLACE, agree, each, look, path_of, reader

PROGRAMS = Path(__file__).parent.relative_to(ROOT)
WITHOUT_ROUNDING = """

import builtins
import numpy

_one, _many = builtins.round, numpy.round
builtins.round = lambda x, places=None: _one(x) if places is None else x if places in (3, 4) else _one(x, places)
numpy.round = lambda x, places=0: numpy.asarray(x, float) if places in (3, 4) else _many(x, places)
"""


def order(template: str) -> list[str]:
    """The programs that count, in the order that the report gives, up to the last one."""
    listed = re.findall(r"`(\w+)`", template.split("Order of the counts:")[1].split("each as")[0])
    return listed[:listed.index("page") + 1]


def printed_differently(template: str, saved: Callable[[str], Row], exact: Callable[[str], Row]) -> tuple[Row, list[str]]:
    """The exact value of every number that changes when it is rounded once, and the numbers that differ by more than their last saved place."""
    short, found, other = dict(LET.findall(template)), {}, []
    for place in PLACE.finditer(LET.sub("", template)):
        form = FORMS[place[2] or ""]
        for path in each(path_of(place, short)):
            before, after = look(saved, path), look(exact, path)
            if form(before) == form(after):
                continue
            if agree(before, after):
                found[" > ".join(path)] = after
            else:
                other.append(" > ".join(path))
    return found, other


def count_again(place: Path, names: list[str]) -> None:
    """Run the programs in a copy of the study. The package in the copy switches the rounding off, so that it is off in every process that a program starts."""
    with (place / PROGRAMS / "__init__.py").open("a", encoding="utf-8") as file:
        file.write(WITHOUT_ROUNDING)
    one_thread = os.environ | dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")  # Faster for many small counts, as in conftest.py.
    for name in names:
        subprocess.run([sys.executable, "-m", ".".join([*PROGRAMS.parts, name])], cwd=place, env=one_thread, check=True, stdout=subprocess.DEVNULL)


def main() -> None:
    """Count everything again without rounding and save what the report needs of it."""
    template = (FOLDER / "result_template.md").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as place:
        for folder in (DATA, FOLDER, ROOT / PROGRAMS):
            shutil.copytree(folder, Path(place) / folder.relative_to(ROOT))
        count_again(Path(place), order(template))
        found, other = printed_differently(template, reader(DATA), reader(Path(place) / DATA.relative_to(ROOT)))
    write(DATA / "rounded_once.json", found)
    print(f"written: {len(found)} values. Left as saved, because they differ by more than the last saved place: {other}")


if __name__ == "__main__":
    main()
