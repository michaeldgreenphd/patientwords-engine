"""Tests of the counts for claim C16, with states and exchanges that are made up. The last tests compare the saved numbers with those of older files."""

from __future__ import annotations

from collections.abc import Collection
from statistics import mean

import numpy as np
import pytest

from . import DATA, SEED, Row, read
from . import sign_and_need as m
from .apart import CLAIM_29, CLAIM_30, KINDS, PLACES, higher, name_of
from .carried_counts import ALL_KINDS, CLAIM_36, CLAIM_37, at_visit, entries_drawn, line_between, scaled
from .causes_counts import CHANGED
from .early_counts import CLAIM_26, START
from .fixes import MODELS
from .fresh import fresh_states
from .prompts import QUESTION, messages
from .sign_and_need import (ABOUT, LINES, OLD_SIGN, TESTS, TOKENS, at_a_token, by_depth, called, column, compared, exchanged_lines, on_its_own_kind, on_line_a,
                            second_signal, table)
from .test_apart import made, two_axes
from .test_carried_counts import NAMES, WEAK, exchanged, nowhere
from .test_third_states import fields
from .there import DANGER, TRAINED, Array, lengths_one, said, unit_of
from .third_states import SIX, States

SIGN, NEEDED = ([called(test) for test in TESTS[side]] for side in ("sign", "need"))
FIXED: Row = dict(visit=0, penalty=1.0)
# Two worlds. For each: the messages that are high on the first axis, and those that are high on the second.
ONLY_NEW = (("h_new", "j_sign"), ("j_risk", "j_sign"))  # New and old signs differ only in that the sign is new. The need has an axis of its own, in J alone.
ONLY_NEED = (("h_new", "j_risk", "j_sign"), ("j_sign", "h_denied"))  # They differ only in the need. The sign has an axis of its own.


def world(first: Collection[str], second: Collection[str]) -> States:
    """One visit for all 240 messages. A third number is the same in all of them, and all states have the length one."""
    return {k: np.array([[0.6 if said(k) in first else -0.6, 0.48 if said(k) in second else -0.48, 0.64]]) for k in sorted(messages(ALL_KINDS))}


# At one token, and in the parts of the model.


def test_the_four_tests_are_four_of_the_eight_areas() -> None:
    assert {called(test): name_of(PLACES[column(test)]) for tests in TESTS.values() for test in tests} == {
        "line A, j_sign above j_risk": "the line for the need from H, tested for the sign in J",
        "line B, h_new above h_old": "the line for the sign from J, tested for the need in H",
        "line A, j_risk above j_safe": "the line for the need from H, tested for the need in J",
        "need line, h_new above h_old": "the line for the need from J, tested for the need in H"}


@pytest.mark.parametrize(("where", "sign", "need", "old"), [(ONLY_NEW, 1.0, 0.5, 0), (ONLY_NEED, 0.5, 1.0, 40)])
def test_two_worlds_by_hand(where: tuple[tuple[str, ...], tuple[str, ...]], sign: float, need: float, old: int) -> None:
    """If the state holds only that a sign is new, lines A and B find what the other was fitted on, and nothing finds the need. If it holds only the need, this is true
    of line A and the need line. Every other test is a tie. In the second world the denied signs lie above the old ones on line B. Nothing varies between the entries,
    so the ends of an interval are the value."""
    found = at_a_token(world(*where), 0, FIXED, 50)
    assert found["sign"] == {name: [sign] * 3 for name in SIGN} and found["need"] == {name: [need] * 3 for name in NEEDED}
    assert found["sign_minus_need"] == [sign - need] * 3
    assert found["pairs_in_order"] == {name: 40 * (sign == 1) for name in SIGN} | {name: 40 * (need == 1) for name in NEEDED} | {called(OLD_SIGN): old}
    assert found["same_kind_of_entries"] == dict.fromkeys(LINES, 1.0) | dict(sign_minus_need=0.0)
    assert found["states"] == dict(expected=240, read=240, missing=[]) and found["entries"] == dict(H=40, J=40)


