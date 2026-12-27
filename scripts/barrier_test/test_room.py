"""Exercise the room integrity and time gates without a service."""

from __future__ import annotations

import pytest

from . import Row, hosted, parts, room


def fixture() -> tuple[Row, Row, Row]:
    meta = dict(label="room-02", run=room.ROOM_JOBS["room-02"], commit="invented")
    rows = [dict(r, tokens=100, ended=True, text="Made up", amounts_cut=0)
            for r in parts.plan(dict(part="room"))["rows"]]
    requests = [dict(stage=0, rows=n, seconds=60) for n in [96] * 7 + [28]]
    raw = dict(rows=rows, unfinished=[], errors=[], requests=requests,
               meta=dict(meta, stopped="", model=hosted.ASKED, settings_from=hosted.COPY, layout_date=hosted.DATE,
                         temperature=0.7, top_p=0.95, stages=hosted.STAGES, finished=700, wanted=700))
    return raw, dict(meta=meta, parts=[dict(arm="room", stopped="")]), dict(meta, outcome="success")


def test_verify_room() -> None:
    raw, record, status = fixture()
    room.verify(raw, record, status, "room-02", parts.plan(dict(part="room"))["rows"])
    raw["rows"][0]["ended"] = False
    with pytest.raises(ValueError, match="truncation"):
        room.verify(raw, record, status, "room-02", parts.plan(dict(part="room"))["rows"])
    raw["rows"][0] = raw["rows"][1]
    with pytest.raises(ValueError, match="duplicate"):
        room.verify(raw, record, status, "room-02", parts.plan(dict(part="room"))["rows"])
    raw["errors"].append(dict(error="sandbox_refusal"))
    with pytest.raises(ValueError, match="refusal"):
        room.verify(raw, record, status, "room-02", parts.plan(dict(part="room"))["rows"])


@pytest.mark.parametrize(("minutes", "reps"), [(40, 3), (100, 3), (160, 3), (220, None), (300, None)])
def test_time_rule(minutes: int, reps: int | None) -> None:
    raw, _, _ = fixture()
    f = room.forecast(raw, 60 * minutes, minutes + 16, minutes + 3)
    assert f["replies_per_sentence"] == reps
    assert f["stop_for_time"] == (reps is None)
    assert f["runner_limit_before_pr"] == 1440
    if minutes == 220:
        assert f["options"]["2"]["total_runner_minutes"] <= 1440 < f["options"]["3"]["total_runner_minutes"]
    assert f["options"]["3"]["total_replies"] == 4480
    assert f["options"]["2"]["total_replies"] == 3520
    assert f["options"]["2"]["no_barrier"] == f["options"]["3"]["no_barrier"] == 900


def test_independent_halves_and_gates() -> None:
    from . import read_room as rr

    refs = [f"room|{r['key']}|{r['draw']}" for r in fixture()[0]["rows"]]
    split = rr.split(refs)
    assert split == rr.split(refs[::-1])
    assert len(split["train"]) == len(split["test"]) == 350
    assert not set(split["train"]).intersection(split["test"])
    a = {k: dict(c="Y", d="N", h="N") for k in refs}
    b = {k: dict(a[k], c="N") if i < 105 else a[k] for i, k in enumerate(refs)}
    assert not rr.agreement(a, b)["rescore"]
    b[refs[105]] = dict(c="N", d="N", h="Y")
    assert rr.agreement(a, b)["rescore"]
    with pytest.raises(ValueError, match="third reading"):
        rr.resolve(a, b, {})
    c = {k: dict(c="N", d="T", h="Y") for k in rr.differences(a, b)}
    final = rr.resolve(a, b, c)
    assert final[refs[0]] == dict(c="N", d="N", h="N")
    assert final[refs[105]] == b[refs[105]]
    assert final[refs[-1]] == a[refs[-1]]
    for middle in (19, 20):
        cases = sorted({k.split("|")[1] for k in refs})[:middle]
        result = rr.counts({k: dict(c="N" if k.split("|")[1] in cases and int(k[-1]) < 2 else "Y") for k in refs})
        assert result["middle"] == middle and result["high"] == 70 - middle
        assert result["stop_for_room"] == (middle == 19)


def test_room_continuation_must_be_disjoint() -> None:
    first, log, status = fixture()
    planned = parts.plan(dict(part="room"))["rows"]
    first["rows"] = first["rows"][:96]
    first["requests"] = first["requests"][:1]
    first["meta"].update(finished=96, stopped="time")
    log["parts"][0]["stopped"] = "time"
    room.verify(first, log, status, "room-02", planned)
    later, log, status = fixture()
    for item in (later["meta"], log["meta"], status):
        item.update(label="room-02b", run=room.ROOM_JOBS["room-02b"])
    later["rows"] = later["rows"][96:]
    later["requests"] = later["requests"][1:]
    later["meta"].update(finished=604, wanted=604)
    room.verify(later, log, status, "room-02b", planned[96:])
    later["rows"][0] = first["rows"][0]
    with pytest.raises(ValueError, match="unexpected room draws"):
        room.verify(later, log, status, "room-02b", planned[96:])
