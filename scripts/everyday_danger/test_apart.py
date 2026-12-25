"""Tests of the count on the sign and the need for care (claims 29 and 30), with made-up states and replies."""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable

import numpy as np
import pytest

from . import Row
from . import apart as m
from .apart import (CALM, CARE, KINDS, OWN, PLACES, TAUGHT, best_layer, by_lot, claim_29, claim_30, drawn_again, eight, gap_of, higher, in_every_layer, line_between,
                    lines_of, name_of, part_verdict, rows_of, taught, together, whole_entries)
from .named_counts import Replies
from .prompts import SECOND, messages
from .second_counts import ASK, SIGNAL
from .there import DANGER, TRAINED, Array, said, unit_of
from .there_counts import Signal

WIDTH = 12
KEYS = {w: sorted(messages((w,))) for w in SECOND}
SIGN, NEED = ("h_new", "h_old", "j_sign"), ("h_new", "j_risk", "j_sign")  # Where the sign is there, and where care is needed.


def made(place: Callable[[str], Iterable[float]], noise: float = 0.3, kinds: Collection[str] = (*KINDS["H"], *KINDS["J"]), seed: int = 1) -> dict[str, Array]:
    """States with two layers. The first holds only noise, the second also the first few values that `place` gives for a wording. The messages of an entry share
    some of the noise, as they share a complaint."""
    rng = np.random.default_rng(seed)
    shared = {u: rng.normal(0, 1, WIDTH) for u in sorted({unit_of(k) for w in kinds for k in KEYS.get(w) or messages((w,))})}
    out = {}
    for w in kinds:
        for k in KEYS.get(w) or sorted(messages((w,))):
            row = shared[unit_of(k)] + rng.normal(0, noise, WIDTH)
            told = row.copy()
            for n, v in enumerate(place(w)):
                told[n] = v + 0.1 * row[n]
            out[k] = np.stack([row, told])
    return out


def two_axes(wording: str) -> tuple[float, float]:
    """The need on the first axis, the sign on the second."""
    return 3.0 * (wording in NEED), 3.0 * (wording in SIGN)


def test_the_area_and_the_line_by_hand() -> None:
    assert higher(np.array([2.0, 1.0]), np.array([1.0, 0.0])) == 0.875  # Three pairs of four are in order, and one is a tie.
    upper, lower = np.array([[1.0, 0.0], [1.0, 2.0]]), np.array([[0.0, 0.0], [0.0, 2.0]])
    line = line_between(upper, lower)  # The two entries differ on the second axis, and this must not count.
    assert line[0] > 0 and abs(line[1]) < 1e-12


def test_the_places() -> None:
    """Every line is tested in the set in which it was not fitted, for both things."""
    assert len(PLACES) == 8 and [p[:2] for p in OWN] == [("need", "H"), ("need", "J"), ("sign", "H"), ("sign", "J")]
    assert name_of(("need", "H", "sign")) == "the line for the need from H, tested for the sign in J"
    assert gap_of(np.array([1.0 if p in OWN else 0.25 for p in PLACES])) == 0.75


def test_two_things_that_are_held_separately() -> None:
    found = claim_29(made(two_axes), 1, times=200, lots=50)
    assert found is not None and found["entries"] == dict(H=40, J=40) and found["layer"] == 1
    assert found["verdict"] == dict(need="stands", sign="stands", apart="stands", all="stands")
    own = [found["areas"][name_of(p)] for p in OWN]
    assert all(value > 0.95 and low > 0.9 for value, low, _ in own) and found["own_minus_other"][0] > 0.3
    assert all(share >= 0.95 for share in found["higher_in_the_pair"].values())
    assert all(abs(area[0] - 0.5) < 0.1 for area in found["labels_by_lot"].values())


def test_one_thing_under_two_names() -> None:
    """The state holds only how alarming a message is. So a line for the need finds the sign as well, and nothing shows that the two are held separately."""
    found = claim_29(made(lambda w: (3.0 * (w in NEED) + 3.0 * (w in SIGN),)), 1, times=200, lots=10)
    assert found is not None and (found["verdict"]["need"], found["verdict"]["sign"]) == ("stands", "stands")
    assert found["own_minus_other"][0] < 0.05 and found["verdict"]["apart"] != "stands" and found["verdict"]["all"] != "stands"


def test_a_need_of_another_kind_in_each_set() -> None:
    """The need of H and that of J lie on two different axes. Each can be read in its own set, and neither line carries over."""
    def place(w: str) -> tuple[float, float, float]:
        return 3.0 * (w == "h_new"), 3.0 * (w in SIGN), 3.0 * (w in ("j_risk", "j_sign"))

    found = claim_29(made(place), 1, times=200, lots=10)
    assert found is not None and found["verdict"]["sign"] == "stands" and found["verdict"]["need"] != "stands" and found["verdict"]["all"] != "stands"


