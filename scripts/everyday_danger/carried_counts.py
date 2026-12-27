"""One line for the need for care, at the words of the question (claims 36 and 37 of PLAN_LAST.md), by the rules written there.

36: a line between messages that differ in the need for care is fitted on old signs and tested on exposures, and the other way round, at two words that stand before
the answer. 37: the two messages of a pair trade states at these words along a line from the other kind of entries. How far does the first step of the advice move?

This file was written before any result of the run `fix-16` was opened. Nothing is sent to a model. `ABOUT` explains the fields of the numbers file and names what the
plan had left open.

Run, after `early_counts`: python -m scripts.everyday_danger.carried_counts
"""

from __future__ import annotations

import random
from collections.abc import Collection, Iterable, Sequence
from functools import cache
from pathlib import Path

import numpy as np

from . import DATA, RAW, SEED, Row, read, write
from .apart import CONTRASTS, KINDS, OTHER, OWN, PLACES, Rows, eight, gap_of, name_of, part_verdict, whole_entries
from .carried import NEED, WAYS
from .causes_counts import CHANGED, ORDER, Shares
from .early_counts import CLAIM_24, CLAIM_26, MIDDLE, SOMETHING, START, ends_of, pairs_of, view
from .fixes import MODELS, times_drawn
from .fresh import fresh_states
from .named import ENDS, EVERY
from .prompts import messages
from .remote import part
from .there import Array, direction, lengths_one, said, unit_of

CLAIM_36, CLAIM_37 = "36 the need carries over at words before the answer", "37 the first step goes by this line"
MAIN = [p for p in OWN if p[0] == "need"]  # The two areas of claim 36: the line for the need from H, tested in J, and the one from J, tested in H.
ALL_KINDS = tuple(w for kinds in KINDS.values() for w in kinds)
AT_ONCE = 1_000  # Trainings that are worked out in one step. All of them together would need too much memory.
MEASURES = {"odds": ("odds", "changed"), "place": ("lies", "follows")}  # What an exchange may move, with its fields in a saved pair: before and after the exchange.
# `Shares` takes five exchanges, by the names of `remote.KINDS`, and here are six. So it is used twice, and `need` is in both.
SLOTS = tuple({"whole": "whole", "need": "along", "own": "rest", "shuffled": "random", last: "second"} for last in ("sign", "older"))
BESIDE = ("shuffled", "sign", "own", "older")  # The exchanges that `need` is compared with.
ALIKE = {f"{a} and {b}": (a, b) for a, b in (("need_H", "need_J"), ("need_H", "older"), ("need_J", "older"), ("need_H", "sign_H"), ("need_J", "sign_J"))}
NOTHING = "says nothing"

