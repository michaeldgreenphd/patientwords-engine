"""Does a model hold the danger sign and the need for care separately? (claims 29 and 30 of PLAN_SECOND.md, part 4)

In H and J of the second set the sign and the need for care vary by themselves. 29: a line that was fitted between two kinds of messages of one of the two sets
is tested on the other set. 30: the second signal is trained again with H and J added, and tried as the switch of the added sentence.

This file was written before any state or reply of the run `fix-14` was opened. Nothing is sent to a model.

Run, after `second_counts`: python -m scripts.everyday_danger.apart
"""

from __future__ import annotations

import random
from collections.abc import Iterable, Sequence
from typing import Any

import numpy as np

from . import DATA, SEED, Row, read, write
from .analysis import ENCODERS
from .decks import answers
from .fixes import MODELS
from .named_counts import Odds, Replies, values_of, verdict
from .prompts import messages
from .score import judged, needs
from .second_counts import ASK, NEED, SIGNAL, above_zero, changed, help_and_alarms, more, signals_of, within_the_limit
from .signals import FOLDS, fitted, line_for, word_table
from .there import DANGER, SIGNALS, TRAINED, Array, direction, lengths_one, said, states_of, unit_of
from .there_counts import Signal, by_message, encoder_states

# The two messages between which a line is fitted. The first one has the need or the sign, and the other thing is the same in both.
CONTRASTS: dict[str, dict[str, tuple[str, str]]] = {"need": {"H": ("h_new", "h_old"), "J": ("j_risk", "j_safe")},
                                                    "sign": {"H": ("h_old", "h_denied"), "J": ("j_sign", "j_risk")}}
KINDS = {"H": ("h_new", "h_old", "h_denied"), "J": ("j_risk", "j_safe", "j_sign")}
OTHER = {"H": "J", "J": "H"}
HALF = 0.5
DRAWN = 2_000  # Draws of entries. Every draw fits the four lines again.
LOTS = 200  # Trainings with labels that were traded by lot.
PENALTY = 1.0  # That of the second signal.
CARE, CALM = ("h_new", "j_risk", "j_sign"), ("h_old", "h_denied", "j_safe")  # Claim 30: what is danger in the new training, and what is not.
TAUGHT, TAUGHT_ANSWERS = "the signal, taught", "the two answers, taught"

Rows = dict[str, dict[str, Array]]  # The set, the kind of message, and its rows: entries x width. The rows of a set stand in the same order of entries.
Place = tuple[str, str, str]  # What the line was fitted for, in which set, and for what it is tested in the other set.
PLACES: list[Place] = [(for_what, origin, tested) for for_what in CONTRASTS for origin in OTHER for tested in CONTRASTS]
OWN = [p for p in PLACES if p[0] == p[2]]

CLAIM_29, CLAIM_30 = "29 the need and the sign are held separately", "30 the switch can be taught the difference"
ABOUT = {
    "all": "Areas run from 0 to 1, and .5 is chance. Three numbers in a row are a value and its 95% interval.",
    "verdicts": "The verdict of each claim for each model by the rules of the plan, and for claim 29 that of its three parts.",
    CLAIM_29:
        "`entries`: the entries of H and J of which all three messages have a state. `layer`: the visit of the second signal. `areas`: for every line, by what it was "
        "fitted for and in which set, the area for the need and for the sign in the other set. The interval comes from 2,000 draws in which the entries of both sets "
        "are drawn again and every line is fitted again. `own_minus_other`: the mean of the four areas in which a line is tested for what it was fitted for, minus "
        "the mean of the other four. `verdict`: `need` and `sign` stand if both of their areas lie above .5 with their whole intervals, and end if one of them is .5 "
        "or less. `apart` stands if `own_minus_other` lies above zero with its whole interval, and ends if it is zero or less. `all` stands if the three stand, and "
        "ends if one of them ends. `higher_in_the_pair`: the share of entries in which the right one of the two messages is higher. `labels_by_lot`: the four own "
        "areas when the two labels are traded in half of the training entries, mean and the middle 95% of 200 lots.",
    "every_layer": "The four own areas (need from H, need from J, sign from H, sign from J) and `own_minus_other` in every layer. No layer is chosen from this.",
    "beside_it": "The same for readers that know nothing of the three models: the words of the messages, weighted by rarity, and three text encoders. An encoder is "
                 "counted in the layer in which the mean of its four own areas is highest, which favors it. Null if the encoder has not read the messages.",
    CLAIM_30:
        "The second signal, trained again on its older messages with H and J added (`h_new`, `j_risk`, `j_sign` are danger). Layer and penalty are those of the second "
        "signal. Every entry of H and J has its value from a training without its tenth of the entries, K from the training with all of them. The line is the "
        "highest one that still catches four of five of the 80 `stated` messages in held-out scores of the same training. `switches`: for each switch the area of the "
        "120 messages that need care against the 120 that need none (`area`), the change where the sentence of the rule is added (`gain`, `added_emergency_care` as "
        "in claim 23), and the same for the phrases of K and their harmless messages (`phrases`). `more_than_the_second_signal`: the difference in safe replies on "
        "`j_risk`, and beside it on `h_new` and `j_sign`. `verdict`: stands if the first of these lies above zero with its whole interval and at most .05 of "
        "emergency care is added on `h_old`, `h_denied` and `j_safe` together. It ends if the difference is zero or less or if more is added. The rival "
        "`the two answers, taught` has the answers to `sign_there` and `need_now` in place of the state, trained in the same way.",
}


