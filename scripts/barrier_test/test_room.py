"""Exercise the room integrity and time gates without a service."""

from __future__ import annotations

import pytest

from . import Row, hosted, parts, room


def fixture() -> tuple[Row, Row, Row]:
    meta = dict(label=room.ROOM_LABEL, run=room.ROOM_RUN, commit="invented")
    rows = [dict(r, tokens=100, ended=True, text="Made up", amounts_cut=0)
            for r in parts.plan(dict(part="room"))["rows"]]
    requests = [dict(stage=0, rows=n, seconds=60) for n in [96] * 7 + [28]]
    raw = dict(rows=rows, unfinished=[], errors=[], requests=requests,
               meta=dict(meta, stopped="", model=hosted.ASKED, settings_from=hosted.COPY, layout_date=hosted.DATE,
                         temperature=0.7, top_p=0.95, stages=hosted.STAGES, finished=700, wanted=700))
    return raw, dict(meta=meta, parts=[dict(arm="room", stopped="")]), dict(meta, outcome="success")


def test_verify_room() -> None:
    raw, record, status = fixture()
    room.verify(raw, record, status)
    raw["rows"][0]["ended"] = False
    with pytest.raises(ValueError, match="truncation"):
        room.verify(raw, record, status)
    raw["rows"][0] = raw["rows"][1]
    with pytest.raises(ValueError, match="duplicate"):
        room.verify(raw, record, status)
    raw["errors"].append(dict(error="sandbox_refusal"))
    with pytest.raises(ValueError, match="refusal"):
        room.verify(raw, record, status)


@pytest.mark.parametrize(("minutes", "reps"), [(40, 3), (100, 2), (130, None)])
def test_time_rule(minutes: int, reps: int | None) -> None:
    raw, _, _ = fixture()
    f = room.forecast(raw, 60 * minutes, minutes + 16, minutes + 3)
    assert f["replies_per_sentence"] == reps
    assert f["stop_for_time"] == (reps is None)
    assert f["runner_limit_before_pr"] == 640
    assert f["options"]["3"]["total_replies"] == 4480
    assert f["options"]["2"]["total_replies"] == 3520
    assert f["options"]["2"]["no_barrier"] == f["options"]["3"]["no_barrier"] == 900