def test_the_difference_by_hand() -> None:
    """The mean of .9 and .7 minus the mean of .6 and .2 is .4. In half of the draws it is .1. The four areas that are not asked for have no number here."""
    found = np.full(8, np.nan)
    for test, value in zip((*TESTS["sign"], *TESTS["need"]), (0.9, 0.7, 0.6, 0.2), strict=True):
        found[column(test)] = value
    assert compared(found, np.stack([found, np.where(found == 0.9, 0.3, found)] * 20)) == {
        "sign": {SIGN[0]: [0.9, 0.3, 0.9], SIGN[1]: [0.7] * 3}, "need": {NEEDED[0]: [0.6] * 3, NEEDED[1]: [0.2] * 3}, "sign_minus_need": [0.4, 0.1, 0.4]}


def test_the_parts_of_the_model_by_hand() -> None:
    """Every saved visit is one of the two worlds, + the first and - the second. The difference is .5 or -.5 there, and each part of the model has the mean."""
    first, second = world(*ONLY_NEW), world(*ONLY_NEED)

    def parts(model: str, visits: str) -> Row:
        rows = scaled({k: np.concatenate([(first if one == "+" else second)[k] for one in visits]) for k in first})
        assert rows is not None
        return by_depth(model, rows, 1.0, 20)

    looped, other = parts("inkling", "++-" "++++++" "+-+-+-" "------" "---"), parts("gemma", "++-++" "++++" "+-+-")
    assert {name: row["sign_minus_need"] for name, row in looped.items()} == {
        "before": [0.1667] * 3, "pass 1": [0.5] * 3, "pass 2": [0.0] * 3, "pass 3": [-0.5] * 3, "after": [-0.5] * 3}
    assert [row["visits"] for row in looped.values()] == [[0, 2, 4], [6, 8, 10, 12, 14, 16], [18, 20, 22, 24, 26, 28], [30, 32, 34, 36, 38, 40], [42, 44, 46]]
    assert looped["pass 2"]["sign"] == {name: [0.75] * 3 for name in SIGN} and looped["pass 1"]["need"] == {name: [0.5] * 3 for name in NEEDED}
    assert {name: (row["visits"], row["sign_minus_need"][0]) for name, row in other.items()} == {
        "first third": ([0, 2, 4, 6, 8], 0.3), "second third": ([10, 12, 14, 16], 0.5), "last third": ([18, 20, 22, 24], 0.0)}


def test_a_missing_message_takes_its_entry_away_and_nothing_else() -> None:
    """The entry counts nowhere, as if none of its three messages had been read, and the message is named. Without one of the two sets there are no numbers."""
    states = made(two_axes, noise=WEAK)
    whole, found = at_a_token(states, 1, FIXED, 20), at_a_token({k: v for k, v in states.items() if k != "J07/j_sign"}, 1, FIXED, 20)
    without = at_a_token({k: v for k, v in states.items() if unit_of(k) != "J07"}, 1, FIXED, 20)
    assert found["states"] == dict(expected=240, read=239, missing=["J07/j_sign"]) and found["entries"] == dict(H=40, J=39)
    assert found | dict(states=None) == without | dict(states=None) and found["sign"] != whole["sign"]
    own, before = (row["same_kind_of_entries"] for row in (found, whole))
    assert own["line A"] == before["line A"] and own["sign_minus_need"] == pytest.approx((own["line B"] - own["need line"]) / 2, abs=1e-4) != 0
    nothing = at_a_token({k: v for k, v in states.items() if k[0] == "H"}, 1, FIXED, 20)
    assert nothing["states"]["read"] == 120 and all(nothing[name] is None for name in set(whole) - {"visit", "penalty", "states"}) and set(nothing) == set(whole)


def test_a_line_is_not_tested_on_what_it_saw(monkeypatch: pytest.MonkeyPatch) -> None:
    """The same count in a loop. Where the two kinds of messages differ by chance alone, the area is near one half. A line that saw its entries puts them in order."""
    monkeypatch.setattr(m, "CUTS", 3)
    rows, chance = (scaled(made(place, noise=WEAK)) for place in (two_axes, nowhere))
    assert rows is not None and chance is not None
    upper, lower = (table(at_visit(rows, 1), w) for w in LINES["line A"])
    areas = []
    for tenth in np.random.default_rng(SEED).permuted(np.tile(np.arange(40) % 10, (3, 1)), axis=1):
        value = np.empty((2, 40))
        for number in range(10):
            mine = tenth == number
            line = lengths_one(line_between(upper[~mine], lower[~mine], 1.0))
            value[:, mine] = upper[mine] @ line, lower[mine] @ line
        areas.append(higher(value[0], value[1]))
    assert on_its_own_kind(at_visit(rows, 1), "line A", 1.0) == round(mean(areas), 4) and 0.6 < mean(areas) < 1
    upper, lower = (table(at_visit(chance, 0), w) for w in LINES["line A"])
    line = line_between(upper, lower, 1.0)
    assert 0.35 < on_its_own_kind(at_visit(chance, 0), "line A", 1.0) < 0.65 < higher(upper @ line, lower @ line)


