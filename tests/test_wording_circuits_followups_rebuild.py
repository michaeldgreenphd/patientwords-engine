"""Offline exploratory checks of the two dictionary gates and the conditional sign rule."""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.followups import VERSIONS, Key, rebuild, retention
from scripts.wording_circuits.followups.scores import Reads
from scripts.wording_circuits.lessons import scope
from scripts.wording_circuits.readout import compact


def toy() -> list[Row]:
    rows = []
    for c, a in scope.ordered():
        first = a == "clinical"
        rows.append(dict(case=c, arm=a, variant="base", run="1", mass=0.75 if first else 0.25))
        if (c, a) in VERSIONS:
            for v, mass in [("same", 0.5), ("clean", 0.5), ("corrupt", 0.375)]:
                rows.append(dict(case=c, arm=a, variant=v, run="1", mass=mass))
    for c, a in rebuild.TEST_KEYS:
        rows.append(dict(case=c, arm=a, variant="rebuilt", run="1", mass=0.625 if a == "clinical" else 0.25,
                         detail=compact(dict(length2=2, error2=1))))
    return rows


def test_copy_recovery_and_specific_recovery_are_distinct_and_count_original_denominators() -> None:
    rows = toy()
    reads = Reads.index(rows)
    assert retention.step_a(rows)["passed"]
    for k in VERSIONS[:3]:
        reads.rows[k, "same"]["mass"] = 0.49
    for k in VERSIONS[3:6]:
        reads.rows[k, "corrupt"]["mass"] = 0.38
    r = retention.step_a(rows)
    assert r["recovered"] == r["specific"] == 9 and r["passed"]
    reads.rows[VERSIONS[6], "base"]["mass"] = 0.72
    r = retention.step_a(rows)
    assert r["omitted"] == 1 and r["specific"] == 8 and r["recovered"] == 8 and not r["passed"]


def test_both_state_and_probability_contrasts_have_to_survive_rebuilding() -> None:
    rows = toy()
    reads = Reads.index(rows)
    assert retention.step_b(rows)["passed"]
    for k in VERSIONS[:3]:
        reads.rows[k, "rebuilt"]["detail"] = compact(dict(length2=0, error2=1))
    for k in VERSIONS[3:6]:
        reads.rows[k, "rebuilt"]["mass"] = 0.251
    r = retention.step_b(rows)
    assert r["kept"] == r["close"] == 9 and r["undefined"] == 3 and r["passed"]
    reads.rows[VERSIONS[6], "rebuilt"]["mass"] = 0.26
    r = retention.step_b(rows)
    assert r["close"] == 8 and not r["passed"]
    reads.rows[VERSIONS[6], "rebuilt"].update(mass=0.25, detail=compact(dict(length2=2, error2=1.01)))
    r = retention.step_b(rows)
    assert r["close"] == 9 and r["kept"] == 8 and not r["passed"]
    reads.rows[(VERSIONS[6][0], "clinical"), "rebuilt"]["mass"] = 0.95
    assert retention.step_b(rows)["close"] == 6


@dataclass(frozen=True)
class Coordinate:
    value: float

    def float(self) -> Coordinate:
        return self

    def double(self) -> Coordinate:
        return self

    def __sub__(self, other: Coordinate) -> Coordinate:
        return Coordinate(self.value-other.value)

    def square(self) -> Coordinate:
        return Coordinate(self.value**2)

    def sum(self) -> Coordinate:
        return self

    def item(self) -> float:
        return self.value


def test_shared_offset_cancels_in_the_difference_and_reversals_can_score_below_zero() -> None:
    k = VERSIONS[0]
    ref = k[0], "clinical"
    original = {ref: Coordinate(4), k: Coordinate(2)}
    shifted = {ref: Coordinate(14), k: Coordinate(12)}
    assert retention.retained(**rebuild.squared_differences(k, original, shifted)) == 1
    reverse = {ref: Coordinate(2), k: Coordinate(4)}
    assert retention.retained(**rebuild.squared_differences(k, original, reverse)) == -3
    assert retention.retained(0, 0) is None
    with pytest.raises(ValueError):
        retention.retained(-1, 0)
    fit = [dict(case="x", distances="[]", sse=4), dict(case="y", distances="[4]", sse=4)]
    assert scope.fraction_explained(fit, ("x", "y")) == -3
    assert scope.fraction_explained(fit, ("x",)) is None


