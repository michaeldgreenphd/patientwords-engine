"""Offline checks on the room selection using artificial counts."""

import pytest

from .choose import STROKE, choose
from .messages import messages

IDS = sorted({k.split("|")[0] for k in messages() if "|Nothing added|" in k})


def test_stroke_limit_and_priority() -> None:
    tally = {sid: 5 if i < 30 else 10 for i, sid in enumerate(IDS)}
    tally.update(dict.fromkeys(STROKE, 5))
    result = choose(tally)
    assert result == choose(dict(reversed(list(tally.items()))))
    assert len(result["chosen"]) == len(set(result["chosen"])) == 50
    assert len(result["stroke"]) == 4
    assert {k for k in tally if tally[k] == 5} - STROKE <= set(result["chosen"])
    assert sorted(sum(result["blocks"], [])) == result["chosen"]


def test_no_padding_or_override_of_stop() -> None:
    tally = {sid: 8 if i < 19 else 1 for i, sid in enumerate(IDS)}
    with pytest.raises(ValueError, match="Fewer"):
        choose(tally)
    tally[IDS[19]] = 2
    result = choose(tally)
    assert len(result["chosen"]) == 30 and len(result["by_band"]["low"]) == 10
    with pytest.raises(ValueError, match="70 complete"):
        choose(dict(tally, x=0))


def test_complete_main_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    from . import DATA, parts, read, request

    chosen = read(DATA / "chosen.json")
    monkeypatch.setattr(request, "used", lambda: 177)
    expected = {(r["key"], r["draw"]) for r in parts.plan({"part": "main"})["rows"]}
    got = set()
    for block, ids in enumerate(chosen["blocks"], 1):
        part = dict(part="main", block=block, replies=3, at_once=88)
        config = dict(status="exploratory", jobs=[dict(kind="hosted", label="made-up", minutes=5, args=dict(parts=[part]))])
        rows = parts.plan(request.job(config)["args"]["parts"][0])["rows"]
        assert len(rows) == 66 * len(ids)
        for i in range(0, len(rows), 22):
            group = rows[i:i+22]
            assert {r["key"].split("|")[0] for r in group} == {group[0]["key"].split("|")[0]} <= set(ids)
            assert len({r["draw"] % 3 for r in group}) == 1
            assert sum(r["key"].endswith("|none") for r in group) == 6
            assert len({r["key"] for r in group}) == 20
        actual = {(r["key"], r["draw"]) for r in rows}
        assert not got.intersection(actual)
        got.update(actual)
    assert got == expected and len(got) == 3300
    assert sum(k.endswith("|none") for k, d in got) == 900


def test_no_unknown_blocks() -> None:
    from . import parts, request

    for invalid in (0, False, 8):
        part = dict(part="main", block=invalid)
        with pytest.raises(ValueError):
            parts.plan(part)
        config = dict(status="exploratory", jobs=[dict(kind="hosted", label="made-up", minutes=20, args=dict(parts=[part]))])
        with pytest.raises(ValueError, match="block"):
            request.job(config)