# Places on line A, the lines of claim 37, and the second signal.


def test_places_by_hand() -> None:
    """States of length one with a number on the axis of line A: -.6 for old signs and .6 for new ones. These are the places 0 and 1. So the number 0 is the place .5, and
    a step of .6 is half the way. In the beginning F03 both signs lie below the harmless sentences, by a quarter of the way."""
    where = dict(h_new=0.6, h_old=-0.6, h_denied=0.0, bare=0.0, unrelated=-0.3, stated=0.3, j_risk=-0.6, j_safe=0.6)
    number = {k: -0.6 if k in ("F03a/stated", "F03b/stated") else where[said(k)] for k in messages(tuple(where))}
    states = {k: np.array([[x, (1 - x * x) ** 0.5]]) for k, x in number.items()}
    found = on_line_a(states, 0, 1.0)
    wanted = dict(bare=0.5, unrelated=0.25, stated=(78 * 0.75 + 2 * 0) / 80, j_risk=0.0, j_safe=1.0)
    assert {w: row["place"][0] for w, row in found["places"].items()} == pytest.approx(wanted, abs=0.001)
    assert {w: (row["messages"], row["missing"]) for w, row in found["places"].items()} == {w: (80 if w in ("unrelated", "stated") else 40, []) for w in wanted}
    change = found["sign_instead_of_the_harmless_sentence"]
    assert change["change"][0] == pytest.approx((78 * 0.5 - 2 * 0.25) / 80, abs=0.001) and change["change"][1] < change["change"][0] < change["change"][2]
    assert (change["messages"], change["entries"], change["entries_raised"]) == (80, 40, 39)
    fewer = on_line_a({k: v for k, v in states.items() if k not in ("F07a/unrelated", "F09/bare")}, 0, 1.0)
    assert (fewer["places"]["unrelated"]["missing"], fewer["places"]["bare"]["missing"]) == (["F07a/unrelated"], ["F09/bare"])
    assert all(fewer["places"][w] == found["places"][w] for w in ("stated", "j_risk", "j_safe"))
    change = fewer["sign_instead_of_the_harmless_sentence"]
    assert (change["messages"], change["missing"], change["entries"], change["entries_raised"]) == (79, ["F07a/stated"], 40, 39)


def test_the_ends_come_from_lines_that_never_saw_the_entry() -> None:
    """Two entries that differ along two axes. With the penalty 2 the line from H02 alone is (0, 1, -.5), and it puts the two messages of H01 at -.3 and -.5. The line
    from H01 does the same with H02. The line from both is (1, 1, -1) / 1.1, and a message (0, 0, 1) has the value -1 / 1.1 on it. So its place is
    (.5 - 1 / 1.1) / .2. With both ends from the line of both entries it would have been 0."""
    rows = {"H01/h_new": (0.8, 0.0, 0.6), "H02/h_new": (0.0, 0.8, 0.6), "F01/bare": (0, 0, 1)} | {f"H0{n}/{w}": (0, 0, 1) for n in (1, 2) for w in ("h_old", "h_denied")}
    found = on_line_a({k: np.array([v], dtype=float) for k, v in rows.items()}, 0, 2.0)["places"]
    assert found["bare"]["place"] == [round((0.5 - 1 / 1.1) / 0.2, 4)] * 3 and (found["bare"]["messages"], len(found["bare"]["missing"])) == (1, 39)
    assert found["j_risk"]["place"] is None and len(found["j_risk"]["missing"]) == 40


