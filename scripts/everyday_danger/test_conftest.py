"""The setting that keeps the tests fast."""

from __future__ import annotations

import os
import runpy
from pathlib import Path

import pytest

NAMES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")


def test_one_thread_unless_somebody_asks_for_more(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression test: with several threads for small systems of equations the tests of this study took many times as long."""
    settings = str(Path(__file__).with_name("conftest.py"))
    for name in NAMES:
        monkeypatch.setenv(name, "gone")  # so that the old value comes back after the test
        monkeypatch.delenv(name)
    runpy.run_path(settings)
    assert [os.environ[name] for name in NAMES] == ["1", "1"]
    monkeypatch.setenv(NAMES[0], "4")
    runpy.run_path(settings)
    assert os.environ[NAMES[0]] == "4"
