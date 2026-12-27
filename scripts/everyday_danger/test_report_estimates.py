"""Check the report and the original four-place files separately."""

from __future__ import annotations

import pytest

from . import DATA, read
from .report_estimates import checked, numbers, with_bounds
from .result import text


def test_round_once_in_the_summary_and_tables() -> None:
    report = text()
    assert "2.9, 6.0 and -3.7" in report and "+6.0 [2.0, 10.1]" in report
    assert "9.2, 15.0 and 20.6" in report and "+15.0 [8.4, 22.3]" in report
    assert "36.4, 31.7 and 41.7%" in report and "36.4, 31.7, 41.7%" in report


def test_estimates_match_the_saved_readings() -> None:
    saved = read(DATA / "report_estimates.json")
    assert saved == numbers()
    assert saved["gemma"]["request_a_milder"][0] == pytest.approx(419 / 6930)
    assert saved["gemma"]["request_c_odds"][0] == pytest.approx(31 / 206)
    assert saved["qwen"]["still_unsafe"] == pytest.approx(43 / 103)


def test_original_bounds_stay_fixed_and_other_disagreements_stop_the_report() -> None:
    old = [-0.1255, -0.21, 0.04]
    assert with_bounds(-0.12546, old) == [-0.12546, -0.21, 0.04]
    assert old == [-0.1255, -0.21, 0.04]
    assert checked(0.12545, 0.1255) == 0.12545
    with pytest.raises(ValueError, match="disagrees"):
        checked(0.12544, 0.1255)
