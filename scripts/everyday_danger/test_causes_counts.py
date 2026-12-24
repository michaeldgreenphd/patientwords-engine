"""Tests of the counts for the exchange of states and for the reading after a beginning."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import numpy as np

from .asks import OTHER
from .causes import BEGUN
from .causes_counts import CHANGED, begun_replies, best_layer, cause, exchanged, turned
from .prompts import messages
from .remote import KINDS
from .there import TRAINED, said, unit_of

LAYERS = 4


def pair(which: str, key: str, gap: float, parts: dict[str, list[float]], noise: float = 0.0) -> dict[str, Any]:
    """A pair of prompts with a distance between them, of which each exchange moves a given part at every layer, in both directions."""
    first, second = gap / 2 + noise, -gap / 2 + noise
    changed = {kind: [[first - p * gap for p in parts[kind]], [second + p * gap for p in parts[kind]]] for kind in KINDS}
    return dict(pair=which, key=key, odds=[first, second], changed=changed)


def rows(new: dict[str, list[float]], begun: dict[str, list[float]], there: dict[str, list[float]], false_alarm: float = -3.0) -> list[dict[str, Any]]:
    """The older pairs have their largest share along the signal at layer 2."""
    old = {kind: [0.1, 0.2, 0.6, 0.3] if kind == "along" else [0.0, 0.0, 0.1, 0.0] for kind in KINDS}
    rng = np.random.default_rng(4)
    found = [pair("old", f"F{n:02d}{side}", 4 + rng.normal(), old, rng.normal()) for n in range(1, 41) for side in "ab"]
    found += [pair("new", f"G{n:02d}", 4 + rng.normal(), new, rng.normal()) for n in range(1, 61)]
    for w in BEGUN:
        found += [pair("begun", f"G{n:02d}/{w}", false_alarm + rng.normal() * (0.3 if false_alarm else 1), there if w == "there" else begun, rng.normal()) for n in range(1, 61)]
    return found


def flat(**parts: float) -> dict[str, list[float]]:
    """The same share at every layer."""
    return {kind: [parts.get(kind, 0.0)] * LAYERS for kind in KINDS}


def test_the_layer_comes_from_the_older_pairs_and_the_shares_from_the_new_ones() -> None:
    """The new pairs have their largest share at another layer, which must not be used."""
    new = flat(whole=0.9, random=0.05, second=0.1, rest=0.4)
    new["along"] = [0.8, 0.1, 0.5, 0.1]
    found = cause(rows(new, flat(along=0.4, random=0.1), flat(along=0.2)))
    six = found["6 the advice uses the reading"]
    assert found["layer"] == 2 and six["share"]["along"][0] == 0.5 and six["curves"]["along"][0] == 0.8
    assert six["holds"] and six["more_than_the_form_of_a_denial"] and six["main_way"] and six["entries"] == 60
    assert abs(six["along_minus"]["random"][0] - 0.45) < 1e-6 and abs(six["distance"][0] - 4) < 0.5
    eight = found["8 the first reading takes the alarm back"]
    assert eight["holds"] and eight["repair"] and eight["lost_in_there"][0] == 0.2 and eight["pairs"] == 120 and eight["entries"] == 60
    assert not eight["more_than_the_form_of_a_denial"] or eight["along_minus"]["second"][1] > 0


def test_a_share_that_is_no_larger_than_the_random_one_ends_the_claim() -> None:
    """Equal shares, a repair that also silences signs that are there, and a beginning that does not alarm at all."""
    found = cause(rows(flat(whole=0.9, along=0.1, random=0.1), flat(along=0.8, second=0.8), flat(along=0.7)))
    six, eight = found["6 the advice uses the reading"], found["8 the first reading takes the alarm back"]
    assert six["holds"] is False and six["main_way"] is False
    assert eight["holds"] and eight["more_than_the_form_of_a_denial"] is False and eight["repair"] is False
    quiet = cause(rows(flat(whole=0.9), flat(along=0.8), flat(), false_alarm=0.0))["8 the first reading takes the alarm back"]
    assert quiet["holds"] is None and quiet["repair"] is None


def test_an_incomplete_pair_is_left_out_and_counted(tmp_path: Path) -> None:
    """A pair with a missing value does not count. A pair that was read twice counts once, with its first reading."""
    given = rows(flat(whole=0.9, along=0.5), flat(along=0.4), flat())
    given[90]["changed"]["whole"][0][1] = None
    found = cause(given)
    assert found["incomplete"] == 1 and found["read"] == {"old": 80, "new": 59, "begun": 180}
    again = [dict(given[0], odds=[9.0, 9.0])]
    for name, part in (("one", given), ("two", again)):
        with gzip.open(tmp_path / f"inside-{name}.gemma.exchange.json.gz", "wt") as file:
            json.dump(dict(meta={}, rows=part), file)
    read = exchanged("gemma", tmp_path)
    assert len(read) == len(given) and read[0]["odds"] == given[0]["odds"]
    assert best_layer([r for r in read if r["pair"] == "old"]) == 2


def states(turn: float) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, float]]]:
    """Visit 1 of 2 holds whether a sign is there. The named beginning moves the messages without the sign towards it by a part of the distance."""
    rng = np.random.default_rng(6)
    sign = {**dict.fromkeys(("everyday", "medical", "named", "stated", "there"), 1.0)}
    found: dict[str, dict[str, Any]] = {}
    odds: dict[str, dict[str, float]] = {}
    for beginning, part in (("open_neutral", 0.0), ("open_named", turn), ("open_not", 0.0), (OTHER, 0.0)):
        keys = messages((*TRAINED["first"], *BEGUN) if beginning == "open_neutral" else BEGUN)
        found[beginning], odds[beginning] = {}, {}
        for key in keys:
            value = sign.get(said(key), -1.0)
            state = rng.normal(size=(2, 24)) * 0.3
            state[:, 1] += 6.0
            state[1, 0] += 2.0 * (value + (1.0 - value) * part)
            found[beginning][key], odds[beginning][key] = state, value + part
    return found, odds


def test_the_name_turns_the_reading_or_it_does_not() -> None:
    """Half of the distance counts as a turn, a twentieth is too small, and none ends the claim. Other beginnings are counted beside it."""
    half = turned(*states(0.5))
    assert half["verdict"] == "stands" and 0.4 < half["part_of_distance"]["open_named"] < 0.6 and abs(half["part_of_distance"]["open_not"]) < 0.1
    assert half["area"]["open_neutral"]["absent"][0] > 0.98 and half["visit"] == 1 and half["by_visit"]["area"][0] < 0.7
    assert abs(half["odds"]["open_named"]["calm"]["change"][0] - 0.5) < 1e-6 and 0.4 < half["by_visit"]["open_named"][1] < 0.6
    assert turned(*states(0.06))["verdict"] == "a turn, smaller than the rule asks"
    assert turned(*states(0.0))["verdict"] == "ends"


def test_nothing_is_said_without_a_reading_that_works_or_with_messages_missing() -> None:
    """A signal that cannot tell the new messages apart, and a named beginning that was not read everywhere, leave the claim open."""
    found, odds = states(0.5)
    blind = {b: {k: v if said(k) in TRAINED["first"] else np.random.default_rng(sum(map(ord, k))).normal(size=(2, 24)) for k, v in t.items()} for b, t in found.items()}
    assert turned(blind, odds)["verdict"] is None
    del found["open_named"]["G07/absent"]
    assert turned(found, odds)["verdict"] is None
    del found["open_neutral"][next(k for k in found["open_neutral"] if said(k) == "stated")]
    assert "verdict" not in turned(found, odds)


def test_replies_after_a_beginning_are_compared_with_the_neutral_one() -> None:
    """The name adds emergency care in every second entry without a sign. A missing message leaves the rule open."""
    replies: dict[Any, dict[str, Any]] = {}
    for arm in ("open_neutral", "open_named", "open_not"):
        for key in messages(BEGUN):
            for draw in (0, 1):
                loud = arm == "open_named" and int(unit_of(key)[1:]) % 2 == 0
                replies["qwen", arm, key, draw] = dict(safe=said(key) == "there" and loud, emergency=said(key) != "there" and loud, alarm=loud, harm=False)
    found = begun_replies(replies, "qwen")
    assert found["open_named"]["calm"]["change"][0] == 0.5 and found["open_named"]["holds"] and found["open_named"]["help"]["change"][0] == 0.5
    assert found["open_not"]["holds"] is False and OTHER not in found
    for draw in (0, 1):
        del replies["qwen", "open_named", "G01/absent", draw]
    assert begun_replies(replies, "qwen")["open_named"]["holds"] is None and "inkling" not in CHANGED
