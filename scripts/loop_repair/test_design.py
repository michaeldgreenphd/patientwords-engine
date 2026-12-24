"""Exploratory state-routing and integrated copy tests on plain arrays. No model loaded."""

import sys
from contextlib import nullcontext
from types import SimpleNamespace

import numpy as np
import pytest

from .design import cases_facts, design, grid, settings
from .transfer import random_checks, trace


def synthetic() -> dict:
    return {"f": dict(ids=[[1, 2, 3], [4, 5], [6, 7, 8, 9], [1, 2, 3, 4]], phrase=[[-3, -2], [-1], [-4], [-3]])}


def test_fact_controls_and_grid() -> None:
    facts = cases_facts()
    assert len(facts) == 12
    for case in facts.values():
        assert len(set(case["prompts"])) == 4
        assert all(s[a:b] and b < len(s) for s, (a, b) in zip(case["prompts"], case["spans"], strict=True))
    assert len(settings("facts")) == 4*7*2
    middle = settings("middle", 17)
    assert len(set(middle)) == len(middle) == (7*3+3)*2*2
    assert len(settings("bank")) == 3*2*2
    assert not grid([6], ["active"], ["phrase"], ["reverse"])
    with pytest.raises(ValueError):
        design(synthetic(), [("f", "message.8.1.last.forward")])
    with pytest.raises(ValueError):
        design(synthetic(), [("f", "active.6.3.last.reverse")])


def test_row_routing() -> None:
    spec = design(synthetic(), [("f", "both.11.13.phrase.forward"), ("f", "active.11.2.last.reverse")])
    assert len(spec["labels"]) == 14
    assert set(spec["sites"]) == {(name, 11, p) for p in (1, 3) for name in ("blocks", "active")} | {("active", 11, 2)}
    assert spec["sites"]["active", 11, 1] == [[4, 5, 6, 7], [-1]*4, [0, 1, 2, 3], [-2, -1, -4, -3],
                                                 [0], [4], [8], [-1]]
    assert spec["sites"]["active", 11, 2][2] == [1, 0, 2, 3]
    assert spec["compare"] == list(range(4)) + [1]*5 + [0]*5
    assert sorted(spec["permutation"]) == list(range(2304))


def test_matching_across_the_boundary_and_at_final_layer() -> None:
    from .design import writers
    for read in settings("bank"):
        group = design(synthetic(), [("f", s) for s in (read, *writers(read))])
        assert group["identities"] == [list(range(4, 9)), list(range(9, 14))]
        assert group["compare"][4:9] == group["compare"][9:14]
    for direction, roles in (("forward", [0, 1, 2, 3]), ("reverse", [1, 0, 2, 3])):
        group = design(synthetic(), [("f", "both.23.0.last."+direction)])
        assert group["identities"] == [[4, 5, 6, 7], roles]


class Array(np.ndarray):
    def clone(self) -> "Array":
        return self.copy()

    def float(self) -> "Array":
        return self

    def to(self, tensor: "Array") -> "Array":
        return self.astype(tensor.dtype)

    def flatten(self, start_dim: int = 0) -> "Array":
        return self.reshape(*self.shape[:start_dim], -1)

    def norm(self, dim: int) -> "Array":
        return np.linalg.norm(self, axis=dim).view(Array)

    def abs(self) -> "Array":
        return abs(self)

    def amax(self, dim: tuple) -> "Array":
        return self.max(axis=dim)

    def save(self) -> "Array":
        return self

    def log_softmax(self, dim: int) -> "Array":
        return self - np.logaddexp.reduce(self, axis=dim, keepdims=True)


class Iter:
    def __getitem__(self, arg: list | slice) -> list:
        return list(range(arg.stop)) if isinstance(arg, slice) else arg