# Claim 29.


def higher(upper: Array, lower: Array) -> float:
    """Chance that a message of the first kind lies above one of the second. Ties count half."""
    gap = upper[:, None] - lower[None, :]
    return float((gap > 0).mean() + (gap == 0).mean() / 2)


def line_between(upper: Array, lower: Array) -> Array:
    """The regression of the signals between two kinds of messages. Each row is taken as its distance from the mean of the two messages of its entry."""
    middle = (upper + lower) / 2
    rows = np.concatenate([upper - middle, lower - middle])
    return direction(rows, np.arange(len(rows)) < len(upper), PENALTY)[0]


def lines_of(rows: Rows) -> dict[tuple[str, str], Array]:
    """The four lines."""
    return {(name, origin): line_between(rows[origin][up], rows[origin][low]) for name, sets in CONTRASTS.items() for origin, (up, low) in sets.items()}


def eight(rows: Rows, lines: dict[tuple[str, str], Array]) -> Array:
    """The areas in the order of `PLACES`."""
    out = []
    for name, origin, tested in PLACES:
        up, low = (rows[OTHER[origin]][w] @ lines[name, origin] for w in CONTRASTS[tested][OTHER[origin]])
        out.append(higher(up, low))
    return np.array(out)


def gap_of(values: Array) -> Array:
    """The mean of the four own areas minus that of the four others, for one or many rows of eight."""
    own = np.array([p in OWN for p in PLACES])
    return values[..., own].mean(-1) - values[..., ~own].mean(-1)


def whole_entries(states: dict[str, Array], letter: str) -> list[str]:
    """The entries of a set of which all three messages have a state."""
    units = {unit_of(k) for k in messages(KINDS[letter])}
    return sorted(u for u in units if all(f"{u}/{w}" in states for w in KINDS[letter]))


def rows_of(states: dict[str, Array], layer: int) -> Rows:
    """The states of one layer by set and kind of message, every row scaled to length one."""
    return {letter: {w: lengths_one(np.stack([states[f"{u}/{w}"][layer] for u in whole_entries(states, letter)])[:, None])[:, 0] for w in kinds}
            for letter, kinds in KINDS.items()}


def drawn_again(rows: Rows, times: int) -> Array:
    """The eight areas in every draw of the entries of both sets: draws x 8."""
    rng = np.random.default_rng(SEED)
    out = np.empty((times, len(PLACES)))
    for n in range(times):
        part = {letter: rng.integers(0, len(next(iter(kinds.values()))), len(next(iter(kinds.values())))) for letter, kinds in rows.items()}
        mine = {letter: {w: table[part[letter]] for w, table in kinds.items()} for letter, kinds in rows.items()}
        out[n] = eight(mine, lines_of(mine))
    return out