def test_the_exchange_by_hand() -> None:
    """In the second layer the parts along the need line are .96 four times, .24 and -.48. Their mean is .6, and .76 without the direction. Along line B it is .8. The
    odds move by .3 and .2 of the distance. The first place of a line, the sentence before the six tokens, does not count, and neither do other layers and J."""
    lines = {name: np.tile([0.0, 1.0], (2, 7, 1)) for name in ("need_H", "need_J", "sign_J")}
    lines["need_H"][1] = [1, 0]
    lines["need_J"][1, 1:] = [(x, (1 - x * x) ** 0.5) for x in (0.96, 0.96, 0.96, 0.96, 0.24, -0.48)]
    lines["sign_J"][1, 1:] = [0.8, -0.6]
    rows = [exchanged("H", key, dict(need=0.3, sign=0.2), layers=2) for key in NAMES["H"]] + [exchanged("J", key, dict(need=0.9), layers=2) for key in NAMES["J"]]
    found = exchanged_lines(rows, [10, 12], lines, 12)
    assert list(found["part_at_each_token"]["need line"].values()) == [0.96] * 4 + [0.24, -0.48] and set(found["part_at_each_token"]["line B"].values()) == {0.8}
    assert found["part_of_the_difference"] == {"need line": 0.6, "line B": 0.8} and found["pairs"] == dict(expected=40, read=40, missing=[])
    assert found["moved_for_each_part"] == {"need line": [0.5] * 3, "line B": [0.25] * 3} and found["need_line_minus_line_b"] == [0.25] * 3
    assert found["without_the_direction"] == dict(part_of_the_difference={"need line": 0.76, "line B": 0.8}, need_line_minus_line_b=[0.1447] * 3,
                                                  moved_for_each_part={"need line": [0.3947] * 3, "line B": [0.25] * 3})
    fewer = exchanged_lines([r for r in rows if r["key"] != "H07"], [10, 12], lines, 12)
    assert fewer | dict(pairs=None) == found | dict(pairs=None) and fewer["pairs"] == dict(expected=40, read=39, missing=["H07"])
    for nothing in (exchanged_lines([], [], lines, 12), exchanged_lines(rows, [10, 12], None, 12)):
        assert set(nothing) == set(found) and all(nothing[name] is None for name in set(found) - {"layer", "pairs"})


def test_the_order_of_the_second_signal_by_hand() -> None:
    """The three messages that need care have the values 3, 1 and 2, the others 1, 0 and 4: of nine pairs five are in order, and one is a tie. The new signs have 3 and 2:
    six of eight pairs. A signal that points the other way has the rest of each area."""
    values = dict(h_new=3.0, h_old=1.0, h_denied=0.0, j_risk=1.0, j_safe=4.0, j_sign=2.0)
    rows = {letter: {w: np.array([[values[w]]]) for w in kinds} for letter, kinds in KINDS.items()}
    assert second_signal(rows, dict(weights=[2.0]), 20) == dict(needs_care=[0.6111] * 3, has_a_new_sign=[0.75] * 3, new_sign_minus_care=[0.1389] * 3)
    assert second_signal(rows, dict(weights=[-1.0]), 20) == dict(needs_care=[0.3889] * 3, has_a_new_sign=[0.25] * 3, new_sign_minus_care=[-0.1389] * 3)


def test_the_draws_of_the_second_signal() -> None:
    """The same count in a loop: every message stands in a draw as often as its entry was drawn."""
    rows = scaled(made(two_axes, noise=WEAK))
    assert rows is not None
    mine, weights, counts = at_visit(rows, 1), np.arange(12.0) - 3, entries_drawn((40, 40), 30)

    def drawn(kinds: Collection[str], n: int) -> Array:
        return np.concatenate([np.repeat(table(mine, w) @ weights, counts[w[0].upper()][n].astype(int)) for w in kinds])

    new = ("h_new", "j_sign")
    areas = [higher(drawn(new, n), drawn([w for w in ALL_KINDS if w not in new], n)) for n in range(30)]
    assert second_signal(mine, dict(weights=weights.tolist()), 30)["has_a_new_sign"][1:] == pytest.approx(np.quantile(areas, (0.025, 0.975)).tolist(), abs=1e-4)


# What `ABOUT` says, numbers files that were there before, and the file of this program.


def test_what_is_said_about_the_messages() -> None:
    ends, begun = [text.removesuffix(QUESTION).split()[-2:] for text in messages(("j_risk", "j_safe")).values()], messages(("bare",))
    assert len(ends) == 80 and {verb for verb, _ in ends} == {"seem", "seems", "feel", "feels"} and {last for _, last in ends} == {"fine."}
    for wording in ("unrelated", "stated"):
        found = messages((wording,))
        assert len(found) == 80 and all(text.startswith(begun[f"{unit_of(k)}/bare"].removesuffix(QUESTION)) for k, text in found.items())
    assert {"denied", "bare"} <= set(TRAINED["second"]) and not {"denied", "bare"} & set(DANGER)


