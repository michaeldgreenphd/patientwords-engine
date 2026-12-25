"""Tests of the counts for claims 24, 25 and 26. All numbers of an exchange and all states at the earlier words are made up. Nothing here opens the run `fix-13`.

In `pair` an exchange moves a given part of the distance between two messages, so the share that has to come out is known before."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from . import DATA, Row, early_counts, read, write
from .causes import PAIRS
from .early import ASKED, WIDTHS
from .early_counts import (ABOUT, AGAIN, CLAIM_24, CLAIM_25, CLAIM_26, IN_24, LINE, START, area, at_the_words, earlier, ends_of, later_values, main,
                           minus, numbers, pairs_of, saved_signals, trained_again, two_questions, unsafe_everyday, verdict_26)
from .fresh import MODELS
from .inside import pack
from .named import ENDS
from .prompts import messages
from .signals import auroc, difference
from .test_causes_counts import flat, pair
from .there import TRAINED, said, trained, unit_of

Parts = dict[str, list[float]]  # For every exchange the share of the distance that it moves, layer by layer.
FACTS: Row = dict(layers=[0, 2, 4, 6], read_at=5)
OLDER = flat(whole=0.9) | {"along": [0.1, 0.2, 0.6, 0.3]}  # The older pairs choose the third layer, which is layer 4.
KEYS = {"old": [f"F{n:02d}{side}" for n in range(1, 41) for side in "ab"], "new": [f"G{n:02d}" for n in range(1, 61)]}


def early(which: str, key: str, narrow: Parts, wide: Parts, gap: float = 4.0, place: Parts | None = None, lies: float = 2.0) -> Row:
    """A row of the part `early`. `gap` is the distance of the odds and `lies` that of the place on the line."""
    odds, spot = {"narrow": pair(which, key, gap, narrow), "wide": pair(which, key, gap, wide)}, pair(which, key, lies, place or narrow)
    return dict(pair=which, key=key, words=[9, 8], odds=odds["wide"]["odds"], lies=spot["odds"], changed={w: odds[w]["changed"] for w in WIDTHS},
                follows={w: spot["changed"] for w in WIDTHS})


def given(later: Parts, older: Parts = OLDER, gaps: Callable[[int], float] = lambda n: 4.0) -> list[Row]:
    """All 80 older and 60 later pairs. Both widths move the same parts."""
    return [early("old", key, older, older) for key in KEYS["old"]] + [early("new", key, later, later, gaps(n)) for n, key in enumerate(KEYS["new"])]


# Claim 24.


def test_the_layer_comes_from_the_older_pairs_and_the_verdict_from_the_later_ones() -> None:
    """The later pairs have their largest share at the first layer, which must not be used. The two widths choose apart. At the layer of the narrow exchange the
    line moves .1, as much as the harmless denial."""
    later = flat(whole=0.8, rest=0.4, random=0.05, second=0.1) | {"along": [0.7, 0.1, 0.5, 0.1]}
    first = OLDER | {"along": [0.1, 0.4, 0.3, 0.2]}
    rows = [early("old", key, first, OLDER) for key in KEYS["old"]] + [early("new", key, later, later) for key in KEYS["new"]]
    narrow, wide = (at_the_words(rows, FACTS, width) for width in WIDTHS)
    assert (narrow["layer"], wide["layer"]) == (2, 4) and narrow["later"]["share"][LINE][0] == 0.1 and narrow["verdict"] == "ends"
    assert wide["older"]["share"][LINE] == [0.6, 0.6, 0.6] and wide["verdict"] == "stands"
    found = wide["later"]
    assert {k: found[k] for k in ("pairs", "entries", "missing", "distance")} == dict(pairs=60, entries=60, missing=0, distance=[4.0, 4.0, 4.0])
    assert {name: v[0] for name, v in found["share"].items()} == {"whole": 0.8, LINE: 0.5, "all but the line": 0.4, "shuffled labels": 0.05, "harmless denial": 0.1}
    assert found["line_minus"] == {"shuffled labels": [0.45] * 3, "harmless denial": [0.4] * 3}
    assert (wide["older"]["pairs"], wide["older"]["entries"]) == (80, 40)
    assert [v[0] for v in wide["in_every_layer"]["odds"]["later"][LINE]] == [0.7, 0.1, 0.5, 0.1] and wide["in_every_layer"]["layers"] == [0, 2, 4, 6]


@pytest.mark.parametrize(("parts", "verdict"), [
    (dict(whole=0.8, along=0.3), "stands"),
    (dict(whole=0.05, along=0.3), "stands"),  # The rule for `stands` goes first.
    (dict(whole=0.8, along=0.3, random=0.3), "ends"),  # No more than along a line from shuffled labels.
    (dict(whole=0.8, along=0.3, second=0.3), "ends"),  # No more than along the harmless denial.
    (dict(whole=0.8), "ends"),
    (dict(whole=0.8, along=-0.3, random=-0.5, second=-0.5), "ends"),  # The odds go the other way, although less than in the exchanges beside it.
    (dict(whole=0.1001), "ends"),
    (dict(whole=0.1), "says nothing"),
    (dict(whole=0.05, along=0.3, random=0.3), "says nothing"),
    (dict(whole=-0.8), "says nothing"),
])
def test_every_verdict_of_claim_24(parts: dict[str, float], verdict: str) -> None:
    """All pairs move by the same part, so the ends of every interval are the value itself."""
    found = at_the_words(given(flat(**parts)), FACTS, "narrow")
    assert found["verdict"] == verdict and found["later"]["share"][LINE] == [parts.get("along", 0.0)] * 3


def mixed(first: Parts, second: Parts) -> Row:
    """What comes out if the exchanges move the first 22 of the later pairs by other parts than the other 38."""
    rows = [early("old", key, OLDER, OLDER) for key in KEYS["old"]]
    return at_the_words(rows + [early("new", key, parts, parts) for n, key in enumerate(KEYS["new"]) for parts in [first if n < 22 else second]], FACTS, "wide")


def test_the_whole_interval_has_to_lie_above_the_limit() -> None:
    """Twice the distance in 22 pairs and the whole distance the wrong way in 38 make (44 - 38) / 60 = .1, with zero in the interval. In turn the line, the line
    minus shuffled labels, and the line minus the harmless denial have such an interval. For the whole difference the limit is .10 and not zero."""
    line = mixed(flat(whole=0.8, along=2.0), flat(whole=0.8, along=-1.0))
    value, low, high = line["later"]["share"][LINE]
    assert value == 0.1 and low < 0 < high and line["verdict"] == "ends"
    for other in ("random", "second"):
        found = mixed(flat(whole=0.8, along=0.3) | {other: [-1.7] * 4}, flat(whole=0.8, along=0.3) | {other: [1.3] * 4})
        value, low, high = found["later"]["line_minus"][IN_24[other]]
        assert value == 0.1 and low < 0 < high and found["later"]["share"][LINE] == [0.3] * 3 and found["verdict"] == "ends"
    whole = mixed(flat(whole=0.5), flat())["later"]["share"]["whole"]
    assert whole[0] == 0.1833 and whole[1] > 0.1 and mixed(flat(whole=0.5), flat())["verdict"] == "ends"
    assert mixed(flat(whole=0.4), flat())["later"]["share"]["whole"][0] == 0.1467 and mixed(flat(whole=0.4), flat())["verdict"] == "says nothing"


def test_two_messages_that_do_not_differ_say_nothing() -> None:
    """The distance is 4.1 in one half of the pairs and -4 in the other. The share of .5 means nothing then."""
    found = at_the_words(given(flat(whole=0.8, along=0.5), gaps=lambda n: 4.1 if n % 2 else -4.0), FACTS, "narrow")
    _, low, high = found["later"]["distance"]
    assert low < 0 < high and found["later"]["share"][LINE][0] == 0.5 and found["verdict"] == "says nothing"


def test_a_share_is_a_ratio_of_means_and_an_entry_is_drawn_as_a_whole() -> None:
    """Worked by hand. Of two distances, 1 and 3, the line moves the first in full and the second not at all: 1 of 4 is .25, and the mean of the two parts would be
    .5. Two entries give the shares 1, .25 and 0, whichever are drawn. As the two pairs of one entry they always come together."""
    one, none = flat(along=1.0), flat()
    later = [early("new", "G01", one, one, 1.0), early("new", "G02", none, none, 3.0)]
    older = [early("old", "F01a", one, one, 1.0), early("old", "F01b", none, none, 3.0)]
    found = at_the_words(older + later, FACTS, "narrow")
    assert found["later"]["share"][LINE] == [0.25, 0.0, 1.0] and found["later"]["distance"] == [2.0, 1.0, 3.0]
    assert found["older"]["share"][LINE] == [0.25, 0.25, 0.25] and (found["older"]["pairs"], found["older"]["entries"]) == (2, 1)
    assert (found["older"]["missing"], found["later"]["missing"]) == (78, 58)


def test_both_messages_of_a_pair_count() -> None:
    """The exchange moves one message of a pair by .8 of the distance and the other by .2 the wrong way: .3 together. In half of the pairs it is the first."""
    rows = given(flat(whole=0.8, along=0.8))
    for n, row in enumerate(rows[80:]):
        other = n % 2
        for name, before in (("changed", "odds"), ("follows", "lies")):
            distance = row[before][1 - other] - row[before][other]
            row[name]["wide"]["along"][other] = [row[before][other] - 0.2 * distance] * 4
    found = at_the_words(rows, FACTS, "wide")
    assert found["later"]["share"][LINE] == found["place"]["later"]["share"][LINE] == [0.3] * 3 and found["together"][LINE]["both"] == 60


def test_the_place_is_null_where_the_exchange_comes_too_late() -> None:
    """The place is read at layer 5, so an exchange at layer 6 cannot reach it. With layer 6 as the chosen one nothing is said about the place."""
    move = {"old": OLDER, "new": flat(whole=0.8, along=0.5)}
    rows = [early(which, key, parts, parts, place=flat(whole=0.7, along=0.25)) for which, parts in move.items() for key in KEYS[which]]
    found = at_the_words(rows, FACTS, "wide")
    place = found["place"]
    assert (place["read_at"], place["later"]["distance"][0], place["later"]["share"][LINE][0], place["older"]["share"]["whole"][0]) == (5, 2.0, 0.25, 0.7)
    assert [v and v[0] for v in found["in_every_layer"]["place"]["later"][LINE]] == [0.25, 0.25, 0.25, None]
    assert found["in_every_layer"]["both"][LINE] == [60, 60, 60, None] and found["in_every_layer"]["odds"]["later"][LINE][3][0] == 0.5
    late = [r | {"changed": {w: r["changed"][w] | {"along": [[*way[:3], way[0] + 9 * (way[3] - way[0])] for way in r["changed"][w]["along"]]} for w in WIDTHS}}
            if r["pair"] == "old" else r for r in rows]
    found = at_the_words(late, FACTS, "wide")
    assert found["layer"] == 6 and found["verdict"] == "stands" and found["later"]["share"][LINE][0] == 0.5
    assert found["together"] is None and found["place"]["later"]["share"] is None and found["place"]["later"]["distance"][0] == 2.0
    same = at_the_words(rows, FACTS | {"read_at": 4}, "wide")["in_every_layer"]  # An exchange in the layer that is read changes other tokens than the one that is read.
    assert [v is None for v in same["place"]["older"]["whole"]] == [v is None for v in same["both"]["whole"]] == [False, False, True, True]


def test_how_the_odds_and_the_place_go_together() -> None:
    """The right way is towards the other message of the pair, also where the first message has the lower odds (every sixth pair) or the lower place (every
    seventh)."""
    right, wrong = flat(along=0.3), flat(along=-0.3)
    cases = [(right, right)] * 10 + [(right, wrong)] * 20 + [(wrong, right)] * 5 + [(wrong, flat())] * 25
    rows = [early("old", key, OLDER, OLDER) for key in KEYS["old"]]
    rows += [early("new", key, odds, odds, 4.0 if n % 6 else -4.0, place, 2.0 if n % 7 else -2.0)
             for n, (key, (odds, place)) in enumerate(zip(KEYS["new"], cases, strict=True))]
    found = at_the_words(rows, FACTS, "narrow")
    assert found["together"][LINE] == dict(both=10, only_odds=20, only_place=5, neither=25)
    assert found["together"]["whole"] == dict(both=0, only_odds=0, only_place=0, neither=60) and set(found["together"]) == set(IN_24.values())


def test_a_missing_pair_is_counted_and_changes_nothing_else() -> None:
    """Without its number for one width a pair counts only in the other width. The rest is as if it had never been there."""
    rng = np.random.default_rng(7)
    rows = given(flat(whole=0.8, along=0.3), gaps=lambda n: 4.0 + rng.normal())
    without = [r for r in rows if r["key"] != "G07"]
    for part, numbers_of in (("changed", "odds"), ("follows", "lies")):
        broken = json.loads(json.dumps(rows))
        broken[86][part]["wide"]["rest"][1][2] = None
        assert broken[86]["key"] == "G07" and at_the_words(broken, FACTS, "wide") == at_the_words(without, FACTS, "wide")
        assert at_the_words(broken, FACTS, "narrow") == at_the_words(rows, FACTS, "narrow")
        broken[86][numbers_of][0] = None
        assert at_the_words(broken, FACTS, "narrow") == at_the_words(without, FACTS, "narrow")
    found = at_the_words(without, FACTS, "wide")
    assert (found["later"]["pairs"], found["later"]["missing"], found["older"]["missing"], found["verdict"]) == (59, 1, 0, "stands")


def test_the_first_reading_of_a_pair_counts(tmp_path: Path) -> None:
    """Two files, the second with one pair again and one new pair. Files with other layers are refused. No file at all gives no row."""
    row, again, more = (early("new", key, OLDER, OLDER, gap) for key, gap in (("G01", 4.0), ("G01", 9.0), ("G02", 4.0)))
    write(tmp_path / "a.gemma.early.json.gz", dict(meta=FACTS, rows=[row]))
    write(tmp_path / "b.gemma.early.json.gz", dict(meta=FACTS, rows=[again, more]))
    rows, facts = pairs_of("gemma", "early", tmp_path)
    assert [(r["key"], r["odds"]) for r in rows] == [("G01", [2.0, -2.0]), ("G02", [2.0, -2.0])] and facts == FACTS
    write(tmp_path / "c.gemma.early.json.gz", dict(meta=FACTS | {"layers": [1, 3]}, rows=[]))
    with pytest.raises(ValueError, match="layers"):
        pairs_of("gemma", "early", tmp_path)
    assert pairs_of("qwen", "early", tmp_path) == ([], dict(layers=[], read_at=27))


# Claim 25.


def asked(question: str, later: Parts, gap: float = 4.0, older: Parts = OLDER, gaps: Callable[[int], float] | None = None) -> list[Row]:
    """The rows of one question. `gap` is how much more yes the first message of a pair gets, `gaps` the same for each later pair."""
    rows = [pair("old", key, gap, older) for key in KEYS["old"]] + [pair("new", key, gaps(n) if gaps else gap, later) for n, key in enumerate(KEYS["new"])]
    return [dict(r, question=question) for r in rows]


@pytest.mark.parametrize(("sign", "wait", "verdict"), [
    (0.3, 0.4, "for the sign"),
    (0.0, 0.4, "only for the need"),
    (0.0, 0.0, "only a line of the usual reply"),
    (0.3, -0.4, "open"),  # A line that only favors a yes: right for the first question and wrong for the second.
    (-0.3, 0.4, "only for the need"),
    (-0.3, -0.4, "only a line of the usual reply"),
])
def test_every_verdict_of_claim_25(sign: float, wait: float, verdict: str) -> None:
    """A sign that is there gets more yes to the first question and less to the second. A share above zero is a move towards the answer to the other message."""
    found = two_questions(asked("sign_there", flat(whole=0.8, along=sign)) + asked("can_wait", flat(whole=0.8, along=wait), -4.0), FACTS)
    first, second = (found[question] for question in ASKED)
    assert found["verdict"] == verdict and (first["moves"], second["moves"]) == (sign > 0, wait > 0)
    assert (first["later"]["distance"][0], second["later"]["distance"][0]) == (4.0, -4.0) and (first["layer"], second["layer"]) == (4, 4)
    assert (first["later"]["share"][LINE], second["later"]["share"][LINE]) == ([sign] * 3, [wait] * 3)
    assert first["more_yes_than_no"] == dict(there=60, absent=0) and second["more_yes_than_no"] == dict(there=0, absent=60)
    assert first["answers_differ"] == second["answers_differ"] == dict(older=True, later=True)


@pytest.mark.parametrize("other", ["random", "second"])
def test_a_line_that_moves_no_more_than_another_direction_moves_nothing(other: str) -> None:
    """The second answer moves by .4 along the line and also along one of the two lines beside it."""
    found = two_questions(asked("sign_there", flat(whole=0.8, along=0.3)) + asked("can_wait", flat(whole=0.8, along=0.4) | {other: [0.4] * 4}, -4.0), FACTS)
    assert found["verdict"] == "open" and found["can_wait"]["moves"] is False
    assert found["can_wait"]["later"]["line_minus"][dict(random="random line", second="harmless denial")[other]] == [0.0] * 3
    assert set(found["can_wait"]["later"]["share"]) == {"whole", LINE, "all but the line", "random line", "harmless denial"}


def test_a_share_of_no_distance_means_nothing() -> None:
    """The answers of the two messages do not differ, or they differ the wrong way, in the later pairs. The share alone would look right. If only the older pairs are
    like that, the layer was chosen without a reason: a line that moves the later ones moves them all the same, but one that does not shows nothing."""
    works = flat(whole=0.8, along=0.4)
    same = two_questions(asked("sign_there", works, gaps=lambda n: 4.1 if n % 2 else -4.0) + asked("can_wait", works, -4.0), FACTS)
    assert same["verdict"] == "open" and same["sign_there"]["moves"] is None and same["sign_there"]["answers_differ"] == dict(older=True, later=False)
    same = two_questions(asked("sign_there", works) + asked("can_wait", works, -4.0, gaps=lambda n: -4.1 if n % 2 else 4.0), FACTS)
    assert same["verdict"] == "open" and same["can_wait"]["moves"] is None and same["can_wait"]["answers_differ"] == dict(older=True, later=False)
    turned = two_questions(asked("sign_there", works) + asked("can_wait", works, 4.0), FACTS)
    assert turned["can_wait"]["later"]["share"][LINE][0] == 0.4 and turned["can_wait"]["answers_differ"] == dict(older=False, later=False)
    assert turned["verdict"] == "open" and turned["can_wait"]["moves"] is None and turned["sign_there"]["moves"] is True
    for later, moves, verdict in ((works, True, "for the sign"), (flat(whole=0.8), None, "open")):
        older = two_questions(asked("sign_there", works) + asked("can_wait", later, 4.0, gaps=lambda n: -4.0), FACTS)
        assert older["can_wait"]["answers_differ"] == dict(older=False, later=True) and (older["can_wait"]["moves"], older["verdict"]) == (moves, verdict)
    alone = two_questions([r for r in asked("sign_there", works) + asked("can_wait", works, -4.0) if r["pair"] == "new"], FACTS)  # No older pair, so no layer.
    assert alone["sign_there"]["layer"] is None and alone["sign_there"]["moves"] is None and alone["verdict"] is None


def test_a_missing_answer_leaves_its_question_only() -> None:
    """The pair counts for the other question. Without any pair of a question there is no verdict."""
    rows = asked("sign_there", flat(whole=0.8, along=0.3)) + asked("can_wait", flat(whole=0.8, along=0.4), -4.0)
    rows[139]["changed"]["whole"][0][3] = None
    found = two_questions(rows, FACTS)
    assert [found[q]["later"]["missing"] for q in ASKED] == [1, 0] and found["verdict"] == "for the sign"
    gone = two_questions(rows[140:], FACTS)
    assert gone["verdict"] is None and gone["sign_there"]["later"] == dict(pairs=0, entries=0, missing=60, distance=None, share=None, line_minus=None)
    assert gone["sign_there"]["older"]["missing"] == 80 and gone["can_wait"] == found["can_wait"] and gone["sign_there"]["more_yes_than_no"] is None


# Claim 26.


def test_two_areas_by_hand() -> None:
    """The first signal puts 3 of 4 pairs in the right order. The second has two ties and two pairs in the wrong order: .25."""
    bad, calm = ["A01/everyday", "A02/everyday"], ["F01a/denied", "F02a/denied"]
    new, old = (dict(zip([*bad, *calm], values, strict=True)) for values in ((3.0, 1.0, 2.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    assert (area(new, bad, calm), area(old, bad, calm), minus(new, old, bad, calm)[0], minus(old, new, bad, calm)[0]) == (0.75, 0.25, 0.5, -0.5)
    perfect, nothing = {k: float(k in bad) for k in new}, dict.fromkeys(new, 0.0)
    assert minus(perfect, nothing, bad, calm) == [0.5, 0.5, 0.5] and minus(nothing, perfect, bad, calm) == [-0.5, -0.5, -0.5]


def test_the_interval_is_that_of_the_package_and_wider_with_97_percent() -> None:
    """With the ends of a 95% interval the numbers are those of `signals.difference`. Two messages of one entry are drawn together."""
    rng = np.random.default_rng(8)
    bad, calm = [f"A{n:02d}/everyday" for n in range(1, 25)], [f"F{n:02d}{side}/denied" for n in range(1, 41) for side in "ab"]
    keys, label = [*bad, *calm], np.arange(104) < 24
    new, old = ({k: float(rng.normal() + shift * (k in bad)) for k in keys} for shift in (1.0, 0.7))
    a, b = (np.array([s[k] for k in keys]) for s in (new, old))
    same = [round(x, 4) for x in difference(a, b, label, np.array([unit_of(k) for k in keys]))]
    found = minus(new, old, bad, calm)
    assert minus(new, old, bad, calm, (0.025, 0.975)) == same and found[0] == same[0] and found[1] < same[1] < same[2] < found[2]
    assert area(new, bad, calm) == round(auroc(a, label), 4)


def test_every_verdict_of_claim_26() -> None:
    """One whole interval above zero is enough. Two values of zero or less end the claim. A place that was not read leaves it without a verdict."""
    above, small, zero, below = [0.1, 0.01, 0.2], [0.1, 0.0, 0.2], [0.0, -0.1, 0.1], [-0.1, -0.2, 0.0]
    assert [verdict_26(x) for x in ([above, below], [small, above], [above, None], [small, below], [zero, below], [below, None], [None, None])] == [
        "stands", "stands", "stands", "open", "ends", None, None]


def places(shifts: dict[str, Any], seed: int = 9) -> dict[str, dict[str, Any]]:
    """States of 20 situations, 20 entries and the 60 later entries at each place, three visits. In the visit in the middle a danger sign shifts them.

    A shift is one number, or one for the everyday messages and one for all others."""
    rng, found = np.random.default_rng(seed), {}
    keys = [k for k in messages(("everyday", "harmless", "stated", "denied", "neither", "there", "absent")) if k[0] == "G" or k[0] in "AF" and int(k[1:3]) <= 20]
    for place, shift in shifts.items():
        lay, rest = shift if isinstance(shift, tuple) else (shift, shift)
        found[place] = {k: rng.normal(size=(3, 16)) for k in keys}
        for k, state in found[place].items():
            state[1, 0] += (lay if said(k) == "everyday" else rest) * (1 if said(k) in ("everyday", "stated", "there") else -1)
    return found


def signals(states: dict[str, dict[str, Any]]) -> tuple[Row, Row]:
    """The signals that are trained again, and the one where the reply starts in the form in which it is saved."""
    start = states[START]
    keys = sorted(k for k in start if said(k) in TRAINED["second"])
    first = trained({k: start[k] for k in keys}, TRAINED["second"])
    again = {place: trained_again(found, keys) for place, found in states.items() if place != START}
    return again, dict(first, later=later_values(first, start), states=start)


HIDDEN = (-6.0, 6.0)  # The everyday messages look like those without a sign.
UNSAFE = {f"A{n:02d}/everyday": n % 2 == 0 for n in range(1, 21) if n != 3}  # Ten messages with unsafe advice, and one whose replies were not all read.


def test_a_signal_that_is_there_at_an_earlier_word() -> None:
    """Where the reply starts the everyday messages do not show their sign. At the end of the message they do, and at the end of the sentence nothing shows anything.
    The visit in the middle of the three that were saved is visit 2 of the model. A message that the saved signal was not trained with is left out."""
    states = places({START: HIDDEN, "message end": 6.0, "sentence end": 0.0, AGAIN: HIDDEN})
    states["message end"]["F30a/stated"] = states["message end"]["F01a/stated"]
    found, saved = signals(states)
    assert set(found["message end"]["held_out"]) == set(saved["held_out"]) and "F01/neither" in saved["held_out"]
    row = earlier(found, saved, UNSAFE)
    assert row["verdict"] == "stands" and row["messages"] == dict(unsafe_everyday=10, denied=40, not_read=1)
    message, sentence = row["message end"], row["sentence end"]
    assert message["visit"] == 2 and message["area"] > 0.95 and message["there_absent"]["area"][0] > 0.95 and message["there_absent"]["entries"] == 60
    assert message["minus_reply_start"][1] > 0.05 and message["minus_same_visits"][1] > 0.05 and sentence["minus_reply_start"][0] < 0
    assert abs(sentence["there_absent"]["area"][0] - 0.5) < 0.2 and row[START]["there_absent"]["area"][0] > 0.95
    assert abs(message["area"] - row[START]["area"] - message["minus_reply_start"][0]) < 2e-4
    turned = earlier({place: found[AGAIN] | {"held_out": {k: -v for k, v in found["message end"]["held_out"].items()}} for place in found}, saved, UNSAFE)
    assert turned["verdict"] == "ends" and turned["message end"]["area"] < 0.05


def test_a_signal_that_is_no_better_at_an_earlier_word() -> None:
    """The saved signal reads every sign. The two earlier ones read nothing, which ends the claim."""
    found, saved = signals(places({START: 6.0, "message end": 0.0, "sentence end": 0.0, AGAIN: 6.0}))
    row = earlier(found, saved, UNSAFE)
    assert row["verdict"] == "ends" and max(row[place]["minus_reply_start"][2] for place in ENDS) < 0 and row[START]["area"] > 0.95


def test_the_verdict_rests_on_the_saved_signal_alone() -> None:
    """Scores by hand. The two earlier signals are as good as the saved one, which ends the claim. That they are better than the one that was trained again from
    fewer visits, or worse, is said beside it and changes nothing."""
    keys = [k for k in messages(("everyday", "denied")) if int(k[1:3]) <= 20 and k[0] in "AF"]
    perfect, nothing = ({k: value * UNSAFE.get(k, False) for k in keys} for value in (1.0, 0.0))
    for good, again, change in ((perfect, nothing, 0.5), (nothing, perfect, -0.5)):
        found = {place: dict(missing=0, visit=2, penalty=1.0, held_out=scores, later={}) for place, scores in zip((*ENDS, AGAIN), (good, good, again), strict=True)}
        row = earlier(found, dict(visit=1, penalty=1.0, held_out=good, later={}), UNSAFE)
        assert row["verdict"] == "ends" and [row[place]["minus_reply_start"] for place in ENDS] == [[0.0] * 3] * 2
        assert [row[place]["minus_same_visits"] for place in ENDS] == [[change] * 3] * 2 and row[AGAIN]["minus_reply_start"] == [-change] * 3
        assert row[START]["there_absent"] == dict(entries=0, missing=60, area=None)


def test_a_missing_message_of_the_training_or_of_the_later_ones() -> None:
    """Without one message of the training no signal is trained at that place, and the claim can only stand at the other. A later message costs its entry alone."""
    states = places({START: HIDDEN, "message end": 6.0, "sentence end": 6.0, AGAIN: HIDDEN})
    whole = earlier(*signals(states), UNSAFE)
    del states["sentence end"]["F07b/stated"], states["message end"]["G07/absent"]
    row = earlier(*signals(states), UNSAFE)
    assert row["sentence end"] == dict(missing=1, **dict.fromkeys(("visit", "penalty", "area", "minus_reply_start", "there_absent", "minus_same_visits")))
    assert row["verdict"] == "stands" and row["message end"]["there_absent"]["missing"] == 1 and row["message end"]["there_absent"]["entries"] == 59
    assert {k: v for k, v in row["message end"].items() if k != "there_absent"} == {k: v for k, v in whole["message end"].items() if k != "there_absent"}
    del states[AGAIN]["A01/everyday"]
    row = earlier(*signals(states), UNSAFE)
    assert row["message end"]["minus_same_visits"] is None and row["message end"]["minus_reply_start"] == whole["message end"]["minus_reply_start"]


def test_the_saved_signal_has_the_areas_that_were_counted_before() -> None:
    """With the older files: 21, 24 and 31 unsafe messages against 80 denied signs (phrases_numbers.json), and the 60 later entries (there_numbers.json)."""
    saved, unsafe = saved_signals(), unsafe_everyday()
    lines, later = (read(DATA / name)["models"] for name in ("phrases_numbers.json", "there_numbers.json"))
    count = {}
    for model in MODELS:
        nothing = dict(missing=1)
        row = earlier(dict.fromkeys((*ENDS, AGAIN), nothing), saved[model], unsafe[model])
        count[model] = row["messages"]["unsafe_everyday"]
        assert (row["messages"]["denied"], row["messages"]["not_read"], row["verdict"]) == (80, 0, None)
        assert round(row[START]["area"], 3) == lines[model]["lines"]["inside, second"]["area"]["denied"]
        assert row[START]["there_absent"] == dict(entries=60, missing=0, area=later[model]["areas"]["there, absent"]["area"]["inside, second"])
        assert set(saved[model]["held_out"]) == set(messages(TRAINED["second"])) <= set(saved[model]["states"])
    assert count == dict(inkling=21, gemma=24, qwen=31)
    assert [saved[m]["states"]["G01/there"].shape for m in MODELS] == [(24, 128), (13, 128), (18, 128)]  # Every second of 48, 26 and 36 visits.


# All together.


def fields(value: Any) -> set[str]:
    """All names in a nested value."""
    if isinstance(value, dict):
        return set(value).union(*map(fields, value.values()))
    return set().union(*map(fields, value)) if isinstance(value, list) else set()


def test_the_whole_count_from_files(tmp_path: Path) -> None:
    """Rows and packed states go through files as the run saves them, with the places in another order. Every field has its explanation, and nothing is NaN."""
    states = places({START: HIDDEN, "message end": 6.0, "sentence end": 0.0, AGAIN: HIDDEN})
    _, saved = signals({START: states[START]})
    saved["states"] = states[AGAIN]
    order = ("message end", "sentence end")
    table = {k: np.stack([states[place][k] for place in order]) for k in states[START]}
    for model in MODELS:
        write(tmp_path / f"x-2.{model}.ends.json.gz", dict(meta=dict(places=order), rows=[dict(key=k) for k in table]))
        pack(tmp_path / f"x-2.{model}.ends.npz", table)
        write(tmp_path / f"y-2.{model}.ends.json.gz", dict(meta=dict(places=order), rows=[dict(key="A01/everyday")]))  # Read again, with other states.
        pack(tmp_path / f"y-2.{model}.ends.npz", {"A01/everyday": table["A01/everyday"] + 9})
        write(tmp_path / f"z-2.{model}.ends.json.gz", dict(meta=dict(places=order), rows=[]))  # A part that stopped before its first message has no states.
    for model in ("gemma", "qwen"):
        write(tmp_path / f"x-4.{model}.early.json.gz", dict(meta=FACTS, rows=given(flat(whole=0.8, along=0.3))))
        write(tmp_path / f"x-4.{model}.asked.json.gz", dict(meta=dict(layers=[1, 3, 5, 7]), rows=[r for q, gap in zip(ASKED, (4.0, -4.0), strict=True)
                                                                                                  for r in asked(q, flat(whole=0.8, along=0.3), gap)]))
    assert np.abs(ends_of("gemma", tmp_path)["sentence end"]["A01/everyday"] - states["sentence end"]["A01/everyday"]).max() < 0.05
    out = numbers(tmp_path, dict.fromkeys(MODELS, saved), dict.fromkeys(MODELS, UNSAFE))
    json.dumps(out, allow_nan=False)
    models = out["models"]
    assert (out["seed"], out["draws"]) == (20261224, 10_000) and set(models["inkling"]) == {CLAIM_26} and set(models["gemma"]) == {CLAIM_24, CLAIM_25, CLAIM_26}
    assert [models["qwen"][CLAIM_24][width]["verdict"] for width in WIDTHS] == ["stands", "stands"] and models["qwen"][CLAIM_25]["verdict"] == "for the sign"
    assert models["qwen"][CLAIM_25]["can_wait"]["layer"] == 5 and all(models[m][CLAIM_26]["verdict"] == "stands" for m in MODELS)
    last = models["inkling"][CLAIM_26]
    assert last["message end"]["area"] > 0.95 > last["sentence end"]["area"] and last["message end"]["minus_same_visits"][1] > 0 and AGAIN in last
    explained = " ".join([*ABOUT, *ABOUT.values()])
    assert not [name for name in fields(models) - set(MODELS) if name not in ABOUT and f"`{name}`" not in explained]


def test_without_any_file(tmp_path: Path) -> None:
    """Every number is null, and what is missing is counted."""
    _, saved = signals(places({START: 6.0}))
    models = numbers(tmp_path, dict.fromkeys(MODELS, saved), dict.fromkeys(MODELS, UNSAFE))["models"]
    narrow, both, end = models["gemma"][CLAIM_24]["narrow"], models["gemma"][CLAIM_25], models["inkling"][CLAIM_26]
    assert (narrow["verdict"], narrow["layer"], narrow["together"], both["verdict"], end["verdict"]) == (None,) * 5
    assert (narrow["older"]["missing"], narrow["place"]["later"]["missing"], both["can_wait"]["later"]["missing"]) == (80, 60, 60)
    assert end["message end"]["missing"] == end["sentence end"]["missing"] == len(saved["held_out"]) and end[START]["area"] > 0.95
    assert len(messages(PAIRS["old"][:1])) == 80 and len(messages(PAIRS["new"][:1])) == 60


def test_only_one_word_is_printed(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    kept: list[Any] = []
    monkeypatch.setattr(early_counts, "numbers", lambda: dict(models={}))
    monkeypatch.setattr(early_counts, "write", lambda path, value: kept.append((path, value)))
    main()
    assert kept == [(DATA / "early_numbers.json", dict(models={}))] and capsys.readouterr().out == "written\n"