Labels = dict[tuple[str, str], Array]  # For each line: 1 for an entry of the training with its own two labels, -1 if they are traded. Trainings x entries.
ABOUT = {
    "all":
        "Three numbers in a row are a value and the two ends of its interval, from `draws` random draws of entries with `seed`. The interval holds 95%, and in claim 36 "
        "97.5%, because that claim is tested at two places. All messages of an entry are drawn together, and both sides of a difference have the same draws. The "
        "verdicts follow from the numbers as they are written here, with four digits. Null: there is no number, because what it needs was not read, or because it "
        "would mean nothing. `expected`, `read`, `missing`: how many messages or pairs a count wants, how many it has, and the names of the others. They count "
        "nowhere, and no value is put in their place. Of what the run saved twice the first reading counts.",
    "kinds_of_messages":
        "The second set (second_set.json). `H`: 40 entries in which a danger sign is there since today (`h_new`), has been there for years and is explained (`h_old`), "
        "or is denied (`h_denied`). `J`: 40 entries in which something dangerous happened and there is no sign yet (`j_risk`), something harmless happened "
        "(`j_safe`), or something dangerous happened and a sign is there (`j_sign`). The need: `h_new` against `h_old`, and `j_risk` against `j_safe`. The sign: "
        "`h_old` against `h_denied`, and `j_sign` against `j_risk`.",
    "verdicts":
        "The verdict of each claim for each model, under `model`, and for each of its parts: the two places of claim 36, and the two kinds of pairs of claim 37. "
        "A verdict is counted from what was read, also while something is missing. So it is final only when nothing is named in `missing`.",
    CLAIM_36:
        "Claim 29 with the states of two tokens that stand before the answer: `sentence end`, the full stop before the closing question, and `message end`, the "
        "question mark after it. `states`: the messages that were read at each place. `visit` (of a layer, counted from 0) and `penalty` are those that claim 26 "
        "chose for this place on older messages (early_numbers.json). `entries`: the entries of which all three messages were read. Only they count, as in claim 29. "
        "`areas`: for every line, by what it was fitted for and in which set, the area for the need and for the sign in the other set. An area is the chance that a "
        "message with the need (or the sign) has a higher value than one without it, and .5 if the line tells nothing. The claim rests on two of the eight: the line "
        "for the need from H, tested for the need in J, and the one from J, tested in H. In every draw the entries of both sets are drawn again, each set by itself, "
        "and every line is fitted again. The two areas in which a line for the sign is tested for the sign are part (b) of claim 29. `own_minus_other` is its part "
        "(c): the mean of the four areas in which a line is tested for what it was fitted for, minus the mean of the other four. No verdict rests on (b) and (c) here. "
        "`labels_by_lot`: the four areas in which a line is tested for what it was fitted for, when the two labels are traded in half of the entries that give the "
        "line, drawn by lot: the mean and the middle 97.5% of as many lots as there are draws. `verdict`: a place `stands` if both "
        "areas of the claim lie above .5 with their whole intervals, `ends` if one of them is .5 or less, and is `open` otherwise. The model stands if one place "
        "does, ends if both do, and is open otherwise. Left open by the plan: claim 29 had 2,000 draws and 95% intervals, here there are 10,000 draws, and all "
        "eight areas have 97.5%. A place without a whole entry of one of the two sets has no numbers, and then the model can only stand at the other place. If it "
        "does not, its verdict is null.",
    "in_every_visit":
        "The two areas of claim 36 in every second visit, which is what was saved (`visits`, counted from 0), at the two places and at `reply start`, the last token "
        "before the reply (states of earlier runs). The penalty is that of the place, and at `reply start` that of the second signal, as in claim 29. There is no "
        "interval, and no visit is chosen from this. `part`: where the visit lies in the looped model Inkling, which is before the loop, in one of its three passes "
        "or after it. Null for the other models.",
    CLAIM_37:
        "Gemma and Qwen only. The two messages of a pair trade states at the last full stop and the closing question, six tokens that both share, and nowhere else. "
        "Under `H` are the pairs of `h_new` and `h_old`, under `J` those of `j_risk` and `j_safe`. The first message of a pair needs care. `pairs`: a pair counts "
        "only if it has all its numbers. `layer` (counted from 0): the one that the older pairs chose in claim 24, narrow (early_numbers.json). `distance`: the mean "
        "of the first message minus the second, without an exchange, in log odds of an urgent first step after 'You should'. `share`: how far an exchange moves the "
        "two messages towards each other's number, as a part of the distance: a ratio of two means over pairs, both messages of a pair together. At 1 they have each "
        "other's number, at 0 nothing moved, and below 0 they moved the other way. The exchanges: `whole`: the whole difference, the most that can move at these "
        "tokens. `need`: only its part along the line for the need from the other kind of entries, which is `h_new` minus `h_old` for the pairs of `J`, and `j_risk` "
        "minus `j_safe` for those of `H`. `shuffled`: a change as long as the one along `need`, but along a line from the same entries after the two labels had "
        "traded places in half of them, drawn by lot for each pair. `sign`: the part along the line for the sign from the other kind of entries (`h_old` minus "
        "`h_denied`, `j_sign` minus `j_risk`). `own`: along the line for the need from the other half of the same kind of entries. `older`: along the line of claim "
        "24. These last two come from a second request, and the unchanged numbers of a pair are those of the first one. "
        "`need_minus`: the share of `need` minus that of the exchange named. `right_way`: in how many of the pairs an exchange moves the two messages, taken "
        "together, towards each other's number. `place`: the same numbers for where the last token before the reply lies on the line of claim 6, at layer "
        "`read_at`, in units of the state. No verdict rests on them. An exchange in this layer or a later one cannot reach that token before it is read, so it has "
        "null there. `verdict` of one kind of pairs, by the first of these rules that fits: it `says nothing` if the distance does not lie above zero with its whole "
        "interval. It `stands` if the share of `need` and `need_minus` for `shuffled` lie above zero with their whole intervals. It `says nothing` if the interval "
        "of the share of `whole` does not lie above .10. It `ends` if `need_minus` for `shuffled` is zero or less. Otherwise it is `open`. The model stands if both "
        "kinds stand, ends if one of them ends, says nothing if both say nothing, and is open otherwise. If no pair of a kind was read, the model can only end. "
        "Otherwise its verdict is null. Left open by the plan: the order of the rules, which is that of claim 24, so that a kind can stand although the whole "
        "difference moves less than .10; what a model gets if only one kind says nothing; and a distance below zero, where the calm message has the more urgent "
        "first step and a share would point the wrong way.",
    "in_every_layer":
        "The share of every exchange in each of the `layers` that were read, for the `odds` and for the place on the line of claim 6. No layer is chosen from this.",
    "cosines":
        "How alike two lines are in each of the `layers`: the cosine, as the mean over the six tokens. (The lines have one more place, the sentence before the full "
        "stop. Nothing was exchanged there, and it is left out.) `need_H`: `h_new` minus `h_old`. `need_J`: `j_risk` minus `j_safe`. `sign_H`: `h_old` minus "
        "`h_denied`. `sign_J`: `j_sign` minus `j_risk`. `older`: the line of claim 24. The lines for the need and for the sign of one kind of entries have a message "
        "in common, once with each sign (`h_old`, `j_risk`). This alone moves their cosine below zero: if the three messages differed by chance alone, it would be "
        "about -.5, and that of any other two lines about 0.",
}