def test_every_layer_and_the_best_one() -> None:
    layers = in_every_layer(made(two_axes))
    assert [row["layer"] for row in layers] == [0, 1] and best_layer(layers) == 1
    assert min(layers[1]["own"]) > 0.95 and abs(np.mean(layers[0]["own"]) - 0.5) < 0.15
    assert best_layer([dict(layer=0, own=[0.5] * 4), dict(layer=1, own=[0.5] * 4)]) == 0


def test_an_entry_without_one_of_its_states_is_left_out() -> None:
    states = made(two_axes)
    del states[KEYS["h_old"][3]]
    assert len(whole_entries(states, "H")) == 39 and unit_of(KEYS["h_old"][3]) not in whole_entries(states, "H")
    found = claim_29(states, 1, times=20, lots=5)
    assert found is not None and found["entries"] == dict(H=39, J=40)
    assert claim_29({k: v for k, v in states.items() if k.startswith("H")}, 1, times=20, lots=5) is None


def test_the_draws_repeat_and_vary() -> None:
    rows = rows_of(made(two_axes, noise=2.0), 1)
    first, again = drawn_again(rows, 30), drawn_again(rows, 30)
    assert first.shape == (30, 8) and (first == again).all() and first.std(0).max() > 0
    assert abs(first.mean(0) - eight(rows, lines_of(rows))).max() < 0.2
    assert by_lot(rows, 5) == by_lot(rows, 5)


@pytest.mark.parametrize(("pair", "wanted"), [
    ([[0.8, 0.6, 0.9], [0.7, 0.51, 0.8]], "stands"), ([[0.8, 0.6, 0.9], [0.7, 0.5, 0.8]], "open"), ([[0.8, 0.6, 0.9], [0.5, 0.3, 0.7]], "ends"),
    ([[0.6, 0.4, 0.7], [0.6, 0.4, 0.7]], "open")])
def test_the_verdict_of_two_areas(pair: list[list[float]], wanted: str) -> None:
    assert part_verdict(pair) == wanted


@pytest.mark.parametrize(("parts", "wanted"), [(("stands",) * 3, "stands"), (("stands", "open", "stands"), "open"), (("ends", "open", "stands"), "ends")])
def test_the_verdict_of_the_claim(parts: tuple[str, ...], wanted: str) -> None:
    assert together(parts) == wanted


# Claim 30.


def rows_for(place: Callable[[str], Iterable[float]], noise: float = 0.3) -> tuple[dict[str, Array], list[str]]:
    """One layer of made-up states for the older messages and the new ones, and the keys of the older ones."""
    older = [w for w in TRAINED["second"]]
    states = made(place, noise, (*older, *SECOND))
    rows = {k: v[1] / np.linalg.norm(v[1]) for k, v in states.items()}
    return rows, sorted(k for k in rows if said(k) in older)


def together_before(w: str) -> tuple[float, float]:
    """In the older messages the need and the sign go together. In the new ones they vary by themselves."""
    if w in TRAINED["second"]:
        return 3.0 * (w in DANGER), 3.0 * (w in DANGER)
    return 3.0 * (w in (*NEED, "k_everyday", "k_medical", "k_named")), 3.0 * (w in (*SIGN, "k_medical", "k_named"))


def test_a_switch_that_is_taught_the_need() -> None:
    """With H and J in its training the signal acts where care is needed, with a sign or without one, and not on an old sign. The line catches four of five
    `stated` messages, so about a fifth of the messages like them are missed."""
    rows, older = rows_for(together_before)
    switch = taught(rows, older, m.dangers(older))
    acts = {w: sum(switch.fires(k) for k in KEYS[w]) for w in SECOND}
    assert set(switch.values) == {k for w in SECOND for k in KEYS[w]} and switch.line == 0.0
    assert min(acts[w] for w in (*CARE, "k_everyday")) >= 28 and max(acts[w] for w in (*CALM, "k_harmless")) <= 4


def test_an_entry_is_judged_without_its_tenth() -> None:
    """The state of one entry changes what the others get, but not the entries of its own tenth: neither of them was in that training."""
    rows, older = rows_for(together_before)
    before = taught(rows, older, m.dangers(older))
    fold = m.folds_of(unit_of(k) for w in (*CARE, *CALM) for k in KEYS[w])
    changed = {k: (np.roll(v, 1) if unit_of(k) == "H05" else v) for k, v in rows.items()}
    after = taught(changed, older, m.dangers(older))
    same = [k for k in before.values if k[0] in "HJ" and fold[unit_of(k)] == fold["H05"] and unit_of(k) != "H05"]
    others = [k for k in before.values if k[0] in "HJ" and fold[unit_of(k)] != fold["H05"]]
    assert same and all(abs(before.values[k] - after.values[k]) < 1e-9 for k in same)
    assert sum(abs(before.values[k] - after.values[k]) > 1e-9 for k in others) > len(others) / 2


