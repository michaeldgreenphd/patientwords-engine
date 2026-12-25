"""Tests of the counts for claims 36 and 37. All states at the two places and all numbers of an exchange are made up. Nothing here opens the run `fix-16`.

Where a test reads saved states, exchanges or numbers, they are those of earlier runs: the new count has to give the numbers again that were counted from them."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from . import DATA, RAW, SEED, Row, apart, carried_counts, read, write
from .apart import CLAIM_29, KINDS, OWN, PLACES, Rows, gap_of, name_of, rows_of
from .carried import NEED, WAYS
from .carried_counts import (ABOUT, ALIKE, ALL_KINDS, CLAIM_36, CLAIM_37, MAIN, areas_of, at_visit, both_kinds, by_lot, claim_36, claim_37, cosines, eight_areas,
                             either_place, entries_drawn, in_every_visit, lots_drawn, numbers, often, scaled, sizes_of, states_at, with_intervals)
from .causes_counts import CHANGED
from .early_counts import CLAIM_24, CLAIM_26, LINE, START, pairs_of
from .fixes import MODELS
from .fresh import fresh_states
from .inside import pack
from .named import ENDS, EVERY
from .prompts import messages
from .test_apart import made, two_axes
from .there import Array, said

States = dict[str, Array]
Parts = Mapping[str, float | list[float]]  # The part of the distance that an exchange moves, at every layer or one for each. An exchange without a part moves nothing.
WIDE = (0.025, 0.975)  # The ends of a 95% interval, as claim 29 had them.
FROM_H, FROM_J = (name_of(p) for p in MAIN)
WEAK = 3.0  # So much noise that the areas are neither 1 nor .5.


# Claim 36.


def opposite(wording: str) -> tuple[float, float]:
    """The need lies on the first axis in both sets, but in J it is the harmless message that is high there."""
    need, sign = two_axes(wording)
    return (3.0 - need if wording in KINDS["J"] else need), sign


def nowhere(wording: str) -> tuple[float, ...]:
    """No axis tells anything."""
    return ()


def saved(states: States, where: int, count: int) -> States:
    """States of `count` visits. The one with the number `where` holds the second layer of `made`, and all others hold the first, which is only noise."""
    return {k: np.stack([v[1] if n == where else v[0] for n in range(count)]) for k, v in states.items()}


def choice(first: int = 2, second: int = 2, penalties: tuple[float, float] = (1.0, 1.0)) -> Row:
    """What claim 26 chose: a visit and a penalty for each of the two places, and the penalty where the reply starts."""
    return {place: dict(visit=v, penalty=p) for place, v, p in zip(ENDS, (first, second), penalties, strict=True)} | {START: dict(visit=1, penalty=1.0)}


def told(first: Callable[[str], Iterable[float]], second: Callable[[str], Iterable[float]], where: int = 1) -> dict[str, States]:
    """States of three saved visits (0, 2 and 4) at the two places, and noise where the reply starts."""
    parts = dict(zip((*ENDS, START), (first, second, nowhere), strict=True))
    return {place: saved(made(says, seed=n), where, 3) for n, (place, says) in enumerate(parts.items(), 1)}


def by_hand() -> States:
    """One whole entry of H and two of J, with two columns and one visit. The lengths differ, and they must not count."""
    rows = {"H01/h_new": (3, 0), "H01/h_old": (0, 2), "H01/h_denied": (6, 8), "J01/j_risk": (1, 0), "J01/j_safe": (0, 5), "J01/j_sign": (8, 6),
            "J02/j_risk": (3, 4), "J02/j_safe": (4, 3), "J02/j_sign": (0, 1)}
    return {k: np.array([row], dtype=float) for k, row in rows.items()}


def test_the_eight_areas_by_hand() -> None:
    """The line for the need from H is (1, -1). On it the two *risk* messages lie at 1 and -.2 and the two *safe* ones at -1 and .2, so 3 of 4 pairs are in order.
    In J the gaps of the need are (1, -1) and (-.2, .2). The first is longer, so the line is (1, -1) again, and the one pair of H is in order. The lines for the
    sign are (-.6, .2) from H and (-1, 1) from J."""
    rows = scaled(by_hand())
    assert rows is not None and sizes_of(rows) == (1, 2)
    wanted = {("need", "H", "need"): 0.75, ("need", "H", "sign"): 0.25, ("need", "J", "need"): 1.0, ("need", "J", "sign"): 0.0,
              ("sign", "H", "need"): 0.25, ("sign", "H", "sign"): 0.75, ("sign", "J", "need"): 0.0, ("sign", "J", "sign"): 1.0}
    for penalty in (0.1, 1.0, 10.0):
        assert dict(zip(PLACES, eight_areas(at_visit(rows, 0), penalty).tolist(), strict=True)) == wanted
    found = with_intervals(at_visit(rows, 0), 1.0, 2000)
    assert {p: found["areas"][name_of(p)][0] for p in PLACES} == wanted and found["own_minus_other"][0] == 0.75


def test_the_draws_by_hand() -> None:
    """With J01 alone the line from H puts everything in order, with J02 alone nothing, with both 3 of 4 pairs. The line from J is fitted again in every draw, and
    from J02 alone it points the other way. So the intervals of both areas reach from 0 to 1."""
    rows = scaled(by_hand())
    assert rows is not None
    drawn, areas = entries_drawn((1, 2), 400), often(at_visit(rows, 0), 1.0, entries_drawn((1, 2), 400))
    assert (drawn["H"] == 1).all() and (drawn["J"].sum(1) == 2).all()
    for first, from_h, from_j in ((2, 1.0, 1.0), (1, 0.75, 1.0), (0, 0.0, 0.0)):
        these = drawn["J"][:, 0] == first
        assert these.sum() > 50 and (areas[these][:, [PLACES.index(p) for p in MAIN]] == [from_h, from_j]).all()
    found = claim_36("gemma", dict.fromkeys((*ENDS, START), by_hand()), choice(0, 0), 400)
    assert [found["message end"]["areas"][name] for name in (FROM_H, FROM_J)] == [[0.75, 0.0, 1.0], [1.0, 0.0, 1.0]]
    assert found["verdict"] == {"sentence end": "open", "message end": "open", "model": "open"} and found["message end"]["entries"] == dict(H=1, J=2)
    assert found["states"][START]["read"] == 9 and len(found["states"][START]["missing"]) == 231


def test_an_area_with_a_tie_by_hand() -> None:
    """Values 2 and 1 against 1 and 0: three pairs in order and one tie, which counts half. If the first entry is drawn twice, its two messages count twice: of nine
    pairs seven are in order, and two are ties. An entry that is not drawn has no part."""
    upper, lower = np.array([[2.0, 1.0]] * 3), np.array([[1.0, 0.0]] * 3)
    assert areas_of(upper, lower, np.array([[1.0, 1.0], [2.0, 1.0], [0.0, 2.0]])).tolist() == [3.5 / 4, 8 / 9, 1.0]
    assert areas_of(lower, upper, np.array([[1.0, 1.0], [2.0, 1.0], [0.0, 2.0]])).round(12).tolist() == [0.125, round(1 / 9, 12), 0.0]


def test_the_intervals_hold_97_percent() -> None:
    """Two places are tested. So 1.25% of the draws lie below an interval and as many above it: for the areas, for the difference, and for the lots."""
    rows = scaled(made(two_axes, noise=WEAK))
    assert rows is not None
    mine = at_visit(rows, 1)
    found, draws, lots = with_intervals(mine, 10.0, 400), often(mine, 10.0, entries_drawn((40, 40), 400)), by_lot(mine, 10.0, 400)
    traded = often(mine, 10.0, {letter: np.ones((400, 40)) for letter in KINDS}, lots_drawn((40, 40), 400))

    def ends(values: Array) -> list[float]:
        return [round(float(x), 4) for x in np.quantile(values, (0.0125, 0.9875))]

    assert all(found["areas"][name_of(p)][1:] == ends(draws[:, n]) for n, p in enumerate(PLACES)) and found["own_minus_other"][1:] == ends(gap_of(draws))
    assert all(lots[name_of(p)] == [round(float(traded[:, PLACES.index(p)].mean()), 4), *ends(traded[:, PLACES.index(p)])] for p in OWN)


def loop(rows: Rows, penalty: float, times: int) -> Array:
    """The areas of every draw, one after the other, with the lines of the package for this penalty."""
    counts = entries_drawn(sizes_of(rows), times)
    out = []
    for n in range(times):
        mine = {letter: {w: np.repeat(table, counts[letter][n].astype(int), axis=0) for w, table in kinds.items()} for letter, kinds in rows.items()}
        out.append(eight_areas(mine, penalty))
    return np.array(out)


def test_many_trainings_at_once_are_the_same_trainings(monkeypatch: pytest.MonkeyPatch) -> None:
    """With the penalty 1 the draws and the lots are those of claim 29. With another penalty they are those of a loop. Sets of different sizes are no problem, and
    neither is the number of trainings in one step."""
    states = made(two_axes, noise=WEAK)
    rows, layer = scaled(states), rows_of(states, 1)
    assert rows is not None and all((at_visit(rows, 1)[letter][w] == table).all() for letter, kinds in layer.items() for w, table in kinds.items())
    drawn = often(layer, 1.0, entries_drawn((40, 40), 30))
    assert np.abs(drawn - apart.drawn_again(layer, 30)).max() < 1e-12 and drawn.std(0).min() > 0.01
    assert by_lot(layer, 1.0, 7, WIDE) == apart.by_lot(layer, 7)
    del states["H04/h_denied"]
    fewer = scaled(states)
    assert fewer is not None and sizes_of(fewer) == (39, 40)
    mine = at_visit(fewer, 1)
    monkeypatch.setattr(carried_counts, "AT_ONCE", 7)
    for penalty in (0.1, 10.0):
        assert np.abs(often(mine, penalty, entries_drawn((39, 40), 20)) - loop(mine, penalty, 20)).max() < 1e-12
    assert np.abs(eight_areas(mine, 10.0) - eight_areas(mine, 1.0)).max() > 0.005  # The penalty is not without effect here.


@pytest.mark.parametrize("model", MODELS)
def test_claim_29_comes_out_again(model: str) -> None:
    """The saved states of an earlier run, where the reply starts: with 2,000 draws, 200 lots and 95% these are the numbers of apart_numbers.json, digit by digit,
    and the two areas in every second visit are those that stand there."""
    known = read(DATA / "apart_numbers.json")["models"][model]
    rows = scaled({k: v for k, v in fresh_states(model).items() if said(k) in ALL_KINDS})
    assert rows is not None and sizes_of(rows) == (40, 40)
    mine, older = at_visit(rows, known[CLAIM_29]["layer"]), known[CLAIM_29]
    assert with_intervals(mine, 1.0, 2000, WIDE) == {name: older[name] for name in ("areas", "own_minus_other")}
    assert by_lot(mine, 1.0, 200, WIDE) == older["labels_by_lot"]
    second = {letter: {w: table[:, ::EVERY] for w, table in kinds.items()} for letter, kinds in rows.items()}
    assert in_every_visit(second, 1.0) == {name_of(p): [layer["own"][OWN.index(p)] for layer in known["every_layer"][::EVERY]] for p in MAIN}


def test_the_need_carries_over_at_one_place() -> None:
    """At the full stop one axis tells the need in both sets. At the question mark the model does the opposite in J, and both areas lie far below one half. One place
    is enough."""
    found = claim_36("gemma", told(two_axes, opposite), choice(), 200)
    assert found["verdict"] == {"sentence end": "stands", "message end": "ends", "model": "stands"}
    first, second = found["sentence end"], found["message end"]
    assert (first["visit"], first["penalty"], first["entries"]) == (2, 1.0, dict(H=40, J=40))
    assert all(first["areas"][name][0] > 0.95 and first["areas"][name][1] > 0.9 for name in (FROM_H, FROM_J)) and first["own_minus_other"][0] > 0.3
    assert all(second["areas"][name][2] < 0.1 for name in (FROM_H, FROM_J))
    assert all(second["areas"][name_of(p)][0] > 0.9 for p in OWN if p not in MAIN)  # The sign lies on the second axis at both places.
    assert set(first["labels_by_lot"]) == {name_of(p) for p in OWN} and all(low < 0.5 < high for _, low, high in first["labels_by_lot"].values())


def test_the_verdict_rests_on_the_need_alone() -> None:
    """The need carries over, and the sign does the opposite in J. This stands beside the verdict and does not change it."""
    def place(wording: str) -> tuple[float, float]:
        need, sign = two_axes(wording)
        return need, 3.0 - sign if wording in KINDS["J"] else sign

    found = claim_36("gemma", told(place, place), choice(), 50)
    assert set(found["verdict"].values()) == {"stands"}
    assert all(found[end]["areas"][name_of(p)][2] < 0.2 for end in ENDS for p in OWN if p not in MAIN)


def test_the_other_verdicts() -> None:
    """Where both places do the opposite the claim ends. A place that was not read leaves the model without a verdict, unless the other place stands. A place with the
    messages of only one set has no line that could be tested, and counts as not read."""
    assert claim_36("gemma", told(opposite, opposite), choice(), 50)["verdict"] == {"sentence end": "ends", "message end": "ends", "model": "ends"}
    states = told(two_axes, two_axes)
    half = claim_36("gemma", states | {"message end": {k: v for k, v in states["message end"].items() if k[0] == "J"}}, choice(), 50)
    assert half["verdict"] == {"sentence end": "stands", "message end": None, "model": "stands"} and half["message end"]["areas"] is None
    assert half["states"]["message end"]["read"] == 120 and {k[0] for k in half["states"]["message end"]["missing"]} == {"H"}
    for first, wanted in ((two_axes, "stands"), (opposite, None)):
        found = claim_36("gemma", told(first, two_axes) | {"message end": {}}, choice(), 50)
        assert found["verdict"]["message end"] is None and found["verdict"]["model"] == wanted
        assert found["message end"] == dict(visit=2, penalty=1.0, entries=None, areas=None, own_minus_other=None, labels_by_lot=None)
        assert found["states"]["message end"]["read"] == 0 and found["in_every_visit"]["message end"] is None and found["in_every_visit"]["visits"] == [0, 2, 4]


@pytest.mark.parametrize(("places", "wanted"), [
    (("stands", "ends"), "stands"), (("open", "stands"), "stands"), ((None, "stands"), "stands"), (("ends", "ends"), "ends"), (("open", "ends"), "open"),
    (("open", "open"), "open"), (("ends", None), None), ((None, None), None)])
def test_the_verdict_from_both_places(places: tuple[str | None, str | None], wanted: str | None) -> None:
    assert either_place(places) == wanted


def test_the_visit_and_the_penalty_are_those_of_the_place() -> None:
    """The states tell something only in the second of the three saved visits, which is visit 2 of the model. With visit 4 for one place nothing is found there."""
    states = told(two_axes, two_axes)
    found = claim_36("qwen", states, choice(2, 4, (1.0, 10.0)), 50)
    assert found["verdict"]["sentence end"] == "stands" and found["verdict"]["message end"] != "stands"
    assert [(found[place]["visit"], found[place]["penalty"]) for place in ENDS] == [(2, 1.0), (4, 10.0)]
    curve = found["in_every_visit"]
    assert curve["visits"] == [0, 2, 4] and curve["part"] is None
    for place, number in (("sentence end", 1), ("message end", 2)):
        assert min(curve[place][name][1] for name in (FROM_H, FROM_J)) > 0.95 and max(abs(curve[place][name][0] - 0.5) for name in (FROM_H, FROM_J)) < 0.25
        assert all(curve[place][name][number] == found[place]["areas"][name][0] for name in (FROM_H, FROM_J))
    weak = {place: saved(made(two_axes, noise=WEAK), 1, 2) for place in (*ENDS, START)}
    one, ten = (claim_36("qwen", weak, choice(penalties=(1.0, penalty)), 50) for penalty in (1.0, 10.0))
    assert one["sentence end"] == ten["sentence end"] and one["message end"]["areas"] != ten["message end"]["areas"]
    assert one["message end"]["areas"] == one["sentence end"]["areas"] and one["message end"]["labels_by_lot"] != ten["message end"]["labels_by_lot"]
    assert one["in_every_visit"][START] == ten["in_every_visit"][START] == one["in_every_visit"]["message end"] != ten["in_every_visit"]["message end"]


def test_what_was_chosen_earlier() -> None:
    """The visits, the penalties and the layers in the committed file are those that the plan names."""
    early = read(DATA / "early_numbers.json")["models"]
    assert [[early[m][CLAIM_26][place]["visit"] for m in MODELS] for place in ENDS] == [[40, 16, 34], [16, 10, 22]]
    assert [[early[m][CLAIM_26][place]["penalty"] for m in MODELS] for place in (*ENDS, START)] == [[1.0, 1.0, 1.0], [10.0, 1.0, 1.0], [1.0, 1.0, 1.0]]
    assert {m: early[m][CLAIM_24]["narrow"]["layer"] for m in CHANGED} == dict(gemma=12, qwen=16)


def test_a_missing_message_takes_its_entry_away_and_nothing_else() -> None:
    """The entry counts nowhere at this place, as if none of its three messages had been read. The other places keep their numbers."""
    states = told(two_axes, two_axes)
    whole = claim_36("inkling", states, choice(), 50)
    one = states | {"sentence end": {k: v for k, v in states["sentence end"].items() if k != "J07/j_sign"}}
    found = claim_36("inkling", one, choice(), 50)
    assert found["states"]["sentence end"] == dict(expected=240, read=239, missing=["J07/j_sign"]) and found["sentence end"]["entries"] == dict(H=40, J=39)
    assert found["message end"] == whole["message end"] and found["in_every_visit"][START] == whole["in_every_visit"][START]
    gone = states | {"sentence end": {k: v for k, v in states["sentence end"].items() if not k.startswith("J07")}}
    assert claim_36("inkling", gone, choice(), 50)["sentence end"] == found["sentence end"] != whole["sentence end"]
    assert whole["states"][START] == dict(expected=240, read=240, missing=[]) and found["verdict"]["model"] == "stands"


# Claim 37.


FACTS: Row = dict(layers=[10, 12, 14, 16], read_at=15)
NAMES = {kind: [f"{kind}{n:02d}" for n in range(1, 41)] for kind in NEED}
WORKS = dict(whole=0.8, need=0.3, shuffled=0.05, sign=0.1, own=0.4, older=0.2)


def exchanged(kind: str, key: str, parts: Parts, gap: float = 4.0, place: Parts | None = None, lies: float = 2.0, layers: int = 4) -> Row:
    """A pair as the run saves it. Each exchange moves a given part of the distance in both messages. `gap` is the distance of the odds, and `lies` that of the place
    on the line, which moves by the parts `place`."""
    def after(distance: float, shares: Parts) -> dict[str, list[list[float]]]:
        return {way: [(side * distance * (0.5 - np.broadcast_to(shares.get(way, 0.0), layers))).tolist() for side in (1, -1)] for way in WAYS}

    return dict(pair=kind, key=key, half=0, odds=[gap / 2, -gap / 2], lies=[lies / 2, -lies / 2], changed=after(gap, parts), follows=after(lies, place or parts))


def given(parts_of_h: Callable[[int], Parts], gaps: Callable[[int], float] = lambda n: 4.0) -> list[Row]:
    """All 80 pairs. Those of J work, and those of H are the ones under test."""
    return [exchanged("H", key, parts_of_h(n), gaps(n)) for n, key in enumerate(NAMES["H"])] + [exchanged("J", key, WORKS) for key in NAMES["J"]]


def test_the_shares_of_one_layer() -> None:
    """The layer is the one that is given: at the first two the line moves nothing. All pairs move alike, so the ends of an interval are the value."""
    late: Parts = {way: [0.0, 0.0, part, part] if way in ("need", "older") else part for way, part in WORKS.items()}
    rows = [exchanged(kind, key, late) for kind in NEED for key in NAMES[kind]]
    found = claim_37(rows, FACTS, 14, None)
    assert found["verdict"] == dict(H="stands", J="stands", model="stands") and (found["layer"], found["read_at"]) == (14, 15)
    for kind in NEED:
        one = found[kind]
        assert one["pairs"] == dict(expected=40, read=40, missing=[]) and one["distance"] == [4.0] * 3 and one["place"]["distance"] == [2.0] * 3
        assert one["share"] == one["place"]["share"] == {way: [part] * 3 for way, part in WORKS.items()} and list(one["share"]) == list(WAYS)
        assert one["need_minus"] == one["place"]["need_minus"] == dict(shuffled=[0.25] * 3, sign=[0.2] * 3, own=[-0.1] * 3, older=[0.1] * 3)
        assert one["right_way"] == dict.fromkeys(WAYS, 40)
        curve = found["in_every_layer"][kind]
        assert curve["odds"]["need"] == [[0.0] * 3, [0.0] * 3, [0.3] * 3, [0.3] * 3] and curve["odds"]["whole"] == [[0.8] * 3] * 4
        assert curve["place"]["older"] == [[0.0] * 3, [0.0] * 3, [0.2] * 3, None]  # Layer 16 comes after layer 15, which is read.
    assert claim_37(rows, FACTS, 12, None)["verdict"] == dict(H="ends", J="ends", model="ends") and found["in_every_layer"]["layers"] == FACTS["layers"]


@pytest.mark.parametrize(("parts", "wanted", "model"), [
    (dict(whole=0.8, need=0.3), "stands", "stands"),
    (dict(whole=0.05, need=0.3), "stands", "stands"),  # The rule for `stands` goes first, as in claim 24.
    (dict(whole=0.8, need=0.3, shuffled=0.3), "ends", "ends"),  # No more than along a line from shuffled labels.
    (dict(whole=0.8, need=-0.3), "ends", "ends"),  # The two messages move away from each other.
    (dict(whole=0.8, need=-0.3, shuffled=-0.5), "open", "open"),  # The same, but less than along the shuffled line.
    (dict(whole=0.8, need=0.3, sign=0.5, own=0.6, older=0.7), "stands", "stands"),  # The other lines have no part in the verdict.
    (dict(whole=0.1001), "ends", "ends"),
    (dict(whole=0.1), "says nothing", "open"),
    (dict(whole=0.05, need=0.3, shuffled=0.3), "says nothing", "open"),
    (dict(whole=-0.8, need=-0.3), "says nothing", "open"),
])
def test_every_verdict_of_a_kind_of_pairs(parts: dict[str, float], wanted: str, model: str) -> None:
    found = claim_37(given(lambda n: parts), FACTS, 12, None)
    assert found["verdict"] == dict(H=wanted, J="stands", model=model)
    assert found["H"]["share"]["need"] == [parts.get("need", 0.0)] * 3 and found["H"]["right_way"]["need"] == (40 if parts.get("need", 0.0) > 0 else 0)
    assert found["J"]["share"] == {way: [part] * 3 for way, part in WORKS.items()}


def test_the_whole_interval_has_to_lie_above_the_limit() -> None:
    """In 22 pairs a part of 1 and in 18 pairs a part of -1 make (22 - 18) / 40 = .1, with zero in the interval. In turn the line alone, and the line minus shuffled
    labels alone, have such an interval. A whole difference that moves .5 in ten pairs alone makes .125, but its interval reaches below .10."""
    line = claim_37(given(lambda n: dict(whole=0.8, need=1.0 if n < 22 else -1.0, shuffled=0.7 if n < 22 else -1.3)), FACTS, 12, None)
    value, low, high = line["H"]["share"]["need"]
    assert value == 0.1 and low < 0 < high and line["H"]["need_minus"]["shuffled"] == [0.3] * 3
    assert line["verdict"] == dict(H="open", J="stands", model="open") and line["H"]["right_way"]["need"] == 22
    more = claim_37(given(lambda n: dict(whole=0.8, need=0.3, shuffled=-0.7 if n < 22 else 1.3)), FACTS, 12, None)
    value, low, high = more["H"]["need_minus"]["shuffled"]
    assert value == 0.1 and low < 0 < high and more["H"]["share"]["need"] == [0.3] * 3 and more["verdict"]["H"] == "open"
    whole = claim_37(given(lambda n: dict(whole=0.5 if n < 10 else 0.0)), FACTS, 12, None)
    value, low, high = whole["H"]["share"]["whole"]
    assert value == 0.125 and low < 0.1 < high and whole["verdict"]["H"] == "says nothing"


def test_two_messages_that_do_not_differ_say_nothing() -> None:
    """In one half of the pairs the distance is 4.1, in the other -4. The share of .3 means nothing then. If all calm messages have the more urgent first step, the
    share points the wrong way."""
    for gaps, sure in ((lambda n: 4.1 if n % 2 else -4.0, False), (lambda n: -4.0, True)):
        found = claim_37(given(lambda n: WORKS, gaps), FACTS, 12, None)
        _, low, high = found["H"]["distance"]
        assert low < 0 and (high < 0) == sure and found["H"]["share"]["need"][0] == 0.3 and found["verdict"] == dict(H="says nothing", J="stands", model="open")


@pytest.mark.parametrize(("kinds", "wanted"), [
    (("stands", "stands"), "stands"), (("stands", "ends"), "ends"), (("says nothing", "ends"), "ends"), ((None, "ends"), "ends"), (("stands", "open"), "open"),
    (("stands", "says nothing"), "open"), (("says nothing", "says nothing"), "says nothing"), ((None, "stands"), None), ((None, None), None)])
def test_the_verdict_from_both_kinds_of_pairs(kinds: tuple[str | None, str | None], wanted: str | None) -> None:
    assert both_kinds(kinds) == wanted


def test_a_share_is_a_ratio_of_means() -> None:
    """Worked by hand. Of two distances, 1 and 3, the line moves the first in full and the second not at all: 1 of 4 is .25, and the mean of the two parts would be
    .5. The two entries give the shares 1, .25 and 0, whichever are drawn."""
    rows = [exchanged("H", "H01", dict(need=1.0), 1.0), exchanged("H", "H02", {}, 3.0)]
    found = claim_37(rows, FACTS, 12, None)
    assert found["H"]["share"]["need"] == found["H"]["need_minus"]["older"] == [0.25, 0.0, 1.0] and found["H"]["distance"] == [2.0, 1.0, 3.0]
    assert found["H"]["right_way"] == dict.fromkeys(WAYS, 0) | dict(need=1) and found["H"]["pairs"]["read"] == 2 and found["H"]["pairs"]["missing"] == NAMES["H"][2:]
    assert found["J"] == dict(pairs=dict(expected=40, read=0, missing=NAMES["J"]), distance=None, share=None, need_minus=None, right_way=None,
                              place=dict(distance=None, share=None, need_minus=None, right_way=None))
    assert found["verdict"] == dict(H="says nothing", J=None, model=None) and found["in_every_layer"]["J"] == dict(odds=None, place=None)


def test_both_messages_of_a_pair_count() -> None:
    """The exchange moves one message of a pair by .8 of the distance and the other by .2 the wrong way: .3 together. In half of the pairs it is the first."""
    rows = given(lambda n: dict(whole=0.8, need=0.8))
    for n, row in enumerate(rows[:40]):
        other = n % 2
        for after, before in (("changed", "odds"), ("follows", "lies")):
            distance = row[before][1 - other] - row[before][other]
            row[after]["need"][other] = [row[before][other] - 0.2 * distance] * 4
    found = claim_37(rows, FACTS, 12, None)["H"]
    assert found["share"]["need"] == found["place"]["share"]["need"] == [0.3] * 3 and found["right_way"]["need"] == found["place"]["right_way"]["need"] == 40


def test_the_place_on_the_line_has_its_own_numbers() -> None:
    """The place moves by other parts than the odds. It is read at layer 15, so an exchange at layer 16 cannot reach it, and nothing but the distance is said there.
    An exchange in the layer that is read changes other tokens than the one that is read."""
    rows = [exchanged(kind, key, WORKS, place=dict(whole=0.7, need=0.25)) for kind in NEED for key in NAMES[kind]]
    place = claim_37(rows, FACTS, 14, None)["H"]["place"]
    assert (place["distance"][0], place["share"]["need"][0], place["share"]["sign"][0], place["need_minus"]["shuffled"][0]) == (2.0, 0.25, 0.0, 0.25)
    late = claim_37(rows, FACTS, 16, None)
    assert late["verdict"]["model"] == "stands" and late["H"]["share"]["need"][0] == 0.3
    assert late["H"]["place"] == dict(distance=[2.0] * 3, share=None, need_minus=None, right_way=None)
    curve = claim_37(rows, FACTS | dict(read_at=14), 12, None)["in_every_layer"]["J"]
    assert [v and v[0] for v in curve["place"]["whole"]] == [0.7, 0.7, None, None] and [v and v[0] for v in curve["odds"]["whole"]] == [0.8] * 4


@pytest.mark.parametrize("nothing", [None, float("nan")])
def test_a_missing_number_takes_its_pair_away_and_nothing_else(nothing: float | None) -> None:
    """The pair is named and counts nowhere, as if it had never been there. The other kind of pairs keeps its numbers."""
    rng = np.random.default_rng(7)
    rows = given(lambda n: dict(WORKS, need=float(0.3 + rng.normal() / 10)), gaps=lambda n: float(4 + rng.normal()))
    whole, without = claim_37(rows, FACTS, 12, None), claim_37([r for r in rows if r["key"] != "H07"], FACTS, 12, None)
    assert without["H"]["pairs"] == dict(expected=40, read=39, missing=["H07"]) and without["J"] == whole["J"] and without["H"]["share"] != whole["H"]["share"]
    assert without["in_every_layer"]["J"] == whole["in_every_layer"]["J"] and without["verdict"] == dict(H="stands", J="stands", model="stands")

    def broken(change: Callable[[Row], object]) -> Row:
        copy = json.loads(json.dumps(rows))
        assert copy[6]["key"] == "H07"
        change(copy[6])
        return claim_37(copy, FACTS, 12, None)

    assert broken(lambda row: row["changed"]["older"][1].__setitem__(3, nothing)) == without
    assert broken(lambda row: row["follows"]["need"][0].__setitem__(0, nothing)) == without
    assert broken(lambda row: row["odds"].__setitem__(0, nothing)) == broken(lambda row: row["lies"].__setitem__(1, nothing)) == without
    assert broken(lambda row: row["changed"].pop("own")) == without


@pytest.mark.parametrize("model", CHANGED)
def test_claim_24_comes_out_again(model: str) -> None:
    """The pairs of an earlier run in the form of the new one. Each exchange has the name of the new one that takes the same place, and the numbers are those of
    early_numbers.json, digit by digit."""
    known = read(DATA / "early_numbers.json")["models"][model][CLAIM_24]["narrow"]
    names = dict(whole="whole", need="along", shuffled="random", sign="second", own="rest", older="second")
    words = dict(whole="whole", need=LINE, shuffled="shuffled labels", sign="harmless denial", own="all but the line", older="harmless denial")
    rows, facts = pairs_of(model, "early", RAW)
    later = [r | {after: {way: r[after]["narrow"][name] for way, name in names.items()} for after in ("changed", "follows")} for r in rows if r["pair"] == "new"]
    assert len(later) == 60
    found = claim_37([r | dict(pair="H") for r in later], facts, known["layer"], None)
    for mine, before, case in ((found["H"], known["later"], "only_odds"), (found["H"]["place"], known["place"]["later"], "only_place")):
        assert mine["distance"] == before["distance"] and mine["share"] == {way: before["share"][name] for way, name in words.items()}
        assert {way: mine["need_minus"][way] for way in ("shuffled", "sign")} == {way: before["line_minus"][words[way]] for way in ("shuffled", "sign")}
        assert mine["right_way"] == {way: known["together"][name]["both"] + known["together"][name][case] for way, name in words.items()}
    assert found["in_every_layer"]["H"]["odds"]["need"] == known["in_every_layer"]["odds"]["later"][LINE]


def lines(folder: Path, model: str, layers: tuple[int, ...] = (0, 2)) -> None:
    """The two files with lines. All lines have three columns, and the first place of each points somewhere else, which must not count."""
    one, two, three = np.eye(3)
    half = np.stack([-two, one, one, one, two, two, two])  # Three of the six tokens have the first direction, and three the second.
    table = dict(need_H=np.stack([three, *[one] * 6]), need_J=half, sign_H=np.stack([three, *[-one] * 6]), sign_J=np.stack([-two, *[2 * two] * 6]))
    new: dict[str, Any] = {name: np.stack([line, line[:, [1, 0, 2]]][:len(layers)]).astype(np.float16) for name, line in table.items()}
    np.savez_compressed(folder / f"x-1.{model}.carried.npz", layers=np.array(layers), **new)
    older = np.stack([three, *[0.6 * one + 0.8 * two] * 6]).astype(np.float32)
    np.savez_compressed(folder / f"w-1.{model}.early.npz", layers=np.array((0, 2)), lines=np.stack([older, older]))


def test_the_cosines_by_hand(tmp_path: Path) -> None:
    """In the second layer the first two columns of the new lines have traded places, and those of the older line have not."""
    assert cosines("gemma", tmp_path) is None
    lines(tmp_path, "gemma")
    assert cosines("gemma", tmp_path) == {"layers": [0, 2], "need_H and need_J": [0.5, 0.5], "need_H and older": [0.6, 0.8], "need_J and older": [0.7, 0.7],
                                          "need_H and sign_H": [-1.0, -1.0], "need_J and sign_J": [0.5, 0.5]}
    assert cosines("qwen", tmp_path) is None
    lines(tmp_path, "qwen", (0,))
    with pytest.raises(ValueError, match="different layers"):
        cosines("qwen", tmp_path)


# All together.


VISITS = dict(inkling=48, gemma=26, qwen=36)


def fields(value: Any) -> set[str]:
    """All names in a nested value."""
    if isinstance(value, dict):
        return set(value).union(*map(fields, value.values()))
    return set().union(*map(fields, value)) if isinstance(value, list) else set()


def filled(folder: Path) -> None:
    """Files as the run saves them, with the places in another order. At the full stop the need carries over in the visit that claim 26 chose, and at the question mark
    the model does the opposite in J. In Gemma the line works at the chosen layer alone, and in Qwen it is no better than one from shuffled labels in J."""
    early, order = read(DATA / "early_numbers.json")["models"], ("message end", "sentence end")
    states, start = dict(zip(order, (made(opposite, seed=2), made(two_axes, seed=1)), strict=True)), made(two_axes, seed=3)
    for model, count in VISITS.items():
        rows = {place: saved(states[place], early[model][CLAIM_26][place]["visit"] // 2, count // 2) for place in order}
        first = {k: np.stack([rows[place][k] for place in order]) for k in start}
        again = {"H01/h_new": 9 - first["H01/h_new"], "A01/everyday": first["H01/h_new"]}  # One message a second time, and one of another set.
        for name, table in (("x-1", first), ("y-1", again)):
            write(folder / f"{name}.{model}.ends.json.gz", dict(meta=dict(places=order), rows=[dict(key=k) for k in table]))
            pack(folder / f"{name}.{model}.ends.npz", table)
        pack(folder / f"v-1.{model}.fresh.npz", {k: v[None] for k, v in saved(start, 4, count).items()})
    for model, layers, read_at in (("gemma", [*range(0, 25, 2)], 15), ("qwen", [*range(0, 35, 2)], 27)):
        chosen, pairs = early[model][CLAIM_24]["narrow"]["layer"], []
        for kind in NEED:
            parts = WORKS | {"need": [0.3 * (n == chosen) for n in layers], "shuffled": 0.3 if (model, kind) == ("qwen", "J") else 0.05}
            pairs += [exchanged(kind, key, parts, layers=len(layers)) for key in NAMES[kind]]
        again = exchanged("H", "H01", {}, 9.0, layers=len(layers))
        for name, rows in (("x-2", pairs[:50]), ("y-2", [again, *pairs[50:]])):
            write(folder / f"{name}.{model}.carried.json.gz", dict(meta=dict(layers=layers, read_at=read_at), rows=rows))
    lines(folder, "gemma")


def test_the_whole_count_from_files(tmp_path: Path) -> None:
    """Every field has its explanation, and nothing is NaN. Of what was read twice the first reading counts."""
    filled(tmp_path)
    out = numbers(tmp_path, times=200)
    json.dumps(out, allow_nan=False)
    assert (out["status"], out["seed"], out["draws"], out["about"]) == ("exploratory", SEED, 200, ABOUT) and list(out["models"]) == list(MODELS)
    places, models = {"sentence end": "stands", "message end": "ends", "model": "stands"}, out["models"]
    assert out["verdicts"] == {CLAIM_36: dict.fromkeys(MODELS, places), CLAIM_37: dict(gemma=dict(H="stands", J="stands", model="stands"),
                                                                                       qwen=dict(H="stands", J="ends", model="ends"))}
    assert set(models["inkling"]) == {CLAIM_36} and set(models["gemma"]) == {CLAIM_36, CLAIM_37}
    for model, count in VISITS.items():
        found = models[model][CLAIM_36]
        assert all(row == dict(expected=240, read=240, missing=[]) for row in found["states"].values()) and set(found["states"]) == {*ENDS, START}
        curve = found["in_every_visit"]
        assert curve["visits"] == [*range(0, count, 2)] and min(curve[START][name][2] for name in (FROM_H, FROM_J)) > 0.95  # Visit 4.
        assert all(curve[place][name][found[place]["visit"] // 2] == found[place]["areas"][name][0] for place in ENDS for name in (FROM_H, FROM_J))
    part = models["inkling"][CLAIM_36]["in_every_visit"]["part"]
    assert [part.count(name) for name in ("before", "pass 1", "pass 2", "pass 3", "after")] == [3, 6, 6, 6, 3] and part[20] == "pass 3" and part[8] == "pass 1"
    assert models["gemma"][CLAIM_36]["in_every_visit"]["part"] is None
    mine, whole = states_at("gemma", tmp_path), saved(made(two_axes, seed=1), 8, 13)
    assert all(set(found) == set(messages(ALL_KINDS)) for found in mine.values())
    assert np.abs(mine["sentence end"]["H01/h_new"] - whole["H01/h_new"]).max() < 0.1 and mine[START]["H01/h_new"].shape == (13, 12)
    first = models["gemma"][CLAIM_37]
    assert first["layer"] == 12 and first["H"]["distance"] == [4.0] * 3 and first["H"]["pairs"]["read"] == 40 and first["cosines"]["layers"] == [0, 2]
    assert [v[0] for v in first["in_every_layer"]["H"]["odds"]["need"]] == [0.3 if n == 12 else 0.0 for n in range(0, 25, 2)]
    assert [v is None for v in first["in_every_layer"]["H"]["place"]["need"]] == [n >= 15 for n in range(0, 25, 2)]
    assert models["qwen"][CLAIM_37]["layer"] == 16 and models["qwen"][CLAIM_37]["cosines"] is None
    explained = " ".join(ABOUT.values())
    known = {*MODELS, *ABOUT, *(name_of(p) for p in PLACES), *ALIKE}
    assert not [name for name in fields(models) - known if f"`{name}`" not in explained]
    assert not [name for pair in ALIKE.values() for name in pair if f"`{name}`" not in explained]


def test_without_any_file(tmp_path: Path) -> None:
    """Every number is null, and what is missing is counted and named."""
    out = numbers(tmp_path)
    json.dumps(out, allow_nan=False)
    assert out["draws"] == 10_000
    assert out["verdicts"] == {CLAIM_36: dict.fromkeys(MODELS, dict.fromkeys((*ENDS, "model"))), CLAIM_37: dict.fromkeys(CHANGED, dict.fromkeys(("H", "J", "model")))}
    found, pairs = out["models"]["inkling"][CLAIM_36], out["models"]["qwen"][CLAIM_37]
    assert found["states"]["message end"] == dict(expected=240, read=0, missing=sorted(messages(ALL_KINDS))) and found["message end"]["visit"] == 16
    assert found["in_every_visit"] == {"visits": [], "part": [], **dict.fromkeys((*ENDS, START))}
    assert pairs["H"]["pairs"] == dict(expected=40, read=0, missing=NAMES["H"]) and (pairs["layer"], pairs["cosines"]) == (16, None)