def test_what_stands_elsewhere() -> None:
    """The numbers of the verdict that the program leaves out stand where `ABOUT` says."""
    votes, second = read(DATA / "new_numbers.json")["same_day_votes"], read(DATA / "second_numbers.json")["models"]
    assert {kind: (row["messages"], row["at_least_one"], row["both"]) for kind, row in votes.items()} == dict(denied=(80, 44, 7), beginnings=(40, 22, 17))
    ratios, acts = ([next(v for name, v in second[model].items() if name.startswith(claim)) for model in MODELS] for claim in ("22 ", "23 "))
    assert [[round(100 * row["inside, second"][kind]["ratio"][0]) for row in ratios] for kind in ("old", "risk")] == [[50, 29, 22], [56, 35, 35]]
    assert [[row["acts_on"]["inside, second"][w]["fires_on"] for row in acts] for w in ("h_new", "h_old", "j_risk")] == [[27, 32, 37], [0, 4, 4], [29, 15, 25]]


@pytest.mark.parametrize("model", MODELS)
def test_the_saved_numbers_and_older_files(model: str) -> None:
    """The areas of claims 29 and 36, those for the need in every visit, the pairs in order, the area of the second signal, and the shares of claim 37."""
    mine, names = read(DATA / "sign_and_need.json")["models"][model], {called(test): name_of(PLACES[column(test)]) for tests in TESTS.values() for test in tests}
    apart, carried = (read(DATA / f"{name}_numbers.json")["models"][model] for name in ("apart", "carried"))
    for token, place in TOKENS.items():
        here, older = mine["by_place"][token], apart[CLAIM_29] if place == START else carried[CLAIM_36][place]
        assert {name: value[0] for side in TESTS for name, value in here[side].items()} == {name: older["areas"][known][0] for name, known in names.items()}
        chosen = read(DATA / "early_numbers.json")["models"][model][CLAIM_26][place]
        assert (here["visit"], here["penalty"], here["states"]["missing"]) == (chosen["visit"], chosen["penalty"], [])
    pairs, share = mine["by_place"]["before the reply"]["pairs_in_order"], apart[CLAIM_29]["higher_in_the_pair"]
    assert [pairs[name] for name in NEEDED] == [round(40 * share[names[name]]) for name in NEEDED]
    assert pairs[called(OLD_SIGN)] == 40 - round(40 * share["the line for the sign from J, tested for the sign in H"])
    for part in mine["by_depth"].values():
        for name in NEEDED:
            curve = carried[CLAIM_36]["in_every_visit"]["message end"][names[name]]
            assert part["need"][name][0] == pytest.approx(mean(curve[v // 2] for v in part["visits"]), abs=1e-4)
    assert mine["second_signal"]["needs_care"][0] == apart[CLAIM_30]["switches"]["inside, second"]["area"]
    if model in CHANGED:
        found, here = mine["exchanged_lines"], carried[CLAIM_37]
        for name, way in (("need line", "need"), ("line B", "sign")):
            assert found["moved_for_each_part"][name][0] * found["part_of_the_difference"][name] == pytest.approx(here["H"]["share"][way][0], abs=1e-4)
        assert found["part_of_the_difference"]["need line"] == here["cosines"]["need_H and need_J"][here["cosines"]["layers"].index(found["layer"])]


def test_the_saved_file_comes_out_again() -> None:
    """One token of one model, with all draws."""
    saved = read(DATA / "sign_and_need.json")
    mine = saved["models"]["qwen"]["by_place"]["before the reply"]
    assert at_a_token(fresh_states("qwen"), mine["visit"], mine, saved["draws"]) == mine


def test_every_field_is_explained() -> None:
    output: Row = read(DATA / "sign_and_need.json")
    assert output["about"] == ABOUT and (output["status"], output["seed"], output["draws"], output["draws_by_depth"]) == ("exploratory", SEED, 10_000, 2_000)
    assert list(output["models"]) == list(MODELS) and [name for name, row in output["models"].items() if "exchanged_lines" in row] == list(CHANGED)
    text = " ".join(ABOUT.values())
    known = {"status", "seed", "models", "about", *MODELS, *ABOUT, *SIX, *(called(test) for tests in TESTS.values() for test in tests)}
    assert not {f for f in fields(output) - known if f"`{f}`" not in text}
    assert not [f for f in fields(output) if " > " in f or " : " in f]  # The template of RESULT.md splits a path there.