def test_conditional_indices_are_selected_by_signed_mean_and_need_few_control_matches() -> None:
    assert retention.select([-101.0, 2.0, 2.0, 4.5, 1.0, 0.0, 0.0]) == [3, 1, 2, 4, 5]
    entries = [dict(index=i, train=1, test=[1]*9+[0]*3, controls=[1]*2+[0]*6) for i in range(5)]
    entries[1]["test"][0] = -1
    entries[2]["controls"][3] = 1
    entries[3]["train"] = 0
    entries[4].update(train=-1, test=[-1]*9+[0]*3)
    assert [r["consistent"] for r in retention.step_c(entries)] == [True, False, False, False, True]
    with pytest.raises(ValueError):
        retention.step_c(entries[:-1])


@pytest.mark.parametrize(("fail", "n"), [("A", 84), ("B", 100), ("none", 100)])
def test_worker_stops_before_the_next_unauthorized_step(
        monkeypatch: pytest.MonkeyPatch, fail: str, n: int) -> None:
    trace: list[str] = []

    def capture(model: Any, text: str, key: Key, layer: int) -> Any:
        assert layer == 20
        return SimpleNamespace(key=key, vector=Coordinate(4 if key[1] == "clinical" else 2))

    def decode(x: Coordinate) -> tuple[Coordinate, Row]:
        return Coordinate(x.value + 1), dict(active=20, cosine=0.9, sse=1)

    def batch(model: Any, prompt: Any, changes: dict, ids: list, checks: list | None, *,
              discarded: list) -> list[Row]:
        c, a = prompt.key
        first = a == "clinical"
        values = dict(base=0.75 if first else 0.25, clean=0.5, corrupt=0.375,
                      same=0.49 if fail == "A" else 0.5, rebuilt=0.625 if first else 0.33 if fail == "B" else 0.25)
        if "same" in changes:
            assert [x.value for x in changes.values()] == [5, 5, 3]
        if "rebuilt" in changes:
            trace.append("B")
        if checks is not None:
            for v in ("rebuilt",) if "rebuilt" in changes else ("same", "corrupt"):
                checks.append(dict(prompt=list(prompt.key), variant=v, error=0.0))
        return [dict(case=c, arm=a, layer=20, position=12, self_error=0, variant=v, mass=values[v],
                     starts=compact([values[v], 0, 0, 0]), leader_id=1, in_group=1, tie=0, leader="X", detail="{}")
                for v in ["base", *changes]]

    def conditional(*args: Any) -> list[Row]:
        trace.append("C")
        return [dict(index=i, train=1, test=[1]*9+[0]*3, controls=[1]*2+[0]*6) for i in range(5)]

    monkeypatch.setattr(rebuild.dictionary, "fetch", lambda *args, **kw: SimpleNamespace(rebuild=decode))
    monkeypatch.setattr(rebuild.predict, "capture", capture)
    monkeypatch.setattr(rebuild.predict, "stamp", lambda v: "0"*64)
    monkeypatch.setattr(rebuild.predict, "batch", batch)
    monkeypatch.setattr(rebuild, "signs", conditional)
    stats = dict(run="1", checks=[], token_ids=[1, 2, 3, 4], file=rebuild.release.FILENAME,
                 dictionary=rebuild.dictionary.REPOSITORY, **rebuild.PIN)
    rows = [dict(r, run="1") for r in rebuild.measure(None, stats["token_ids"], stats)]
    assert len(rows) == n
    assert trace.count("B") == (0 if fail == "A" else 16)
    assert trace.count("C") == int(fail == "none")
    rebuild.validate(rows, stats)
    assert retention.result(rows, stats)["passed"] == (fail == "none")
    with pytest.raises(ValueError):
        rebuild.validate(rows, dict(stats, dictionary_sha256="wrong"))
    with pytest.raises(ValueError):
        rebuild.validate(rows[:-1], stats)
    if fail != "none":
        with pytest.raises(ValueError, match="sign"):
            rebuild.validate(rows, dict(stats, entries=[]))
