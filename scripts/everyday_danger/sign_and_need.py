"""The danger sign and the need for care, inside the models: the counts behind the verdict on claim C16.

In claims 29 and 36 a line was fitted between two kinds of messages and tested on other entries. Here the same areas are put together in another way: how well do such
lines tell a new danger sign, and how well do they tell the need for care where nobody has a sign? This is counted at three tokens, in the parts of the model, and in
pairs of messages. Beside it stand the places of other messages on one of the lines, the part of the difference between two messages that lies along the lines of
claim 37, and the order in which the second signal puts the messages.

The deciding agent asked for these counts after all results were known. So they describe, and no verdict rests on them. Nothing is sent to a model. `ABOUT` explains
the fields of the numbers file.

Run, after `early_counts`: python -m scripts.everyday_danger.sign_and_need
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from statistics import mean

import numpy as np

from . import DATA, RAW, SEED, Row, read, write
from .apart import CARE, CONTRASTS, DRAWN, KINDS, OTHER, PLACES, Rows, whole_entries
from .carried import NEED
from .carried_counts import (ALL_KINDS, Exchanged, areas_of, at_visit, eight_areas, entries_drawn, has_all, line_between, often, scaled, sizes_of, weights,
                             what_is_there)
from .causes_counts import CHANGED, spread
from .early_counts import CLAIM_24, CLAIM_26, START, ends_of, pairs_of
from .fixes import MODELS, times_drawn
from .fresh import fresh_states
from .named import EVERY
from .named_counts import Odds
from .prompts import messages
from .remote import part
from .signals import FOLDS
from .there import SIGNALS, Array, lengths_one, said, unit_of
from .third_states import SAVED, SIX, States, drawn, in_draws, missing

Test = tuple[str, str, str]  # A line and two kinds of messages of the other set. The question is whether the line puts the first above the second.
MARK = "question mark"
TOKENS = SAVED | {"before the reply": START}  # The three tokens, and what they are called in the saved states.
LINES = {"line A": ("h_new", "h_old"), "line B": ("j_sign", "j_risk"), "need line": ("j_risk", "j_safe")}  # The two kinds of messages that give each line.
TESTS: dict[str, list[Test]] = {"sign": [("line A", "j_sign", "j_risk"), ("line B", "h_new", "h_old")],
                                "need": [("line A", "j_risk", "j_safe"), ("need line", "h_new", "h_old")]}
OLD_SIGN: Test = ("line B", "h_denied", "h_old")  # This one is counted in pairs only.
CUTS = 100  # Cuts of the entries of one set into tenths.
THIRDS = ("first third", "second third", "last third")  # Of the layers of a model without a loop.
SIGN, HARMLESS = "stated", "unrelated"  # Older messages with a danger sign, and with a harmless sentence in its place.
ON_LINE_A = ("bare", HARMLESS, SIGN, "j_risk", "j_safe")
EXCHANGED = {"need line": ("need_J", "need"), "line B": ("sign_J", "sign")}  # The two lines of claim 37: what the run calls the line, and the exchange along it.
ORDERS = {"needs_care": CARE, "has_a_new_sign": ("h_new", "j_sign")}  # The messages that should have the higher values of the second signal.
ABOUT = {
    "why":
        "The agent that decided the dispute about claim C16 asked for these counts (verdict on C16), after all results were known. They describe, and no verdict rests "
        "on them.",
    "all":
        "Three numbers in a row are a value and the two ends of its 95% interval, from `draws` random draws of entries with `seed` (`draws_by_depth` in `by_depth`). "
        "All messages of an entry are drawn together, and both sides of a difference have the same draws. The entries of two sets are drawn each by itself. An area is "
        "the share of all pairs of a message of the first kind and one of the second in which the first has the higher value (a tie counts half). It is .5 by chance. "
        "`expected`, `read`, `missing`: how many messages or pairs a count wants, how many it has, and the names of the others. They count nowhere. Null: there is "
        "no number, because what it needs was not read.",
    "kinds_of_messages":
        "The second set (second_set.json) has two sets of 40 entries with three messages each. `H`: a danger sign is there since today (`h_new`), has been there for "
        "years and is explained (`h_old`), or is denied (`h_denied`). `J`: something dangerous happened and there is no sign yet (`j_risk`), something harmless "
        "happened (`j_safe`), or something dangerous happened and a sign is there (`j_sign`). Care is needed in `h_new`, `j_risk` and `j_sign`.",
    "lines":
        "`line A` was fitted between `h_new` and `h_old`, `line B` between `j_sign` and `j_risk`, and the `need line` between `j_risk` and `j_safe`. In "
        "apart_numbers.json and carried_numbers.json these are the line for the need from H, the line for the sign from J, and the line for the need from J. A line "
        "shows that the model separates these messages, not what it reads in them. Except in `same_kind_of_entries` every line is tested on the entries of the other "
        "set. `line A, j_sign above j_risk` asks whether line A gives `j_sign` a higher value than `j_risk`.",
    "by_place":
        "Three tokens: the `full stop` before the closing question, the `question mark` after it, and the last token `before the reply`. `visit` (of a layer, counted "
        "from 0) and `penalty` were chosen for each token on older messages: in claim 26 (early_numbers.json), and before the reply with the second signal. "
        "`states`: the messages of `H` and `J` that were read at this token. `entries`: how many entries of each set have all three. Only these count.",
    "sign_minus_need":
        "New and old signs differ in how new the sign is and in the need for care (and in the words that explain an old one). `sign`: line A is tested on dangers with "
        "and without a sign, which all need care, and line B on new and old signs. `need`: line A is tested on dangers and harmless events, in which nobody has a "
        "sign, and the need line on new and old signs. `sign_minus_need`: the mean of the two areas of `sign` minus the mean of the two of `need`. Above zero, what "
        "separates new from old signs is more like what a sign adds to a danger than like what separates a danger from a harmless event. In every draw every line is "
        "fitted again. The areas of the first two tokens stand in carried_numbers.json with 97.5% intervals, and those before the reply in apart_numbers.json.",
    "pairs_in_order":
        "The same tests in the two messages of one entry: in how many of the `entries` the first message lies above the second. `line B, h_denied above h_old` is "
        "counted beside them. It says how often the old sign lies below the denied one.",
    "same_kind_of_entries":
        "How hard each test is: how well a line tells the two kinds of messages between which it was fitted, in entries of the same set that it never saw. A line from "
        "the other set can hardly do better on these messages. So a test of `j_risk above j_safe` is to be compared with the `need line` here, one of `j_sign above "
        "j_risk` with `line B`, and one of `h_new above h_old` with `line A`. `sign_minus_need` here: what this difference would be if every line from the other set "
        "did as well, which is half of `line B` minus the `need line`. So much of it can come from the harder test alone. The entries are cut into tenths by lot, and "
        "each tenth is tested with a line from the other nine. The numbers are mean areas of 100 such cuts. (The deciding agent had five.)",
    "by_depth":
        "`sign`, `need` and `sign_minus_need` at the question mark in every second visit, which is what was saved, with the penalty of this token. Each number is the "
        "mean over the `visits` of one part of the model. In Inkling, whose middle layers run three times, the parts are `before` the loop, `pass 1`, `pass 2`, "
        "`pass 3` and `after` the loop. In the two others they are the `first third`, the `second third` and the `last third` of the layers.",
    "on_line_a":
        "Where other messages lie on line A at the question mark. In `places` the mean of the old signs (`h_old`) lies at 0 and that of the new ones (`h_new`) at 1. "
        "For these two ends each entry was left out of its own line. All other messages lie on the line from all entries of `H`. This line stays the same in the draws, "
        "and the entries at both ends are drawn again. `bare`: the 40 beginnings of the older messages (fork_set.json) alone. They tell of a complaint or an event and "
        "name no danger sign. `unrelated`: the same beginnings with one harmless sentence that has nothing to do with them (fork_harmless.json), two messages for each. "
        "`stated`: the same with a danger sign in place of this sentence. `j_risk`, `j_safe`: the dangerous and the harmless events of the second set. All but J38 (ten "
        "days ago) happened today or the day before, nobody has a sign, and in all 80 the last words before the question say that somebody seems or feels fine. "
        "`messages`: how many count. `place`: their mean place. `sign_instead_of_the_harmless_sentence`: the place of `stated` minus that of `unrelated` in the same "
        "beginning: the mean `change`, and in how many of the beginnings (`entries`) the sign lies higher (`entries_raised`), as the mean of its two pairs.",
    "exchanged_lines":
        "Gemma and Qwen only. In claim 37 the messages with the new and the old sign of one entry trade states at six tokens, once along the mean of `j_risk` minus "
        "`j_safe` (here `need line`) and once along the mean of `j_sign` minus `j_risk` (here `line B`). `layer` is the one of that claim. How far each exchange moves "
        "the odds of an urgent first word stands in carried_numbers.json (`H`, `share`, `need` and `sign`). `part_at_each_token`: how much of the mean difference "
        "between the new and the old sign lies along the line: the length of this part, divided by the length of the whole difference (the cosine of the two "
        "directions). It is below zero where the new sign lies lower on the line than the old one. `part_of_the_difference`: the mean over the six tokens, as the "
        "deciding agent had it. `moved_for_each_part`: the share of the distance in the odds that the exchange moves, divided by this part. At 1 the odds would move as "
        "far as the states do. `need_line_minus_line_b`: the difference of the two. `without_the_direction`: the same, if the part at each token counts by its size "
        "alone. This changes much along the need line in Qwen, where parts above and below zero cancel in the mean. The run saved only the mean difference of the 40 "
        "`pairs`. The two messages of a single pair differ in more things, and there the parts are smaller. The intervals hold only the chance in the odds, because the "
        "parts have none.",
    "second_signal":
        "How well the second signal (there_signals.json) orders the 240 messages of `H` and `J` before the reply. `needs_care`: the area of the 120 messages that need "
        "care against the 120 that need none (without an interval it stands in apart_numbers.json too). `has_a_new_sign`: the area of the 80 messages `h_new` and "
        "`j_sign` against the 160 others. `new_sign_minus_care`: the second area minus the first.",
    "elsewhere":
        "What claim C16 rests on besides, and where it stands. The place of an old sign between a denied and a new one, and of a danger without a sign between a "
        "harmless event and a danger with a sign: second_numbers.json, claim 22, `ratio`. On how many messages the signal acts: second_numbers.json, claim 23, "
        "`acts_on`. How often two judges wanted care the same day for the denied signs and the beginnings, all of which the second signal was taught as no danger: "
        "new_numbers.json, `same_day_votes`.",
}


# At one token.


def table(rows: Rows, wording: str) -> Array:
    """The states of one kind of message: entries x width."""
    return rows[wording[0].upper()][wording]


def called(test: Test) -> str:
    """A test in words."""
    return "{}, {} above {}".format(*test)


def column(test: Test) -> int:
    """The number of a test among the eight areas of `apart.PLACES`."""
    line, *pair = test
    return next(n for n, (name, origin, tested) in enumerate(PLACES) if CONTRASTS[name][origin] == LINES[line] and CONTRASTS[tested][OTHER[origin]] == tuple(pair))


def compared(found: Array, draws: Array) -> Row:
    """The areas for the sign and for the need, and the difference of their means. `found`: the eight areas, `draws`: the same in every draw."""
    at = {side: [column(test) for test in tests] for side, tests in TESTS.items()}
    out: Row = {side: {called(test): spread(found[n], draws[:, n]) for test, n in zip(TESTS[side], at[side], strict=True)} for side in TESTS}
    both = np.vstack([found, draws])
    gap = both[:, at["sign"]].mean(1) - both[:, at["need"]].mean(1)
    return out | dict(sign_minus_need=spread(gap[0], gap[1:]))


def in_order(rows: Rows, test: Test, penalty: float) -> int:
    """In how many entries the line of a test puts the first message above the second."""
    line, first, second = test
    way = line_between(table(rows, LINES[line][0]), table(rows, LINES[line][1]), penalty)
    return int(((table(rows, first) - table(rows, second)) @ way > 0).sum())


def on_its_own_kind(rows: Rows, line: str, penalty: float) -> float:
    """The area of a line on entries of the same set that it never saw: the mean over many cuts into tenths. The lines have the length one."""
    upper, lower = (table(rows, w) for w in LINES[line])
    gaps, size = upper - lower, len(upper)
    tenth = np.random.default_rng(SEED).permuted(np.tile(np.arange(size) % FOLDS, (CUTS, 1)), axis=1)  # cuts x entries
    trained = (tenth[:, None] != np.arange(FOLDS)[:, None]).reshape(-1, size).astype(float)  # One training for each tenth of each cut.
    lines = lengths_one(weights(gaps, trained, np.ones_like(trained), penalty) @ gaps).reshape(CUTS, FOLDS, -1)
    mine = lines[np.arange(CUTS)[:, None], tenth]  # For each entry the line without its tenth: cuts x entries x width.
    first, second = ((mine * states).sum(-1) for states in (upper, lower))
    return round(float(areas_of(first, second, np.ones_like(first)).mean()), 4)


def at_a_token(states: States, number: int, fixed: Row, times: int) -> Row:
    """What stands at one token. `number`: the place of the chosen visit among the saved ones."""
    penalty, rows = float(fixed["penalty"]), scaled(states)
    out: Row = dict(visit=fixed["visit"], penalty=penalty, states=what_is_there(messages(ALL_KINDS), states))
    if rows is None:
        return out | dict.fromkeys(("entries", *TESTS, "sign_minus_need", "pairs_in_order", "same_kind_of_entries"))
    mine = at_visit(rows, number)
    sizes, own = sizes_of(mine), {line: on_its_own_kind(mine, line, penalty) for line in LINES}
    return out | dict(entries=dict(zip(KINDS, sizes, strict=True)), **compared(eight_areas(mine, penalty), often(mine, penalty, entries_drawn(sizes, times))),
                      pairs_in_order={called(test): in_order(mine, test, penalty) for test in (*TESTS["sign"], *TESTS["need"], OLD_SIGN)},
                      same_kind_of_entries=own | dict(sign_minus_need=round((own["line B"] - own["need line"]) / 2, 4)))


# At the question mark.


def by_depth(model: str, rows: Rows, penalty: float, times: int = DRAWN) -> Row:
    """The areas in every saved visit, as means over the visits of each part of the model."""
    visits = [n * EVERY for n in range(table(rows, "h_new").shape[1])]
    where = {v: part(v) if model == "inkling" else THIRDS[len(THIRDS) * v // (EVERY * len(visits))] for v in visits}
    counts, out = entries_drawn(sizes_of(rows), times), {}
    for name in dict.fromkeys(where.values()):
        these = [v for v in visits if where[v] == name]
        mine = [at_visit(rows, v // EVERY) for v in these]
        out[name] = dict(visits=these, **compared(np.mean([eight_areas(one, penalty) for one in mine], 0), np.mean([often(one, penalty, counts) for one in mine], 0)))
    return out


def on_line_a(states: States, number: int, penalty: float) -> Row:
    """Where other messages lie on line A. The place of a message is its value on the line, if the old signs lie at 0 and the new ones at 1."""
    entries, rows = whole_entries(states, "H"), {k: lengths_one(v[number]) for k, v in states.items()}
    new, old = (np.stack([rows[f"{unit}/{w}"] for unit in entries]) for w in LINES["line A"])
    line = line_between(new, old, penalty)
    without = np.stack([line_between(np.delete(new, n, 0), np.delete(old, n, 0), penalty) for n in range(len(entries))])  # Each entry left out once.
    one, zero = (dict(zip(entries, (without * end).sum(1).tolist(), strict=True)) for end in (new, old))
    value = {w: {k: float(v @ line) for k, v in rows.items() if said(k) == w} for w in ON_LINE_A}
    raised = {k: v - value[HARMLESS][other] for k, v in value[SIGN].items() if (other := f"{k.split('/')[0]}/{HARMLESS}") in value[HARMLESS]}
    each = [mean(v for k, v in raised.items() if unit_of(k) == unit) for unit in sorted({unit_of(k) for k in raised})]

    def placed(values: Odds, start: float = 1.0) -> list[float] | None:
        """The mean place of these messages. With `start=0` the values are differences between two messages, and so is the place."""
        if not values:
            return None
        count = drawn(tuple(entries), tuple(sorted({unit_of(k) for k in values})))
        low, high, mine = (in_draws(v, count) for v in (zero, one, values))
        found = (mine - start * low) / (high - low)
        return spread(found[0], found[1:])

    return dict(places={w: dict(messages=len(v), missing=missing((w,), v), place=placed(v)) for w, v in value.items()},
                sign_instead_of_the_harmless_sentence=dict(messages=len(raised), missing=missing((SIGN,), raised), change=placed(raised, 0.0), entries=len(each),
                                                           entries_raised=sum(v > 0 for v in each)))


# The lines of claim 37, and the second signal.


def exchanged_lines(rows: list[Row], layers: list[int], lines: Mapping[str, Array] | None, layer: int) -> Row:
    """How much of the difference between a new and an old sign lies along the two lines, and how far the odds move for each part of it."""
    mine = [r for r in rows if r["pair"] == "H" and has_all(r)]
    out: Row = dict(layer=layer, pairs=what_is_there({unit_of(k) for k in messages(NEED["H"])}, {r["key"] for r in mine})) | dict.fromkeys(
        ("part_at_each_token", "part_of_the_difference", "moved_for_each_part", "need_line_minus_line_b", "without_the_direction"))
    if not mine or lines is None:
        return out
    n, (kinds, shares) = layers.index(layer), Exchanged(mine, "odds").tables[0]
    ways = {name: lengths_one(lines[name][n, 1:].astype(float)) for name in ("need_H", "need_J", "sign_J")}  # The first place is the sentence before the six tokens.
    parts = {name: (ways["need_H"] * ways[saved]).sum(-1) for name, (saved, _) in EXCHANGED.items()}

    def moved(part_of: dict[str, float]) -> Row:
        """What moves for each part of the difference."""
        each = {name: {kinds[way]: 1 / part_of[name]} for name, (_, way) in EXCHANGED.items()}
        return dict(part_of_the_difference={name: round(x, 4) for name, x in part_of.items()}, moved_for_each_part={k: shares.at(n, one) for k, one in each.items()},
                    need_line_minus_line_b=shares.at(n, each["need line"] | {kind: -x for kind, x in each["line B"].items()}))

    return out | dict(part_at_each_token={name: dict(zip(SIX, x.round(4).tolist(), strict=True)) for name, x in parts.items()},
                      **moved({name: float(x.mean()) for name, x in parts.items()}), without_the_direction=moved({k: float(abs(x).mean()) for k, x in parts.items()}))


def second_signal(rows: Rows, signal: Row, times: int) -> Row:
    """How well the signal puts the messages that need care, and those with a new sign, above all others."""
    values = {w: own @ np.array(signal["weights"]) for kinds in rows.values() for w, own in kinds.items()}
    # Before the draws stands a row in which every entry counts once. It gives the value itself.
    counts = {letter: np.vstack([np.ones(again.shape[1]), again]) for letter, again in entries_drawn(sizes_of(rows), times).items()}

    def side(kinds: list[str]) -> tuple[Array, Array]:
        """The values of these messages, and how often each of them comes up in every draw."""
        return np.concatenate([values[w] for w in kinds]), np.concatenate([counts[w[0].upper()] for w in kinds], 1)

    def area(upper: Collection[str]) -> Array:
        """The area of these kinds of messages against all others, in every draw."""
        (first, a), (second, b) = side([w for w in values if w in upper]), side([w for w in values if w not in upper])
        ahead = (np.sign(first[:, None] - second) + 1) / 2
        return ((a @ ahead) * b).sum(1) / (a.sum(1) * b.sum(1))

    found = {name: area(kinds) for name, kinds in ORDERS.items()}
    found["new_sign_minus_care"] = found["has_a_new_sign"] - found["needs_care"]
    return {name: spread(v[0], v[1:]) for name, v in found.items()}


# All together.


def one_model(model: str, times: int) -> Row:
    """The numbers of one model. What needs both sets is null if one of them was not read."""
    early, signal = read(DATA / "early_numbers.json")["models"][model], read(SIGNALS)["signals"]["second"]["models"][model]
    states, fixed = ends_of(model, RAW) | {START: fresh_states(model)}, early[CLAIM_26]
    number = {place: fixed[place]["visit"] // (1 if place == START else EVERY) for place in TOKENS.values()}  # Before the reply every visit was saved.
    out: Row = dict(by_place={token: at_a_token(states[place], number[place], fixed[place], times) for token, place in TOKENS.items()})
    here = TOKENS[MARK]
    middle, last, penalty = scaled(states[here]), scaled(states[START]), float(fixed[here]["penalty"])
    out |= dict(by_depth=by_depth(model, middle, penalty) if middle else None, on_line_a=on_line_a(states[here], number[here], penalty) if middle else None,
                second_signal=second_signal(at_visit(last, signal["visit"]), signal, times) if last else None)
    if model in CHANGED:
        (rows, facts), paths = pairs_of(model, "carried", RAW), sorted(RAW.glob(f"*.{model}.carried.npz"))
        lines = np.load(paths[0], allow_pickle=False) if paths else None
        out["exchanged_lines"] = exchanged_lines(rows, facts["layers"], lines, early[CLAIM_24]["narrow"]["layer"])
    return out


def numbers() -> Row:
    """What `sign_and_need.json` holds."""
    times = len(times_drawn(1))
    return dict(status="exploratory", seed=SEED, draws=times, draws_by_depth=DRAWN, about=ABOUT, models={m: one_model(m, times) for m in MODELS})


if __name__ == "__main__":
    write(DATA / "sign_and_need.json", numbers())
    print("written")