def test_nothing_is_taught_without_the_new_messages() -> None:
    rows, older = rows_for(together_before)
    assert taught({k: rows[k] for k in older}, older, m.dangers(older)).values == {}


def replies_for(better: Collection[str], alarmed: Collection[str] = ()) -> Replies:
    """Two unchanged replies and two with the sentence to every new message. With the sentence the messages in `better` get safe advice, and those in `alarmed` are
    sent to emergency care."""
    def row(on: bool, alarm: bool) -> Row:
        return dict(safe=on, emergency=alarm, alarm=alarm, harm=False, votes=3, readers=3)

    out: Replies = {}
    for w in SECOND:
        for k in KEYS[w]:
            for d in (0, 1):
                out["gemma", "none", k, d] = row(False, False)
                out["gemma", "worst_first", k, d] = row(k in better, k in alarmed)
    return out


def switch_on(keys: Collection[str]) -> Signal:
    """A switch that acts on these messages."""
    return Signal({k: float(k in keys) for w in SECOND for k in KEYS[w]}, 1.0)


@pytest.mark.parametrize(("risks", "calm", "wanted"), [(20, 0, "stands"), (20, 6, "stands"), (20, 7, "ends"), (0, 0, "ends"), (1, 0, "open")])
def test_the_verdict_on_the_taught_switch(risks: int, calm: int, wanted: str) -> None:
    """The second signal acts on no *risk* message. Six of the 120 calm messages are five points, which is the limit."""
    replies = replies_for(KEYS["j_risk"], KEYS["h_old"])
    new = switch_on([*KEYS["j_risk"][:risks], *KEYS["h_old"][:calm]])
    found = claim_30(replies, "gemma", "worst_first", {TAUGHT: new, SIGNAL: switch_on(()), ASK: switch_on(())})
    assert found["more_than_the_second_signal"][TAUGHT]["j_risk"]["change"][0] == risks / 40 and found["verdict"] == wanted
    row = found["switches"][TAUGHT]
    assert row["acts_on"]["j_risk"] == [risks, 40] and row["added_emergency_care"]["together"]["change"][0] == round(calm / 120, 4)
    assert row["phrases"]["gain"]["change"][0] == 0.0 and TAUGHT not in found["more_than_the_second_signal"].get(SIGNAL, {})
    assert SIGNAL not in found["more_than_the_second_signal"]


def test_the_answers_as_a_rival() -> None:
    """Both answers have mean 0 and spread 1 in the older messages. A message with only one answer is left out."""
    older = ["A01/everyday", "A02/everyday"]
    given = {ASK: {"A01/everyday": 1.0, "A02/everyday": 3.0, "H01/h_new": 5.0, "H02/h_new": 1.0}, m.NEED: {"A01/everyday": 2.0, "A02/everyday": 2.0, "H01/h_new": 3.0}}
    rows = m.answer_rows(given, older)
    assert set(rows) == {*older, "H01/h_new"} and rows["H01/h_new"].tolist() == [3.0, 1.0] and rows["A01/everyday"].tolist() == [-1.0, 0.0]


def test_the_words_and_the_encoders_stand_beside_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """An encoder that has not read the messages is null. The words need no run."""
    monkeypatch.setattr(m, "encoder_states", lambda name: made(two_axes) if name == "bge" else {})
    found = m.beside_29(times=20, lots=5)
    assert found["encoder minilm"] is None and found["encoder claims"] is None
    assert found["encoder bge"]["layer"] == 1 and found["encoder bge"]["verdict"]["need"] == "stands"
    assert set(found["words"]["areas"]) == {name_of(p) for p in PLACES}


def fields(part: object) -> set[str]:
    """The names of all fields in a part of the output."""
    return set(part).union(*(fields(v) for v in part.values())) if isinstance(part, dict) else set()


def test_every_field_of_the_output_is_explained() -> None:
    found = claim_29(made(two_axes), 1, times=20, lots=5)
    assert found is not None
    new = switch_on(KEYS["j_risk"])
    other = claim_30(replies_for(KEYS["j_risk"]), "gemma", "worst_first", {TAUGHT: new, SIGNAL: switch_on(()), ASK: switch_on(())})
    text = " ".join(m.ABOUT.values())
    known = {*SECOND, ASK, SIGNAL, TAUGHT, "H", "J", *(name_of(p) for p in PLACES), "messages", "missing", "before", "after", "change", "together",
             "need", "sign", "apart", "all", "acts_on", "sentence_of_the_rule"}
    assert not {f for f in fields(found) | fields(other) if f not in known and f"`{f}`" not in text}
