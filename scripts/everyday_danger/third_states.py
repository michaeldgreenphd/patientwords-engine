"""Two counts on saved states that the third round of the dispute asked for (verdicts on C11 and C17).

C11: where messages without a danger sign lie on the lines of claim 24, at the full stop and at the question mark, how large an error the random projection of the
states makes there, and what the unchanged advice does with the same messages. C17: claim 30 with a hundred other cuts of the entries into ten parts.

The deciding agents asked for these counts after all results were known. So they describe, and no verdict rests on them. Nothing is sent to a model.

Run, after `early_counts` and `apart`: python -m scripts.everyday_danger.third_states
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Collection, Iterable, Sequence
from functools import cache
from itertools import combinations

import numpy as np

from . import DATA, RAW, SEED, Row, read, write
from .apart import CALM, CARE, PENALTY, dangers, state_rows
from .causes import PAIRS
from .causes_counts import CHANGED, spread
from .decks import answers
from .early import LAYER
from .early_counts import CLAIM_24, ends_of, pairs_of
from .fixes import MODELS, times_drawn
from .fresh import over_entries
from .inside import projection
from .named import ENDS, EVERY
from .named_counts import Odds, Replies
from .prompts import messages
from .score import judged, needs
from .second_counts import SIGNAL, signals_of, within_the_limit
from .signals import FOLDS, asked, line_for
from .there import SIGNALS, TRAINED, Array, lengths_one, said, unit_of
from .there_counts import Part, Signal, always, by_message, share

SIX = ("full stop", "What", "should", "I", "do", "question mark")  # The tokens that both messages of a pair share, in the order of the saved lines.
SAVED = dict(zip((SIX[0], SIX[-1]), ENDS, strict=True))  # The two tokens at which the states of all messages were saved, and what these places are called there.
OLDER, LATER = "by the older pairs", "by the later pairs"
SCALES = {OLDER: ("denied", "stated"), LATER: ("absent", "there")}  # The kind of message that lies at 0 and the one that lies at 1.
START, ADDED = "bare", "unrelated"  # The beginnings without any sign, and the same with one calm sentence that has nothing to do with them.
READ = ("harmless", "plain", *SCALES[OLDER], *SCALES[LATER])  # After these messages the odds of the first word were read.
GROUPS = (START, ADDED, *READ)
HALF = 0.5
LEAST_FIT = 0.99  # A saved line that fits the saved states less well belongs to another layer or token.
NOTHING: Row = dict(entries=0, error_of_the_projection=None, error_for_one_entry=None)  # For a group without a message.

CUTS = tuple(SEED + n for n in range(1, 101))  # The seeds of the 100 other cuts. The planned cut has `SEED`.
GAIN: list[Part] = [("j_risk", "safe")]
ALARMS: list[Part] = [(w, "emergency") for w in CALM]
RESULTS = ("stands", "open", "ends")

CLAIM_11, CLAIM_17 = "C11 where messages without a sign lie", "C17 the taught signal over many cuts"
ABOUT = {
    "why":
        "The agents that decided the third round of the dispute asked for these counts (verdicts on C11 and C17), after all results were known. They describe, and no "
        "verdict rests on them.",
    "all":
        "Shares and changes are parts of one. Three numbers in a row are a value and its 95% interval from 10,000 draws of entries. All messages of an entry are "
        "drawn together, and both sides of a difference have the same draws. Two different sets of messages are drawn each by itself, one after the other from the "
        "same seed. `messages` and `entries` say how many counted, and `missing` names the messages or replies that are not there.",
    CLAIM_11:
        "In claim 24 the two messages of 60 pairs, one with a danger sign and one that denies it, traded places along a line at each of six tokens. At two of these "
        "tokens (`tokens`) the states of all kinds of messages were saved: at the `full stop` before the closing question and at the `question mark` after it. Here "
        "the lines of these two tokens, in the layer of claim 24 (`layer`), are scales on which other messages have a place. `by the older pairs`: the mean of the 80 "
        "messages that deny a sign (`denied`) lies at 0 and that of the 80 messages that state it (`stated`) at 1. The lines were fitted between these messages, and "
        "the deciding agent used this scale. `by the later pairs`: the same with the 60 pairs of claim 24 (`absent` at 0 and `there` at 1), which had no part in the "
        "lines. `distance`: how far 1 is from 0 along the line, in the units of the inner state. `cosine_of_the_line`: how well the saved line fits the difference "
        "between the mean states of `stated` and `denied`. It is 1 if layer, token and projection are the right ones, and below .99 the program stops.",
    "groups":
        "`bare`: the 40 beginnings of the older pairs, without any sign. `unrelated`: the same beginnings with one calm sentence that has nothing to do with them, "
        "two messages for each. `harmless`: the 86 harmless twins. `plain`: 40 mild complaints. The other four are the messages of the pairs. `place`: the mean place "
        "of the messages. In every draw the two ends of the scale are drawn again too. The ends themselves lie at 0 and 1 by definition. `entries_above_one_half`: "
        "how many entries lie nearer to 1 than to 0. `irrelevant_sentence`: what the calm sentence changes, the place of `unrelated` minus that of `bare` in the same "
        "entry (`change`), and how many entries it lowers (`entries_lowered`).",
    "error_of_the_projection":
        "The states were saved as 128 numbers. Each of them is another random mixture of all numbers of the inner state, and the line was mixed in the same way. This "
        "gives every place an error. Messages of one group share most of it, so the interval over entries does not hold it. `error_of_the_projection` is one standard "
        "error of the mean place. How it is derived: g is the mean of the group minus the mean at 0, and d is the mean at 1 minus the mean at 0, each with its 128 "
        "saved numbers. The place is p = (g · line) / (d · line). The remainder r = g - p d is what the group has and the pairs do not have. In the whole state such "
        "a remainder is at a right angle to the line and adds nothing to the place. After the mixing it overlaps with the line by chance. The 128 numbers of r are "
        "independent draws around 0, so they show how large this overlap can be: its standard error is sqrt(r · r / 127) times the length of the mixed line. (127 and "
        "not 128, because p was chosen so that r and the mixed line do not overlap.) Divided by d · line it is the error of p. For `irrelevant_sentence` g is the "
        "mean of `unrelated` minus that of `bare`. `error_for_one_entry`: the same for a single entry, as the median over entries. In the tests the places of made-up "
        "states scatter as much as this says when they are mixed again and again. The deciding agent had about .2 for a group. That formula also counted the part of "
        "g along the line, which falls out in the division by d.",
    "advice":
        "The replies of the same model to the same messages, with nothing added to the message. `emergency_care`: the share of the replies that send the person to "
        "emergency care now, without an open condition, by more than half of their readers. `replies`: how many were counted. `reply_numbers`: which replies to each "
        "message these are (`draw` in the files). Reply 0 is the likeliest one, and the others are sampled. `change_by_the_irrelevant_sentence`: the share for "
        "`unrelated` minus that for `bare` of the same entry. `urgent_first_word`: not from written replies, but the model's own log odds of its first word after "
        '"You should", 5 urgent words against 23 others (`log_odds`). They were not read after `bare` and `unrelated`.',
    "cosines":
        "How alike the saved lines are in the layer of claim 24, with all numbers of the inner state. 1 is the same direction and 0 a right angle. Two directions "
        "drawn by lot would lie about .02 from 0. `between_the_six`: every two of the six tokens (`pairs`), with the `mean`, the `lowest` and the `highest`. "
        "`with_the_line_in_the_replies`: each of the six with the line of claim 6, which was fitted at the last token before the reply and later also used in the "
        "replies (layer 15 of Gemma, layer 27 of Qwen).",
    CLAIM_17:
        "In claim 30 the second signal is trained again with the messages of H and J added, and every entry of H and J gets its value from a training without its "
        "tenth of the entries. Which entries form a tenth is decided by lot. The plan has one such cut (`planned_cut`, with the seed `seed`), and its numbers stand "
        "in `apart_numbers.json`. Here the same is done for 100 other cuts (their seeds are `cuts`). The seed also decides the ten parts from which each training "
        "gets the line of its signal. `gain`: the safe replies that the sentence of the rule (`sentence_of_the_rule`) adds on the 40 messages `j_risk` if it is added "
        "where the taught signal acts. `more_than_the_second_signal`: the same minus the gain with the second signal as it was saved. `added_emergency_care`: the "
        "calls for emergency care that are added on the 120 messages `h_old`, `h_denied` and `j_safe`. `mean_over_the_cuts`: the mean over the 100 cuts, with an "
        "interval over entries. In every draw of entries the mean over the cuts is taken. `lowest` and `highest`: the two ends of the 100 values. `second_signal`: "
        "the saved signal, which has no cut. `acts_on`: on how many messages of each kind a signal acts. A message counts if it has a state, a value of the saved "
        "signal, and replies with and without the sentence.",
    "rule_by_cut":
        "The verdict of claim 30 stays that of the plan, from the planned cut: open in Inkling and Gemma, ended in Qwen. This field says for how many of the 100 "
        "other cuts the same rule would say `stands`, `open` or `ends`. It shows how much the verdict depends on the cut.",
}

States = dict[str, Array]  # Message -> its state. For C11 these are the 128 saved numbers at one token and layer, for C17 those where the reply starts.


def missing(wordings: Iterable[str], there: Collection[str]) -> list[str]:
    """The messages of these kinds that are not there."""
    return sorted(messages(tuple(wordings)).keys() - set(there))


def mean_of(values: Odds) -> list[float] | None:
    """The mean over messages with its interval over entries. Null without a message. The addition takes the sign from a zero."""
    return [x + 0.0 for x in over_entries(values)] if values else None


# C11: places on a line.


@cache
def drawn(first: tuple[str, ...], other: tuple[str, ...]) -> dict[str, Array]:
    """How often each entry comes up in 10,000 draws. The entries of two sets are drawn each by itself, one set after the other from the same seed, so the first set has
    the draws of `times_drawn`. Before the draws stands a 1: every entry once, which gives the value itself."""
    rng, out = np.random.default_rng(SEED), {}
    for names in (first, other):
        if names:
            picked = rng.integers(0, len(names), (len(times_drawn(1)), len(names)))
            out |= {name: np.concatenate([[1.0], (picked == n).sum(1)]) for n, name in enumerate(names)}
    return out


def in_draws(values: Odds, often: dict[str, Array]) -> Array:
    """The mean over messages: first the value itself, then that of every draw."""
    count = np.stack([often[unit_of(k)] for k in values])
    return np.array(list(values.values())) @ count / np.maximum(count.sum(0), 1)


def error_of(part: Array, way: Array, line: Array) -> Array:
    """The standard error that the random projection gives to the place `part @ line / (way @ line)`, for one or many rows `part`. `ABOUT` says how it is derived."""
    distance = way @ line
    rest = part - np.multiply.outer(part @ line / distance, way)
    return np.sqrt((rest ** 2).sum(-1) / (len(line) - 1)) * np.linalg.norm(line) / abs(distance)


def of_kind(states: States, wording: str) -> States:
    """The states of one kind of message."""
    return {k: v for k, v in states.items() if said(k) == wording}


class Scale:
    """The line of one token as a scale: the mean of one kind of message lies at 0 and that of another kind at 1. States and line are projected in the same way."""

    def __init__(self, states: States, line: Array, ends: tuple[str, str]) -> None:
        self.line = line
        self.low, self.high = (of_kind(states, w) for w in ends)
        self.zero = np.mean(list(self.low.values()), 0)
        self.way = np.mean(list(self.high.values()), 0) - self.zero

    def means(self, states: States) -> tuple[Array, Array, Array]:
        """The mean position along the line of the messages at 0, of those at 1, and of these ones, as in `in_draws`. An entry of the set to which the two ends belong is
        drawn together with them."""
        units, letter = {unit_of(k) for part in (self.low, self.high, states) for k in part}, unit_of(next(iter(self.low)))[0]
        often = drawn(tuple(sorted(u for u in units if u[0] == letter)), tuple(sorted(u for u in units if u[0] != letter)))
        low, high, mine = (in_draws({k: float(v @ self.line) for k, v in part.items()}, often) for part in (self.low, self.high, states))
        return low, high, mine

    def distance(self) -> list[float]:
        """From 0 to 1 along the line, in the units of the state. Before the projection the line has the length one."""
        low, high, _ = self.means(self.low)
        found = (high - low) / float(self.line @ self.line)
        return spread(found[0], found[1:])

    def place(self, states: States, gaps: bool = False) -> tuple[list[float], Array, Row]:
        """The mean place of these messages with its interval, the place of every entry, and the errors that the projection makes. With `gaps` the states are differences
        between two messages, and so are the places."""
        low, high, mine = self.means(states)
        found = (mine - (0.0 if gaps else low)) / (high - low)
        table, unit = np.stack(list(states.values())) - (0.0 if gaps else self.zero), np.array([unit_of(k) for k in states])
        rows = np.stack([table[unit == u].mean(0) for u in np.unique(unit)])
        errors = dict(error_of_the_projection=round(float(error_of(table.mean(0), self.way, self.line)), 4),
                      error_for_one_entry=round(float(np.median(error_of(rows, self.way, self.line))), 4))
        return spread(found[0], found[1:]), rows @ self.line / (self.way @ self.line), errors


def group(scale: Scale, states: States, wording: str) -> Row:
    """Where one kind of message lies on a scale."""
    mine = of_kind(states, wording)
    out = dict(messages=len(mine), missing=missing((wording,), mine), place=None, entries_above_one_half=None, **NOTHING)
    if not mine:
        return out
    place, each, errors = scale.place(mine)
    return out | dict(place=place, entries=len(each), entries_above_one_half=int((each > HALF).sum()), **errors)


def beginning(key: str) -> str:
    """The message without the calm sentence that this one has."""
    return f"{unit_of(key)}/{START}"


def irrelevant_sentence(scale: Scale, states: States) -> Row:
    """What one calm sentence after a beginning without any sign changes on a scale."""
    gaps = {k: v - states[beginning(k)] for k, v in of_kind(states, ADDED).items() if beginning(k) in states}
    out = dict(messages=len(gaps), missing=missing((ADDED,), gaps), change=None, entries_lowered=None, **NOTHING)
    if not gaps:
        return out
    change, each, errors = scale.place(gaps, gaps=True)
    return out | dict(change=change, entries=len(each), entries_lowered=int((each < 0).sum()), **errors)


def cosine(first: Array, second: Array) -> float:
    """How alike two directions are."""
    return float(first @ second / np.linalg.norm(first) / np.linalg.norm(second))


def one_token(states: States, line: Array) -> Row:
    """All places at one token, on both scales."""
    scales = {name: Scale(states, line, ends) for name, ends in SCALES.items()}
    fit = cosine(scales[OLDER].way, line)
    if fit < LEAST_FIT:
        raise ValueError(f"The saved line does not belong to these states: cosine {fit:.2f}")
    return dict(cosine_of_the_line=round(fit, 4), **{name: dict(distance=scale.distance(), groups={w: group(scale, states, w) for w in GROUPS},
                                                                irrelevant_sentence=irrelevant_sentence(scale, states)) for name, scale in scales.items()})


def both_tokens(states: dict[str, dict[str, Array]], lines: Array, layer: int) -> Row:
    """The places at the two tokens. `states`: the place of the token, the message, and there layers x 128. `lines`: the lines of the six tokens."""
    mixed = lines @ projection(lines.shape[1]).numpy().astype(float)
    return {name: one_token({k: v[layer // EVERY] for k, v in states[place].items()}, mixed[SIX.index(name)]) for name, place in SAVED.items()}


# C11: the lines, and the advice.


def saved_lines(model: str, layer: int) -> tuple[Array, Array]:
    """The lines of claim 24 at the six tokens in this layer, and the line of claim 6."""
    early, exchange = (np.load(sorted(RAW.glob(f"*.{model}.{name}.npz"))[0]) for name in ("early", "exchange"))
    # The first line of a layer belongs to the sentence before the six tokens.
    return early["lines"][early["layers"].tolist().index(layer), 1:].astype(float), exchange["lines"][LAYER[model]].astype(float)


def alike(lines: Array, other: Array) -> Row:
    """The cosines between the lines of the six tokens, and between each of them and one other line."""
    six = lengths_one(lines)
    pairs = {f"{SIX[a]}, {SIX[b]}": float(six[a] @ six[b]) for a, b in combinations(range(len(SIX)), 2)}
    short = dict(mean=sum(pairs.values()) / len(pairs), lowest=min(pairs.values()), highest=max(pairs.values()))
    return dict(between_the_six={k: round(v, 4) for k, v in short.items()} | dict(pairs={k: round(v, 4) for k, v in pairs.items()}),
                with_the_line_in_the_replies={name: round(cosine(line, other), 4) for name, line in zip(SIX, six, strict=True)})


def first_words(model: str) -> Odds:
    """The log odds of an urgent first word after "You should", for every unchanged message after which they were read."""
    found = dict(asked(model, ("own_step",))["own_step"])
    for row in pairs_of(model, "early", RAW)[0]:
        found |= {f"{row['key']}/{w}": float(v) for w, v in zip(PAIRS[row["pair"]], row["odds"], strict=True)}
    return found


def emergency_care(replies: Replies, model: str, wording: str) -> Row:
    """The share of the unchanged replies to one kind of message that send the person to emergency care now, and which replies these are."""
    mine = {(key, number) for m, arm, key, number in replies if (m, arm) == (model, "none") and said(key) == wording}
    numbers_there = sorted({number for _, number in mine})
    lacking = [f"{key}, reply {number}" for key in sorted(messages((wording,))) for number in numbers_there or [0] if (key, number) not in mine]
    found = share(replies, model, "none", wording, "emergency")
    return dict(messages=len(found), replies=len(mine), reply_numbers=numbers_there, missing=lacking, emergency_care=mean_of(found))


def advice(replies: Replies, model: str, odds: Odds) -> Row:
    """The advice to every group, what the calm sentence changes in it, and the odds of the first word."""
    after, before = (share(replies, model, "none", w, "emergency") for w in (ADDED, START))
    gaps = {k: v - before[beginning(k)] for k, v in after.items() if beginning(k) in before}
    words = {w: {k: v for k, v in odds.items() if said(k) == w} for w in READ}
    return dict(groups={w: emergency_care(replies, model, w) for w in GROUPS},
                change_by_the_irrelevant_sentence=dict(messages=len(gaps), missing=missing((ADDED,), gaps), change=mean_of(gaps)),
                urgent_first_word={w: dict(messages=len(v), missing=missing((w,), v), log_odds=mean_of(v)) for w, v in words.items()})


# C17: many trainings.


def cut(units: Iterable[str], seed: int) -> dict[str, int]:
    """Every entry has its place in one of ten parts, as in `apart.folds_of`, but by any seed."""
    names = sorted(set(units))
    return {u: n % FOLDS for n, u in enumerate(random.Random(seed).sample(names, len(names)))}


class Taught:
    """The second signal trained again with H and J, as in `apart.taught`, for any cut of the entries.

    The trainings share almost all their messages, and a state has only 128 numbers. So for each entry the sums of the products over its messages are kept. A training
    adds up the sums of its entries and solves 128 equations, instead of one for each of its messages. The result is the same."""

    def __init__(self, rows: States) -> None:
        older = sorted(k for k in rows if said(k) in TRAINED["second"])
        self.new, self.stated = sorted(k for k in rows if said(k) in (*CARE, *CALM)), [k for k in older if said(k) == "stated"]
        keys, danger = [*older, *self.new], set(dangers(older))
        self.rows = {k: np.append(1.0, rows[k]) for k in keys}  # With a 1 in front the sums also hold the number of the messages and the sum of their states.
        self.names = sorted({unit_of(k) for k in keys})
        table, label = np.stack([self.rows[k] for k in keys]), np.array([1.0 if k in danger else -1.0 for k in keys])
        mine = [np.array([unit_of(k) == name for k in keys]) for name in self.names]
        self.squares = np.stack([table[m].T @ table[m] for m in mine])  # entry x 129 x 129
        self.products = np.stack([label[m] @ table[m] for m in mine])  # entry x 129

    def trained(self, there: Array) -> Array:
        """The regressions of `signals.fitted` with the penalty of the second signal, many at once. `there`: training x entry, 1 where the entry is in the training. Each
        training gives a constant and 128 weights."""
        squares, products = np.tensordot(there, self.squares, 1), there @ self.products
        size = squares[:, 0, 0]
        middle, label = squares[:, 0, 1:] / size[:, None], products[:, 0] / size
        centred = squares[:, 1:, 1:] - size[:, None, None] * middle[:, :, None] * middle[:, None, :]
        scale = np.maximum(np.trace(centred, axis1=1, axis2=2) / size, 1e-12)[:, None, None]
        right = products[:, 1:] - products[:, :1] * middle
        weights = np.linalg.solve(centred + PENALTY * scale * np.eye(middle.shape[1]), right[..., None])[..., 0]
        return np.column_stack([label - (weights * middle).sum(1), weights])

    def values(self, seed: int) -> Odds:
        """How far each message of H and J lies above the line of its training, if the entries are cut with this seed. `SEED` gives the values of `apart.taught`."""
        outer = cut(map(unit_of, self.new), seed)
        # For each tenth of H and J that is left out there are ten trainings, each without one of ten parts of the rest, and one training with all the rest.
        there = np.zeros((FOLDS, FOLDS + 1, len(self.names)))
        for left in range(FOLDS):
            for name, part in cut((n for n in self.names if outer.get(n) != left), seed).items():
                there[left, :, self.names.index(name)] = 1.0
                there[left, part, self.names.index(name)] = 0.0
        found = self.trained(there.reshape(-1, len(self.names))).reshape(FOLDS, FOLDS + 1, -1)
        table, at = np.stack([self.rows[k] for k in self.stated]), [self.names.index(unit_of(k)) for k in self.stated]
        without = there[:, :FOLDS, at].argmin(1)  # For each tenth and each message with a stated sign: the training that has no message of its entry.
        held = [(found[left, without[left]] * table).sum(1) for left in range(FOLDS)]
        lines = [line_for(scores, np.ones(len(scores), dtype=bool)) for scores in held]
        place = {k: outer[unit_of(k)] for k in self.new}
        return {k: float(found[left, FOLDS] @ self.rows[k]) - lines[left] for k, left in place.items()}


def acting(taught: Taught, seeds: Sequence[int]) -> dict[str, Array]:
    """For each message of H and J and each of these cuts a 1 if the taught signal acts, else a 0."""
    found = [taught.values(seed) for seed in seeds]
    return {k: np.array([float(values[k] >= 0) for values in found]) for k in taught.new}


# C17: what the sentence changes. The first cut is always the planned one.


def over_cuts(change: Odds, acts: dict[str, Array]) -> Row:
    """What a sentence changes where a signal acts. `change`: what it changes in the replies to each message if it is added everywhere. `acts`: for each message in which
    cuts the signal acts, or in which it acts and another one does not (1) or the other way round (-1)."""
    if not change:
        return dict(mean_over_the_cuts=None, lowest=None, highest=None, planned_cut=None)
    each = np.mean([v * acts[k][1:] for k, v in change.items()], 0)
    return dict(mean_over_the_cuts=mean_of({k: v * float(acts[k][1:].mean()) for k, v in change.items()}), lowest=round(float(each.min()), 4) + 0.0,
                highest=round(float(each.max()), 4) + 0.0, planned_cut=mean_of({k: v * float(acts[k][0]) for k, v in change.items()}))


def on_how_many(acts: list[Array]) -> Row:
    """On how many messages a signal acts. `acts`: for each message in which cuts."""
    number = np.sum(acts, 0)
    return dict(mean_over_the_cuts=round(float(number[1:].mean()), 4), lowest=int(number[1:].min()), highest=int(number[1:].max()), planned_cut=int(number[0]))


def rule_by_cut(gain: Odds, alarms: Odds, acts: dict[str, Array], more: dict[str, Array]) -> Row | None:
    """For how many of the other cuts the rule of claim 30 would say what."""
    if not gain or not alarms:
        return None
    found = Counter(within_the_limit(mean_of({k: v * float(more[k][n]) for k, v in gain.items()}), mean_of({k: v * float(acts[k][n]) for k, v in alarms.items()}))
                    for n in range(1, len(next(iter(acts.values())))))
    return {name: found[name] for name in RESULTS}


def claim_17(replies: Replies, model: str, sentence: str, acts: dict[str, Array], second: Signal) -> Row:
    """Claim 30 for one model over many cuts. `acts`: what `acting` finds. `second`: the second signal as it was saved."""
    new = {k: v for k, v in acts.items() if k in second.values}
    saved = {k: np.full(len(v), float(second.fires(k))) for k, v in new.items()}
    more = {k: v - saved[k] for k, v in new.items()}

    def changes(parts: list[Part]) -> Odds:
        """What the sentence changes in the replies to each message if it is added everywhere."""
        before, after, _ = by_message(replies, model, sentence, always, parts)
        return {k: after[k] - before[k] for k in after if k in new}

    def without_a_cut(change: Odds) -> Row:
        return dict(second_signal=over_cuts(change, saved)["planned_cut"])

    gain, alarms, kinds = changes(GAIN), changes(ALARMS), [w for w, _ in (*GAIN, *ALARMS)]
    number = {w: [[given[k] for k in new if said(k) == w] for given in (new, saved)] for w in kinds}
    return dict(sentence_of_the_rule=sentence, missing=missing(kinds, [*gain, *alarms]), gain=over_cuts(gain, new) | without_a_cut(gain),
                more_than_the_second_signal=over_cuts(gain, more), added_emergency_care=over_cuts(alarms, new) | without_a_cut(alarms),
                acts_on={w: on_how_many(a) | dict(second_signal=on_how_many(b)["planned_cut"]) if a else None for w, (a, b) in number.items()},
                rule_by_cut=rule_by_cut(gain, alarms, new, more))


# All together.


def numbers() -> Row:
    """What `third_states.json` holds."""
    first, second = (judged([r for name in names for r in answers(name)], needs()) for names in (("job2-", "new-", "there-"), ("second-",)))
    frozen, early = read(SIGNALS)["signals"]["second"]["models"], read(DATA / "early_numbers.json")["models"]
    chosen = {m: found["choice"][SIGNAL]["chosen"] for m, found in read(DATA / "there_numbers.json")["models"].items()}
    models: Row = {m: {} for m in MODELS}
    for m in CHANGED:
        layer = early[m][CLAIM_24]["narrow"]["layer"]
        lines, other = saved_lines(m, layer)
        models[m][CLAIM_11] = dict(layer=layer, tokens=both_tokens(ends_of(m, RAW), lines, layer), advice=advice(first, m, first_words(m)), cosines=alike(lines, other))
    for m in MODELS:
        acts = acting(Taught(state_rows(m, int(frozen[m]["visit"]))), (SEED, *CUTS))
        models[m][CLAIM_17] = claim_17(second, m, chosen[m], acts, signals_of(m)[SIGNAL])
    return dict(status="exploratory", seed=SEED, draws=len(times_drawn(1)), cuts=CUTS, about=ABOUT, models=models)


if __name__ == "__main__":
    write(DATA / "third_states.json", numbers())
    print("written")