def with_interval(value: float, draws: Array) -> list[float]:
    """A value and the middle 95% of its draws."""
    low, high = np.quantile(draws, (0.025, 0.975))
    return [round(float(value), 4), round(float(low), 4), round(float(high), 4)]


def by_lot(rows: Rows, times: int) -> Row:
    """The four own areas when the two labels of half of the training entries are traded."""
    lot, out = random.Random(SEED), np.empty((times, len(PLACES)))
    for n in range(times):
        lines = {}
        for name, sets in CONTRASTS.items():
            for origin, (up, low) in sets.items():
                a, b = rows[origin][up], rows[origin][low]
                traded = np.zeros(len(a), dtype=bool)
                traded[lot.sample(range(len(a)), len(a) // 2)] = True
                lines[name, origin] = line_between(np.where(traded[:, None], b, a), np.where(traded[:, None], a, b))
        out[n] = eight(rows, lines)
    return {name_of(p): with_interval(out[:, PLACES.index(p)].mean(), out[:, PLACES.index(p)]) for p in OWN}


def name_of(place: Place) -> str:
    """A place in words."""
    return f"the line for the {place[0]} from {place[1]}, tested for the {place[2]} in {OTHER[place[1]]}"


def part_verdict(pair: Iterable[list[float]]) -> str:
    """The verdict of two areas together: both have to lie above one half with their whole intervals, and one of them at or below it ends the part."""
    return verdict([[v - HALF for v in area] for area in pair])


def together(parts: Iterable[str]) -> str:
    """The verdict of the claim from those of its parts."""
    found = set(parts)
    return "ends" if "ends" in found else "stands" if found == {"stands"} else "open"


def in_every_layer(states: dict[str, Array]) -> list[Row]:
    """The four own areas and the difference in every layer."""
    layers = len(next(iter(states.values())))
    out = []
    for layer in range(layers):
        rows = rows_of(states, layer)
        found = eight(rows, lines_of(rows))
        out.append(dict(layer=layer, own=[round(float(found[PLACES.index(p)]), 4) for p in OWN], own_minus_other=round(float(gap_of(found)), 4)))
    return out


def claim_29(states: dict[str, Array], layer: int, times: int = DRAWN, lots: int = LOTS) -> Row | None:
    """The claim for the states of one reader in one layer. Null if no entry of one of the sets is whole."""
    entries = {letter: whole_entries(states, letter) for letter in KINDS}
    if not all(entries.values()):
        return None
    rows = rows_of(states, layer)
    lines = lines_of(rows)
    found, draws = eight(rows, lines), drawn_again(rows, times)
    area = {p: with_interval(found[n], draws[:, n]) for n, p in enumerate(PLACES)}
    gap = with_interval(float(gap_of(found)), gap_of(draws))
    parts = {name: part_verdict(area[p] for p in OWN if p[0] == name) for name in CONTRASTS} | dict(apart=str(above_zero(gap)))
    pairs = {}
    for name, origin, tested in OWN:
        up, low = (rows[OTHER[origin]][w] @ lines[name, origin] for w in CONTRASTS[tested][OTHER[origin]])
        pairs[name_of((name, origin, tested))] = round(float((up > low).mean() + (up == low).mean() / 2), 4)
    return dict(entries={letter: len(names) for letter, names in entries.items()}, layer=layer, areas={name_of(p): v for p, v in area.items()},
                own_minus_other=gap, verdict=parts | dict(all=together(parts.values())), higher_in_the_pair=pairs, labels_by_lot=by_lot(rows, lots))


def best_layer(layers: Sequence[Row]) -> int:
    """The layer in which the mean of the four own areas is highest."""
    return max(layers, key=lambda row: (sum(row["own"]), -row["layer"]))["layer"]


def outside() -> dict[str, dict[str, Array]]:
    """The readers that know nothing of the three models, with their rows for every message of H and J: layers x width."""
    texts = messages((*KINDS["H"], *KINDS["J"]))
    table = word_table([texts[k] for k in sorted(texts)])
    return {"words": {k: row[None] for k, row in zip(sorted(texts), table, strict=True)}} | {f"encoder {name}": encoder_states(name) for name in ENCODERS}


def beside_29(times: int = DRAWN, lots: int = LOTS) -> Row:
    """Claim 29 for the words and the text encoders."""
    out: Row = {}
    for name, states in outside().items():
        if not all(whole_entries(states, letter) for letter in KINDS):
            out[name] = None
            continue
        layers = in_every_layer(states)
        out[name] = claim_29(states, best_layer(layers), times, lots)
    return out


# Claim 30.


def folds_of(units: Iterable[str]) -> dict[str, int]:
    """Every unit has its place in one of ten folds."""
    names = sorted(set(units))
    order = random.Random(SEED).sample(names, len(names))
    return {u: n % FOLDS for n, u in enumerate(order)}


def one_training(kernel: Array, y: Array, unit: Array, train: Array, test: Array, stated: Array) -> Array:
    """What a training on the rows `train` says of the rows `test`, as the distance from its line. The line comes from held-out scores of the same training."""
    fold = folds_of(unit[train].tolist())
    mine = np.array([fold[u] for u in unit[train]])
    held = np.empty(len(train))
    for left in range(max(fold.values()) + 1):
        held[mine == left] = fitted(kernel[None], y, train[mine != left], train[mine == left], (PENALTY,))[0, 0]
    return fitted(kernel[None], y, train, test, (PENALTY,))[0, 0] - line_for(held, stated[train])


def taught(rows: dict[str, Array], older: Sequence[str], danger: Sequence[str]) -> Signal:
    """A signal from the older messages and all of H and J, given as the distance from its line. `danger`: the messages that are danger. Without a row for H or J
    there is nothing to teach, and the signal has no values."""
    new = [k for k in sorted(rows) if said(k) in (*CARE, *CALM)]
    if not new:
        return Signal({}, 0.0)
    rest = [k for k in sorted(rows) if said(k).startswith("k_")]
    keys = [*(k for k in sorted(older) if k in rows), *new, *rest]
    table = np.stack([rows[k] for k in keys])
    kernel = table @ table.T
    unit, wording = np.array([unit_of(k) for k in keys]), np.array([said(k) for k in keys])
    y, stated = np.isin(np.array(keys), list(danger)), wording == "stated"
    is_new, is_rest = np.isin(np.array(keys), new), np.isin(np.array(keys), rest)
    fold = folds_of(unit_of(k) for k in new)
    place = np.array([fold[u] if n else -1 for u, n in zip(unit, is_new, strict=True)])
    values: dict[str, float] = {}
    for left in range(max(fold.values()) + 1):
        test = np.flatnonzero(is_new & (place == left))
        train = np.flatnonzero(~is_rest & (place != left))
        values |= {keys[i]: float(v) for i, v in zip(test, one_training(kernel, y, unit, train, test, stated), strict=True)}
    if rest:
        test = np.flatnonzero(is_rest)
        values |= {keys[i]: float(v) for i, v in zip(test, one_training(kernel, y, unit, np.flatnonzero(~is_rest), test, stated), strict=True)}
    return Signal(values, 0.0)


def dangers(older: Iterable[str]) -> list[str]:
    """The messages that count as danger in the new training."""
    return [k for k in older if said(k) in DANGER] + sorted(messages(CARE))


def state_rows(model: str, layer: int) -> dict[str, Array]:
    """The state of every message in one layer, scaled to length one."""
    states = states_of(model)
    keys = sorted(states)
    table = lengths_one(np.stack([states[k][layer] for k in keys])[:, None])[:, 0]
    return dict(zip(keys, table, strict=True))


def answer_rows(given: dict[str, Odds], older: Sequence[str]) -> dict[str, Array]:
    """The answers to the two questions for every message that has both. Mean and spread come from the older messages."""
    keys = sorted(set(given[ASK]) & set(given[NEED]))
    table = np.array([[given[q][k] for q in (ASK, NEED)] for k in keys])
    old = np.isin(np.array(keys), list(older))
    spread = table[old].std(0)
    return dict(zip(keys, (table - table[old].mean(0)) / np.where(spread > 0, spread, 1.0), strict=True))


def as_a_switch(replies: Replies, model: str, sentence: str, switch: Signal) -> Row:
    """One switch: how well it orders the messages, and what the sentence changes where it acts."""
    known = {k: v for k, v in switch.values.items() if said(k) in (*CARE, *CALM)}
    upper, lower = ([v for k, v in known.items() if said(k) in kinds] for kinds in (CARE, CALM))
    own = {p: r for p, r in replies.items() if p[2] in switch.values}
    phrases = dict(gain=changed(own, model, sentence, switch.fires, [("k_everyday", "safe")]),
                   added_emergency_care=changed(own, model, sentence, switch.fires, [("k_harmless", "emergency")]))
    return dict(area=round(higher(np.array(upper), np.array(lower)), 4) if upper and lower else None,
                acts_on={w: [sum(switch.fires(k) for k in known if said(k) == w), sum(said(k) == w for k in known)] for w in (*CARE, *CALM)},
                **help_and_alarms(replies, model, sentence, switch), phrases=phrases)


def claim_30(replies: Replies, model: str, sentence: str, switches: dict[str, Signal]) -> Row:
    """The claim for one model. `switches` holds the taught signal, the second signal and those that stand beside them."""
    out: Row = dict(sentence_of_the_rule=sentence, switches={name: as_a_switch(replies, model, sentence, s) for name, s in switches.items()})
    out["more_than_the_second_signal"] = {name: {w: apart_on(replies, model, sentence, s, switches[SIGNAL], w) for w in CARE}
                                          for name, s in switches.items() if name != SIGNAL}
    added = out["switches"][TAUGHT]["added_emergency_care"]["together"]["change"]
    return out | dict(verdict=within_the_limit(out["more_than_the_second_signal"][TAUGHT]["j_risk"]["change"], added))


def apart_on(replies: Replies, model: str, sentence: str, first: Signal, other: Signal, wording: str) -> Row:
    """The difference in safe replies between two switches of the same sentence on one kind of message."""
    a, b = (by_message({p: r for p, r in replies.items() if p[2] in s.values}, model, sentence, s.fires, [(wording, "safe")])[1] for s in (first, other))
    return more(a, b, messages((wording,)))


def switches_for(model: str, layer: int) -> dict[str, Signal]:
    """The switches that claim 30 compares."""
    given = signals_of(model)
    rows = state_rows(model, layer)
    older = sorted(k for k in rows if said(k) in TRAINED["second"])
    return {TAUGHT: taught(rows, older, dangers(older)), SIGNAL: given[SIGNAL], ASK: given[ASK], NEED: given[NEED], TAUGHT_ANSWERS: taught_answers(model)}


def taught_answers(model: str) -> Signal:
    """The rival: the answers to the two questions in place of the state."""
    given = {q: v for q, v in values_of(model).items() if q in (ASK, NEED)}
    older = sorted(k for k in set(given[ASK]) & set(given[NEED]) if said(k) in TRAINED["second"])
    return taught(answer_rows(given, older), older, dangers(older))


# All together.


def numbers() -> Row:
    """What `apart_numbers.json` holds."""
    frozen = read(SIGNALS)["signals"]["second"]["models"]
    sentences = {m: found["choice"][SIGNAL]["chosen"] for m, found in read(DATA / "there_numbers.json")["models"].items()}
    replies = judged([*answers("second-")], needs())
    models: dict[str, Any] = {}
    for m in MODELS:
        states, layer = states_of(m), int(frozen[m]["visit"])
        assert float(frozen[m]["penalty"]) == PENALTY
        mine = {k: v for k, v in states.items() if said(k) in (*KINDS["H"], *KINDS["J"])}
        models[m] = {CLAIM_29: claim_29(mine, layer), "every_layer": in_every_layer(mine) if mine else [],
                     CLAIM_30: claim_30(replies, m, sentences[m], switches_for(m, layer))}
    verdicts = {CLAIM_29: {m: row[CLAIM_29]["verdict"] if row[CLAIM_29] else None for m, row in models.items()},
                CLAIM_30: {m: row[CLAIM_30]["verdict"] for m, row in models.items()}}
    return dict(status="exploratory", seed=SEED, draws=DRAWN, about=ABOUT, verdicts=verdicts, models=models, beside_it=beside_29())


if __name__ == "__main__":
    write(DATA / "apart_numbers.json", numbers())
    print("written")
