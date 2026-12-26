"""Check the two budget boundaries and refusal handling without network access."""

import pytest

from . import hosted, pace


def test_fixed_forecast_at_limit() -> None:
    # 100 replies to go at one minute each and one more minute for setup.
    for spent in (1339, 1340):
        result = pace.project(spent, 4380, 4380 * 60, [30], 1, 1, 0)
        assert result["forecast_minutes"] == spent + 101
        assert result["stop_for_time"] == (spent == 1340)


def test_initial_partition() -> None:
    result = pace.report("51967686259")
    assert result["used"] == 177
    assert result["jobs_left"] == 9 and result["forecast_minutes"] == 1185
    assert result["remaining_replies"] == 3780 and result["remaining_questions"] == 2000
    assert result["limit"] == 1440 and not result["stop_for_time"]


def test_refusal_and_unfinished() -> None:
    meta = dict(label="made-up", run="100", commit="fake", model=hosted.ASKED)
    status = dict(meta, outcome="success")
    pace.check_status(status, dict(meta=meta))
    with pytest.raises(ValueError, match="refusal"):
        pace.check_status(status, dict(meta=meta, errors=[dict(error="sandbox_refusal")]))
    with pytest.raises(ValueError, match="refusal"):
        pace.check_status(status, dict(meta=dict(meta, stopped="refused")))
    with pytest.raises(ValueError, match="unfinished"):
        pace.check_status(status, dict(meta=meta, unfinished=[dict(tokens=160)]))


def test_concurrent_checks_can_end_after_measurement() -> None:
    rows = [dict(label="plan", started="01", ended="02", run="A"),
            dict(label="hosted", started="02", ended="04", run="A"),
            dict(label="Paired checks", started="02", ended="06", run="check1", minutes="4"),
            dict(label="Standalone engine checks", started="02", ended="07", run="check1", minutes="5"),
            dict(label="plan", started="09", ended="10", run="B"),
            dict(label="Paired checks", started="10", ended="12", run="check2", minutes="2")]
    assert pace.split_checks(rows, "A") == (rows[:2], {"check1": 9})
    assert pace.split_checks(rows, "B")[1] == {"check1": 9, "check2": 2}
    result = pace.project(1339, 4380, 4380 * 60, [30], 1, 1, 0, 9)
    assert result["forecast_minutes"] == 1449 and result["stop_for_time"]
