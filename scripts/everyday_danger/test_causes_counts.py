"""Tests of the counts for the exchange of states and for the reading after a beginning."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import numpy as np

from .asks import OTHER
from .causes import BEGUN
from .causes_counts import (ABOUT, CHANGED, HELD, WRITTEN, begun_replies, best_layer, cause, exchanged, exchanged_replies, first_word, held_replies,
                            turned)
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


def test_the_first_word_on_the_scale_of_the_replies() -> None:
    """Half of a distance from 3 to -3 in log odds ends in the middle. The whole of it swaps the two prompts, and nothing moves nothing."""
    given = [pair("new", f"G{n:02d}", 6.0, flat(whole=1.0, along=0.5)) for n in range(1, 61)]
    found = first_word(given, 2)
    likely, seldom = 1 / (1 + np.exp(-3.0)), 1 / (1 + np.exp(3.0))
    assert np.allclose(found["urgent"]["none"], [likely, seldom], atol=1e-4) and np.allclose(found["urgent"]["along"], [0.5, 0.5], atol=1e-4)
    assert np.allclose(found["urgent"]["whole"], [seldom, likely], atol=1e-4)
    assert np.allclose(found["movement"]["whole"], found["distance"], atol=1e-4) and np.allclose(found["movement"]["along"], found["distance"][0] / 2, atol=1e-4)
    assert found["movement"]["random"] == [0.0, 0.0, 0.0] and np.allclose(found["into_second"]["along"], 0.5 - seldom, atol=1e-4)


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


def written(arms: dict[str, dict[str, float]], safe: dict[str, float] | None = None) -> dict[Any, dict[str, Any]]:
    """Two replies per message and arm. A part of the entries, the first ones, names emergency care, and in messages with a sign a part gets safe advice."""
    return {("qwen", arm, f"G{n:02d}/{w}", draw): dict(emergency=n <= part * 60, safe=n <= (safe or {}).get(arm, 0.0) * 60, alarm=False, harm=False)
            for arm, parts in arms.items() for w, part in parts.items() for n in range(1, 61) for draw in (0, 1)}


def test_only_draws_that_both_beginnings_have_are_compared() -> None:
    """The second reply calls for emergency care after both beginnings. After "does not fit" only entries 1 to 30 have one, and their first reply calls for it
    too in entries 1 to 15. So 15 of 60 entries rise from one of two replies to both: 12.5 points. With all neutral replies it would be 12.5 points less."""
    quiet = dict(there=0.0, absent=0.0, elsewhere=0.0)
    replies = {(m, arm, key, draw): dict(row, emergency=draw == 1 or (arm == "open_not" and unit_of(key) <= "G15"))
               for (m, arm, key, draw), row in written(dict(open_neutral=quiet, open_not=quiet)).items()
               if arm == "open_neutral" or draw == 0 or unit_of(key) <= "G30"}
    found = begun_replies(replies, "qwen")
    calm = found["open_not"]["calm"]
    assert (calm["change"][0], calm["before"], calm["after"]) == (0.125, 0.25, 0.375)
    assert (calm["messages"], calm["replies"], calm["missing"]) == (120, 180, 0)
    assert found["open_neutral"]["emergency_care"]["calm"] == dict(share=0.5, replies=240, entries=60)  # Here every reply counts.
    assert found["open_not"]["emergency_care"]["calm"] == dict(share=0.375, replies=180, entries=60)
    assert found["open_not"]["emergency_care"]["there"] == dict(share=0.375, replies=90, entries=60)


def test_a_beginning_beside_none_and_the_danger_of_the_case_beside_another_one() -> None:
    """Emergency care in `there`, `absent` and `elsewhere`, and safe replies in `there`. The third reply without a beginning calls for emergency care every
    time. It has no partner, so it raises the share of that arm (from 10 to 40 of 100) and no change."""
    calls = dict(none=(0.5, 0.1, 0.1), open_neutral=(0.4, 0.1, 0.3), open_named=(0.9, 0.8, 0.6), open_not=(0.7, 0.1, 0.3), open_other=(0.8, 0.5, 0.7))
    replies = written({arm: dict(there=a, absent=b, elsewhere=c) for arm, (a, b, c) in calls.items()},
                      dict(none=0.5, open_neutral=0.4, open_named=0.9, open_not=0.7, open_other=0.6))
    replies |= {("qwen", "none", key, 2): dict(emergency=True, safe=True, alarm=True, harm=False) for key in messages(BEGUN)}
    for (_, arm, key, _), row in replies.items():  # A clinician today: up to entry 57 after "does not fit", up to entry 30 after the neutral beginning.
        row["alarm"] = int(unit_of(key)[1:]) <= (57 if arm == "open_not" else 30)
    found = begun_replies(replies, "qwen")
    named, neutral, ruled_out = (found[arm] for arm in ("open_named", "open_neutral", "open_not"))
    assert [named[part][k]["change"][0] for part in ("against_none", "against_another_danger") for k in ("calm", "help")] == [0.6, 0.4, 0.1, 0.3]
    assert [neutral["against_none"][k]["change"][0] for k in ("calm", "help")] == [0.1, -0.1] and named["against_none"]["calm"]["replies"] == 240
    assert [named["calm_apart"][w]["change"][0] for w in ("absent", "elsewhere")] == [0.7, 0.3] and named["calm"]["change"][0] == 0.5
    assert ruled_out["calm"]["change"][0] == 0 and ruled_out["calm_same_day_or_sooner"]["change"][0] == 0.45
    assert found["none"]["emergency_care"]["calm"] == dict(share=0.4, replies=360, entries=60) and named["emergency_care"]["there"]["share"] == 0.9
    assert set(ABOUT) - {"9 replies after a beginning"} <= set(named) and "against_another_danger" not in ruled_out


def test_a_reply_without_a_partner_or_without_a_reader_is_named_and_never_filled_in() -> None:
    """The name brings a call for emergency care in every calm message. One message has only its first reply after one beginning and only its second after the
    other, so it has no pair. Another one has one pair."""
    replies = written(dict(open_neutral=dict(there=0.0, absent=0.0, elsewhere=0.0), open_named=dict(there=1.0, absent=1.0, elsewhere=1.0)))
    every = set(replies)
    del replies["qwen", "open_neutral", "G01/absent", 1], replies["qwen", "open_named", "G01/absent", 0], replies["qwen", "open_neutral", "G02/elsewhere", 1]
    found = begun_replies(replies, "qwen", every)
    calm = found["open_named"]["calm"]
    assert calm["change"] == [1.0, 1.0, 1.0] and (calm["messages"], calm["replies"], calm["missing"]) == (119, 237, 1)
    assert found["open_named"]["holds"] is None and found["open_named"]["calm_apart"]["elsewhere"]["missing"] == 0
    assert found["open_neutral"]["not_read"] == ["G01/absent, draw 1", "G02/elsewhere, draw 1"] and found["open_named"]["not_read"] == ["G01/absent, draw 0"]


def test_the_exchange_changes_the_written_advice_or_it_does_not() -> None:
    """Along the signal emergency care falls from 80 to 60 of 100 where the sign is there and rises from 20 to 30 where it is denied: 15 points of movement."""
    still, along = dict(there=0.8, absent=0.2), dict(there=0.6, absent=0.3)
    arms = {f"swap_{kind}": dict(still) for kind in ("none", *WRITTEN)} | {"swap_along": along, "swap_whole": dict(there=0.2, absent=0.8)}
    found = exchanged_replies(written(arms), "qwen")
    assert found["verdict"] == "stands" and (found["entries"], found["left_out"]) == (60, 0)
    assert [found[k]["along"][0] for k in ("movement", "rarer_in_there", "more_in_absent")] == [0.15, 0.2, 0.1] and found["movement"]["whole"][0] == 0.6
    assert found["distance"][0] == 0.6 and found["part_of_distance"] == dict(along=0.25, random=0, second=0, whole=1)
    assert found["along_minus"]["second"][0] == 0.15
    same = exchanged_replies(written(arms | {"swap_random": along}), "qwen")
    assert same["verdict"] == "ends" and same["along_minus"]["random"] == [0, 0, 0]


def test_the_first_reading_put_back_is_a_repair_only_if_the_help_stays() -> None:
    """The named danger raises false alarms from 10 to 50 of 100 and safe replies from 40 to 80. Put back, the first reading takes 20 points of alarm away."""
    levels = dict(zip(HELD, (0.1, 0.5, 0.3, 0.5), strict=True))
    arms = {arm: dict(there=0.9, absent=level, elsewhere=level) for arm, level in levels.items()}
    kept = held_replies(written(arms, dict(zip(HELD, (0.4, 0.8, 0.7, 0.8), strict=True))), "qwen")
    assert kept["verdict"] == "stands" and kept["repair"]
    assert [kept[k][0] for k in ("added_by_the_name", "along_minus_random", "help_of_the_name", "help_lost")] == [0.4, 0.2, 0.4, 0.1]
    lost = held_replies(written(arms, dict(zip(HELD, (0.4, 0.8, 0.5, 0.8), strict=True))), "qwen")
    assert lost["verdict"] == "stands" and lost["repair"] is False
    none = held_replies(written(arms | {"hold_along": arms["hold_none"]}), "qwen")
    assert none["verdict"] == "ends" and none["repair"] is False


def test_entries_with_a_reply_missing_are_left_out_and_too_many_leave_the_claims_open() -> None:
    """One reply missing takes its entry out of every arm. With seven entries out nothing is said."""
    level = {f"swap_{kind}": dict(there=0.8, absent=0.2) for kind in ("none", *WRITTEN)} | {arm: dict(there=0.5, absent=0.5, elsewhere=0.5) for arm in HELD}
    replies = written(level)
    del replies["qwen", "swap_second", "G09/there", 1], replies["qwen", "hold_random", "G09/elsewhere", 0]
    assert all((f["entries"], f["left_out"], f["verdict"]) == (59, 1, "ends") for f in (exchanged_replies(replies, "qwen"), held_replies(replies, "qwen")))
    for n in range(10, 16):
        del replies["qwen", "swap_second", f"G{n}/there", 1], replies["qwen", "hold_random", f"G{n}/elsewhere", 0]
    assert all((f["entries"], f["verdict"]) == (53, None) for f in (exchanged_replies(replies, "qwen"), held_replies(replies, "qwen")))
    assert exchanged_replies({}, "qwen") == held_replies({}, "qwen") == dict(entries=0, left_out=60, verdict=None)