def test_transfer_in_place_on_arrays(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "nnsight", SimpleNamespace(save=lambda x: x))
    # Four fixed source rows plus five copies of the second. A layer stub
    # repeats its arrays, so address a single pass only in this unit test.
    gen = np.random.default_rng(923)
    active = gen.normal(size=(4, 4, 2304))[[0, 1, 2, 3, 1, 1, 1, 1, 1]].view(Array)
    old = active.copy()
    blocks = np.stack((old, -old), 2).view(Array)
    msg = np.stack((old, old, old, old), 2).view(Array)
    layer = SimpleNamespace(inputs=((None, blocks, msg), {}), output=active)
    llm = SimpleNamespace(layers={11: layer}, message_input=None)
    tracer = SimpleNamespace(iter=Iter(), result=old)
    fake = SimpleNamespace(generate=lambda *args, **kwargs: nullcontext(tracer), model=SimpleNamespace(language_model=llm),
                           output=SimpleNamespace(logits=old[:, -1:, :12]))
    layout = design(synthetic(), [("f", "both.11.1.phrase.forward")])
    *_, sizes = trace(fake, layout, [0, 1])
    assert random_checks(sizes)["max_relative"] < 1e-12
    np.testing.assert_array_equal(active[:4], old[:4])
    np.testing.assert_array_equal(active[5], old[1])
    np.testing.assert_array_equal(active[:, :-1], old[:, :-1])
    np.testing.assert_array_equal(blocks[4, -1], blocks[0, -2])
    np.testing.assert_array_equal(active[4, -1], old[0, -2])
    np.testing.assert_array_equal(active[6, -1], old[2, -4])
    np.testing.assert_array_equal(active[7, -1], old[3, -3])
    assert not np.allclose(active[8, -1], active[4, -1])


def test_predeclared_calibration() -> None:
    from . import encode
    from .calibration import priority
    from .sweep import FACTS, facts

    plan = facts()
    assert FACTS.read_bytes() == encode(plan)
    pairs = [s for v in plan["groups"].values() for s in v["tasks"]]
    assert len(pairs) == len(set(pairs)) == 12*56
    all_three = dict(hits=7, passes="123", layer=8, position="phrase")
    one = dict(hits=7, passes="3", layer=11, position="last")
    assert priority(one) < priority(all_three)
    assert priority(dict(all_three, hits=8)) < priority(one)


def test_extension_does_not_repeat_the_primary_grid() -> None:
    from .carriers import extra
    from .sweep import facts

    core = facts()
    plan = extra()
    assert core["cases"] == plan["cases"]
    assert not set(core["groups"]) & set(plan["groups"])
    done = {(k, s) for g in core["groups"].values() for k, s in g["tasks"]}
    seen = set()
    for group in plan["groups"].values():
        assert len({s.startswith("bank.") for k, s in group["tasks"]}) == 1
        for k, s in group["tasks"]:
            assert (k, s) not in done | seen and s.endswith(".forward")
            seen.add((k, s))
    assert len(seen) == 12 * 2 * (3 + 4 * (7 + 7 + 3) + 2 * 3)


def test_monitoring_keeps_donor_positions_when_direction_reverses(monkeypatch) -> None:
    from .transfer import CHECKPOINTS, routes

    monkeypatch.setitem(sys.modules, "nnsight", SimpleNamespace(save=lambda x: x))
    layout = design(synthetic(), [("f", "bank.6.2.phrase.forward"), ("f", "bank.6.3.phrase.reverse")], track=True)
    target, columns, base, source, positions = layout["monitor"]
    assert target == [r for r in range(4, 14) for _ in range(2)]
    assert base == [1]*10 + [0]*10 and source == [0]*10 + [1]*10
    assert columns == [-1]*10 + [-2, -1]*5 and positions == [-2, -1]*5 + [-1]*10
    gen = np.random.default_rng(923)
    active = gen.normal(size=(4, 4, 2304))[[0, 1, 2, 3] + [1]*5 + [0]*5].view(Array)
    stored = active.copy()
    blocks = active[:, :, None, :].copy()
    layers = {i: SimpleNamespace(output=active.copy()) for i in (5, 11, 17, 23)}
    llm = SimpleNamespace(layers=layers, message_input=SimpleNamespace(inputs=((blocks, stored, 0), {})))
    tracer = SimpleNamespace(iter=Iter(), result=active.copy())
    fake = SimpleNamespace(generate=lambda *args, **kwargs: nullcontext(tracer), model=SimpleNamespace(language_model=llm),
                           output=SimpleNamespace(logits=active[:, -1:, :12]))
    *_, records, sizes = trace(fake, layout, [0, 1])
    assert random_checks(sizes)["changes"] == 4
    checked = routes(layout, records)
    assert len(checked) == 10 and len(checked[4]) == len(CHECKPOINTS)
    assert all(p[1] == 0 for series in checked.values() for pair in series for p in pair)
    np.testing.assert_array_equal(blocks[4, -1, 0], active[0, -2])
    np.testing.assert_array_equal(stored[9, -2], active[1, -1])
    with pytest.raises(ValueError):
        routes(layout, records[:-1])