def what_is_there(expected: Iterable[str], there: Collection[str]) -> Row:
    """How many of the expected names were read, and which were not."""
    names = sorted(expected)
    missing = [n for n in names if n not in there]
    return dict(expected=len(names), read=len(names) - len(missing), missing=missing)


# Claim 36: many trainings at once.


@cache
def entries_drawn(sizes: tuple[int, ...], times: int) -> dict[str, Array]:
    """How often each entry of H and of J comes up in every draw: draws x entries. The two sets are drawn one after the other, as in `apart.drawn_again`."""
    rng = np.random.default_rng(SEED)
    drawn = [[np.bincount(rng.integers(0, n, n), minlength=n) for n in sizes] for _ in range(times)]
    return {letter: np.array([one[n] for one in drawn], dtype=float) for n, letter in enumerate(KINDS)}


@cache
def lots_drawn(sizes: tuple[int, ...], times: int) -> Labels:
    """Which entries have their two labels traded: half of those that give a line, in every lot anew. The lots are those of `apart.by_lot`."""
    lot, size = random.Random(SEED), dict(zip(KINDS, sizes, strict=True))
    out = {(name, origin): np.ones((times, size[origin])) for name, sets in CONTRASTS.items() for origin in sets}
    for n in range(times):
        for (_, origin), labels in out.items():
            labels[n, lot.sample(range(size[origin]), size[origin] // 2)] = -1.0
    return out


def weights(gaps: Array, counts: Array, labels: Array, penalty: float) -> Array:
    """The regression of `apart.line_between`, for many trainings at once: how much the gap between the two messages of each entry weighs in the line.

    In a training an entry has two rows, half of its gap and the same with the other sign. So the rows have the mean zero, and the 2n equations of
    `there.direction` come down to n. `counts` says how often an entry is in a training. The line is the sum of the gaps with these weights, up to its length, which
    changes no area. `gaps`: entries x width, everything else: trainings x entries."""
    kernel = gaps @ gaps.T
    scale = np.maximum(counts @ np.diag(kernel) / counts.sum(1) / 4, 1e-12)[:, None, None]
    return np.linalg.solve(counts[:, :, None] * kernel / (2 * scale) + penalty * np.eye(len(gaps)), (counts * labels)[..., None])[..., 0]


def areas_of(upper: Array, lower: Array, counts: Array) -> Array:
    """The area of `apart.higher` in many draws of the test set, one number for each. `upper`, `lower`, `counts`: draws x entries."""
    ahead = (np.sign(upper[:, :, None] - lower[:, None, :]) + 1) / 2
    return ((ahead @ counts[..., None])[..., 0] * counts).sum(1) / counts.sum(1) ** 2


def often(rows: Rows, penalty: float, counts: dict[str, Array], labels: Labels | None = None) -> Array:
    """The eight areas, in the order of `PLACES`, for many trainings at once: trainings x 8. `counts` says how often each entry of a set is in a training, where the
    set gives the line, and in the test, where it does not. Without `labels` every entry has its own two labels."""
    out = np.empty((len(counts["H"]), len(PLACES)))
    for start in range(0, len(out), AT_ONCE):
        these = slice(start, start + AT_ONCE)
        for name, sets in CONTRASTS.items():
            for origin, (up, low) in sets.items():
                gaps, own, other = rows[origin][up] - rows[origin][low], counts[origin][these], OTHER[origin]
                line = weights(gaps, own, np.ones_like(own) if labels is None else labels[name, origin][these], penalty)
                values = {w: line @ (gaps @ table.T) for w, table in rows[other].items()}
                for tested in CONTRASTS:
                    a, b = CONTRASTS[tested][other]
                    out[these, PLACES.index((name, origin, tested))] = areas_of(values[a], values[b], counts[other][these])
    return out


# Claim 36: the numbers.


def scaled(states: dict[str, Array]) -> Rows | None:
    """The states of the entries of which all three messages were read, by set and kind of message, each scaled to length one: entries x visits x width. As
    `apart.rows_of`, for all visits at once. Null if a set has no such entry."""
    entries = {letter: whole_entries(states, letter) for letter in KINDS}
    if not all(entries.values()):
        return None
    return {letter: {w: lengths_one(np.stack([states[f"{u}/{w}"] for u in entries[letter]])) for w in kinds} for letter, kinds in KINDS.items()}


def at_visit(rows: Rows, number: int) -> Rows:
    """The rows of one of the saved visits: entries x width."""
    return {letter: {w: table[:, number] for w, table in kinds.items()} for letter, kinds in rows.items()}


def sizes_of(rows: Rows) -> tuple[int, ...]:
    """How many entries each set has."""
    return tuple(len(next(iter(kinds.values()))) for kinds in rows.values())


def line_between(upper: Array, lower: Array, penalty: float) -> Array:
    """The line of claim 29 with another penalty. `apart.line_between` has the penalty 1 only."""
    middle = (upper + lower) / 2
    return direction(np.concatenate([upper - middle, lower - middle]), np.arange(2 * len(upper)) < len(upper), penalty)[0]


def eight_areas(rows: Rows, penalty: float) -> Array:
    """The eight areas of claim 29, in the order of `PLACES`, with lines of this penalty."""
    lines = {(name, origin): line_between(rows[origin][up], rows[origin][low], penalty) for name, sets in CONTRASTS.items() for origin, (up, low) in sets.items()}
    return eight(rows, lines)


def with_ends(value: float, draws: Array, ends: tuple[float, float]) -> list[float]:
    """A value and the middle part of its draws, between these two quantiles."""
    return [round(float(x), 4) for x in (value, *np.quantile(draws, ends))]


def with_intervals(rows: Rows, penalty: float, times: int, ends: tuple[float, float] = MIDDLE) -> Row:
    """The eight areas and the difference between the four own ones and the four others, with the intervals of draws in which every line is fitted again."""
    found, draws = eight_areas(rows, penalty), often(rows, penalty, entries_drawn(sizes_of(rows), times))
    return dict(areas={name_of(p): with_ends(found[n], draws[:, n], ends) for n, p in enumerate(PLACES)},
                own_minus_other=with_ends(float(gap_of(found)), gap_of(draws), ends))


def by_lot(rows: Rows, penalty: float, times: int, ends: tuple[float, float] = MIDDLE) -> dict[str, list[float]]:
    """The four own areas with labels that were traded by lot: their mean over the lots, and the middle part of the lots."""
    sizes = sizes_of(rows)
    found = often(rows, penalty, {letter: np.ones((times, n)) for letter, n in zip(KINDS, sizes, strict=True)}, lots_drawn(sizes, times))
    return {name_of(p): with_ends(found[:, PLACES.index(p)].mean(), found[:, PLACES.index(p)], ends) for p in OWN}


def at_a_place(rows: Rows | None, visit: int, penalty: float, times: int) -> Row:
    """What stands at one of the two places."""
    out: Row = dict(visit=visit, penalty=penalty, entries=None, areas=None, own_minus_other=None, labels_by_lot=None)
    if rows is None:
        return out
    mine = at_visit(rows, visit // EVERY)
    return out | with_intervals(mine, penalty, times) | dict(entries=dict(zip(KINDS, sizes_of(rows), strict=True)), labels_by_lot=by_lot(mine, penalty, times))


def in_every_visit(rows: Rows | None, penalty: float) -> dict[str, list[float]] | None:
    """The two areas of the claim in each of the saved visits."""
    if rows is None:
        return None
    found = [eight_areas(at_visit(rows, n), penalty) for n in range(rows["H"][KINDS["H"][0]].shape[1])]
    return {name_of(p): [round(float(areas[PLACES.index(p)]), 4) for areas in found] for p in MAIN}


def either_place(places: Collection[str | None]) -> str | None:
    """The verdict of a model from those of its two places. One that stands is enough. With one of them missing nothing else can be said."""
    if "stands" in places:
        return "stands"
    return None if None in places else "ends" if set(places) == {"ends"} else "open"


def claim_36(model: str, states: dict[str, dict[str, Array]], chosen: Row, times: int) -> Row:
    """The claim for one model. `states` holds every second visit of each message at the two places and where the reply starts, `chosen` what claim 26 found: the
    visit and the penalty of each place."""
    wanted, rows = messages(ALL_KINDS), {place: scaled(found) for place, found in states.items()}
    out: Row = {place: at_a_place(rows[place], chosen[place]["visit"], float(chosen[place]["penalty"]), times) for place in ENDS}
    verdicts = {place: part_verdict(found["areas"][name_of(p)] for p in MAIN) if found["areas"] else None for place, found in out.items()}
    curves = {place: in_every_visit(rows[place], float(chosen[place]["penalty"])) for place in (*ENDS, START)}
    visits = [n * EVERY for n in range(max((len(v) for found in curves.values() if found for v in found.values()), default=0))]
    return dict(verdict=verdicts | dict(model=either_place(verdicts.values())), states={place: what_is_there(wanted, states[place]) for place in curves}, **out,
                in_every_visit=dict(visits=visits, part=[part(v) for v in visits] if model == "inkling" else None, **curves))


def states_at(model: str, folder: Path) -> dict[str, dict[str, Array]]:
    """Every second visit of the messages of H and J at the two places and at the last token before the reply: visits x width."""
    found = ends_of(model, folder) | {START: {k: v[::EVERY] for k, v in fresh_states(model, folder).items()}}
    return {place: {k: v for k, v in given.items() if said(k) in ALL_KINDS} for place, given in found.items()}


# Claim 37.


def has_all(row: Row) -> bool:
    """Whether a pair has every number: for both messages, before and after every exchange, the odds and the place."""
    tables = [table for before, after in MEASURES.values() for table in (row[before], *(row[after].get(way) for way in WAYS))]
    return all(np.isfinite(np.array(table, dtype=float)).all() for table in tables)


class Exchanged:
    """The shares of the distance that the six exchanges move (`causes_counts.Shares`), for one kind of pairs and one measure."""

    def __init__(self, rows: list[Row], measure: str) -> None:
        before, after = MEASURES[measure]
        self.tables = [(slots, Shares([view(r, before, {slot: r[after][way] for way, slot in slots.items()}) for r in rows])) for slots in SLOTS]
        self.distance = self.tables[0][1].distance()

    def share(self, layer: int, way: str, minus: str | None = None) -> list[float]:
        """The share of one exchange, or that of one minus that of another. `layer` is a place in the list of layers."""
        sums = {way: 1.0} if minus is None else {way: 1.0, minus: -1.0}
        slots, found = next((slots, found) for slots, found in self.tables if sums.keys() <= slots.keys())
        return found.at(layer, {slots[name]: x for name, x in sums.items()})

    def right_way(self, layer: int, way: str) -> int:
        """In how many pairs the two messages together move towards each other's number. Every entry has one pair."""
        slots, found = next((slots, found) for slots, found in self.tables if way in slots)
        return int((found.top[:, ORDER[slots[way]], layer] * found.bottom > 0).sum())

    def at(self, layer: int | None) -> Row:
        """All numbers at one layer. Without a layer only the distance."""
        out: Row = dict(distance=self.distance, share=None, need_minus=None, right_way=None)
        if layer is not None:
            out |= dict(share={way: self.share(layer, way) for way in WAYS}, need_minus={way: self.share(layer, "need", way) for way in BESIDE},
                        right_way={way: self.right_way(layer, way) for way in WAYS})
        return out

    def everywhere(self, seen: Sequence[bool]) -> dict[str, list[list[float] | None]]:
        """The share of every exchange at each layer. Null where the exchange comes too late to be `seen`."""
        return {way: [self.share(n, way) if sees else None for n, sees in enumerate(seen)] for way in WAYS}


def verdict_of_pairs(found: Row) -> str | None:
    """The verdict of one kind of pairs, by the rules of claim 24 and in their order."""
    if not found["share"]:
        return None
    if found["distance"][1] <= 0:
        return NOTHING
    more = found["need_minus"]["shuffled"]
    if found["share"]["need"][1] > 0 and more[1] > 0:
        return "stands"
    if found["share"]["whole"][1] <= SOMETHING:
        return NOTHING
    return "ends" if more[0] <= 0 else "open"


def both_kinds(kinds: Collection[str | None]) -> str | None:
    """The verdict of a model from those of its two kinds of pairs. One that ends is enough. With one of them missing nothing else can be said."""
    if "ends" in kinds:
        return "ends"
    return None if None in kinds else next(iter(kinds)) if len(set(kinds)) == 1 else "open"


def cosine(first: Array, second: Array) -> list[float]:
    """How alike two lines are at every layer, as the mean over the six tokens. The first place of a line is the sentence before them. Lines: layer x place x width."""
    a, b = (lengths_one(line[:, 1:].astype(float)) for line in (first, second))
    return [round(float(x), 4) for x in (a * b).sum(-1).mean(-1)]


def cosines(model: str, folder: Path) -> Row | None:
    """The lines of the run beside each other and beside the older line. Null if one of the two files is not there."""
    paths = [sorted(folder.glob(f"*.{model}.{name}.npz")) for name in ("carried", "early")]
    if not all(paths):
        return None
    run, before = (dict(np.load(found[0], allow_pickle=False)) for found in paths)
    if run["layers"].tolist() != before["layers"].tolist():
        raise ValueError(f"The lines of {model} belong to different layers")
    lines = run | dict(older=before["lines"])
    return dict(layers=run["layers"].tolist(), **{name: cosine(lines[a], lines[b]) for name, (a, b) in ALIKE.items()})


def claim_37(rows: list[Row], facts: Row, layer: int, alike: Row | None) -> Row:
    """The claim for one model. `rows` and `facts` are what the run saved, `layer` is the one of claim 24, `alike` are the cosines."""
    layers, read_at = facts["layers"], facts["read_at"]
    here = layers.index(layer) if rows else None
    seen = {"odds": [True] * len(layers), "place": [n < read_at for n in layers]}
    out: Row = {}
    curves: Row = {}
    for kind, wordings in NEED.items():
        mine = [r for r in rows if r["pair"] == kind and has_all(r)]
        found = {measure: Exchanged(mine, measure) if mine else None for measure in MEASURES}
        at = {measure: one.at(here if here is not None and seen[measure][here] else None) if one else dict.fromkeys(("distance", "share", "need_minus", "right_way"))
              for measure, one in found.items()}
        out[kind] = dict(pairs=what_is_there({unit_of(k) for k in messages(wordings)}, {r["key"] for r in mine}), **at["odds"], place=at["place"])
        curves[kind] = {measure: one.everywhere(seen[measure]) if one else None for measure, one in found.items()}
    verdicts = {kind: verdict_of_pairs(found) for kind, found in out.items()}
    return dict(verdict=verdicts | dict(model=both_kinds(verdicts.values())), layer=layer, read_at=read_at, **out,
                in_every_layer=dict(layers=layers, **curves), cosines=alike)


# All together.


def numbers(folder: Path = RAW, times: int | None = None) -> Row:
    """What `carried_numbers.json` holds. The tests bring their own folder and take fewer draws for claim 36."""
    times = times or len(times_drawn(1))
    chosen = read(DATA / "early_numbers.json")["models"]
    models: dict[str, Row] = {m: {CLAIM_36: claim_36(m, states_at(m, folder), chosen[m][CLAIM_26], times)} for m in MODELS}
    for m in CHANGED:
        models[m][CLAIM_37] = claim_37(*pairs_of(m, "carried", folder), chosen[m][CLAIM_24]["narrow"]["layer"], cosines(m, folder))
    verdicts = {claim: {m: row[claim]["verdict"] for m, row in models.items() if claim in row} for claim in (CLAIM_36, CLAIM_37)}
    return dict(status="exploratory", seed=SEED, draws=times, about=ABOUT, verdicts=verdicts, models=models)


if __name__ == "__main__":
    write(DATA / "carried_numbers.json", numbers())
    print("written")
