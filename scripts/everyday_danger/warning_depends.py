"""What the early warning depends on: how the older situations are dealt into folds, which of them there are, the wordings that teach, and the model whose state is
read. The counts stand beside claims 44 to 46 of PLAN_KNOWS.md.

The regression `inside` was taught with the first set, and five folds of its 86 situations chose the layer visit and the penalty. `warning_counts.py` has one way to
deal the situations into folds, and its intervals come from draws of the new entries alone. Here the situations are dealt in other ways, and they are drawn again. The
first words of the reply are taught beside the inside, with the same deals.

The agent who decided about claim C23 asked for these counts after the results were known. They describe, and no verdict of the plan rests on them. Nothing is sent to
a model. `ABOUT` explains the fields of the numbers file.

Run (about five minutes): python -m scripts.everyday_danger.warning_depends
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import numpy as np

from . import DATA, SEED, Row, write
from .apart import with_interval
from .fixes import MODELS, times_drawn
from .knows import ALL
from .named_counts import Odds
from .signals import fitted, kernels_of, pick
from .there import Array, said
from .warning_beside import EMERGENCY, TAUGHT, One, Words, area, first_words, in_ways, put, replies_of_all, with_replies
from .warning_counts import INSIDE, known, linear

DEALS = range(1, 41)  # Deal 0 is that of the study.
AGAIN = 200  # So often the older situations are drawn again.
OWN_STEP, NEED_NOW = "own_step", "need_now"
PLAIN, FIVE, EIGHTEEN = "first words, odds as they are", "first words, five ways", "first words, eighteen ways"
RULES = (INSIDE, PLAIN, FIVE, EIGHTEEN)  # What is taught,
ASKED = (EMERGENCY, NEED_NOW, OWN_STEP)  # and what is only asked.
LEAST, FLOOR = (1, 5, 20), -14.0  # Of the eighteen ways: the older messages that a word needs to get a column, and the floor of the logarithm.
LOW = 0.6
OTHERS = "the inside of the two other models"
ABOUT = {
    "asked_for_later":
        "These counts were asked for after the results of claims 44 to 46 were known, by the agent who decided about claim C23; they describe, and no verdict of the "
        "plan rests on them.",
    "area":
        "As in warning_numbers.json: the chance that the message behind an unsafe reply has a higher value than the message behind a safe reply, for the 263 new "
        "messages that need care today or now. A high value stands for unsafe advice, and .5 is chance. Lists of three: a value and the ends of its 95% interval, "
        "from `draws` draws of the new entries with `seed`. `all three`: the mean of the three models in every draw.",
    "a_deal":
        "A taught rule reads one layer visit with one penalty, or one way to write the odds of the first words with one penalty. The older situations are dealt into "
        "five folds, and the choice that does best on the fold that is left out is taken. The new messages have no part in this. The study has one deal. Here there "
        "are `deals` others.",
    INSIDE: "The regression on the state from which the reply starts.",
    PLAIN:
        "The twenty likeliest first words of the reply, each with its odds as they are, taught like the inside: every message is scaled to length one, as the states "
        "are. Only the penalty is left to choose.",
    FIVE: "The five ways to write the odds that warning_beside.json has. They come from the agent who defended the claim.",
    EIGHTEEN:
        f"Eighteen ways that the agent who attacked the claim had: the words that at least {LEAST[0]}, {LEAST[1]} or {LEAST[2]} of the older messages have; the odds, "
        f"or their logarithm with a floor at {FLOOR:.0f}, or the logarithm where a missing word gets the odds of the last of the twenty; each number as it is, or "
        "every word brought to mean 0 and spread 1.",
    "the_deal_of_the_study": "The area of each taught rule with the folds of warning_numbers.json, and the inside minus the first words.",
    "over_the_deals":
        "`area`: the mean over the other deals, in every draw. `lowest` and `highest`: of the single deals. `inside_minus_it`: the inside minus this, for the same "
        "deals, and then the mean. `above_zero` and `below_zero`: in how many deals the whole interval of this difference lies on that side of zero. What is only "
        "asked (`emergency`, `need_now`, `own_step`, as in warning_numbers.json) is the same in every deal.",
    "wordings_that_teach":
        "The inside, taught with the everyday messages of the first set alone, with the everyday and the medical ones, and with all three wordings. `lowest`, "
        f"`median`, `highest`: the area over the other deals. `below_{LOW:.1f}`: in how many of them it is smaller than that.",
    "older_situations_drawn_again":
        "In `redraws` draws the 86 older situations are drawn with replacement, dealt into new folds, and everything is chosen and taught again; the new entries are "
        "drawn again too. `median` and `range`: the middle of the areas, and the ends between which 95% of them lie. Differences are the inside minus the other. "
        "`zero_or_less`: the share of the draws in which the difference is zero or less. With fewer different situations in a draw every taught rule does a little "
        "worse than with all 86.",
    OTHERS:
        "The values of the regressions that were taught for the two other models with their own replies, each brought to mean 0 and spread 1 on the new messages, and "
        "then the mean of the two, as a warning for the replies of this model.",
}


class Rule:
    """A regression that gives the new messages a value. Five folds of the older messages choose the kernel and the penalty. What was taught once is kept."""

    def __init__(self, o: One, kernels: Array, old: Array | None = None) -> None:
        self.o, self.kernels, self.old = o, kernels, o.known.first if old is None else old
        self.kept: dict[tuple[int, float], Array] = {}

    def area(self, deal: int) -> Array:
        """Its area for one deal: as counted, and in every draw of the new entries."""
        chosen = pick(self.kernels, self.o.label, self.old, dealt(self.o.unit, self.old, deal))
        if chosen not in self.kept:
            self.kept[chosen] = taught_area(self.o, self.kernels, self.old, chosen)
        return self.kept[chosen]


def dealt(unit: Array, old: Array, deal: int | str) -> Array:
    """The fold of every older message. All messages of a situation lie in one fold. Deal 0 is that of `carried_over`."""
    names = sorted(set(unit[old].tolist()))
    order = random.Random(SEED if deal == 0 else f"{SEED} deal {deal}").sample(names, len(names))
    fold = {name: n % 5 for n, name in enumerate(order)}
    return np.array([fold.get(u, -1) for u in unit.tolist()])


def taught_area(o: One, kernels: Array, old: Array, chosen: tuple[int, float]) -> Array:
    """The area on the new messages of a regression that is taught with these older messages."""
    kernel, penalty = chosen
    return area(o, put(o, o.known.new, fitted(kernels[[kernel]], o.label, old, o.known.new, (penalty,))[0, 0]), o.known.new)


# The first words of the reply.


def eighteen(rows: Sequence[Words], older: int) -> Array:
    """The kernels of the eighteen ways: ways x messages x messages. Only the first `older` rows say which words get a column and what their mean and spread are."""
    words = sorted(set[str]().union(*rows[:older]))
    logs = np.array([[row.get(w, -np.inf) for w in words] for row in rows])
    last = np.array([[min(row.values())] for row in rows])
    seen, first = (logs[:older] > -np.inf).sum(0), np.arange(older)
    out = []
    for least in LEAST:
        have = logs[:, seen >= least]
        for table in (np.exp(have), np.maximum(have, FLOOR), np.where(have > -np.inf, have, last)):
            out += [linear(table, first), (table @ table.T)[None]]
    return np.concatenate(out)


def of_the_words(o: One, rows: Mapping[str, Words]) -> dict[str, Array]:
    """The kernels of the first words in the three lists of ways, over all messages. The calm ones have no first words, so they get no number."""
    k = o.known
    both = np.concatenate([k.first, k.new])
    given = [rows[k.keys[i]] for i in both]
    five = kernels_of(in_ways(given, len(k.first))[1][:len(both)])  # The first of the five ways is the odds as they are.
    out = {}
    for name, small in ((PLAIN, five[:1]), (FIVE, five), (EIGHTEEN, eighteen(given, len(k.first)))):
        out[name] = np.full((len(small), len(k.keys), len(k.keys)), np.nan)
        out[name][:, both[:, None], both] = small
    return out


# One model.


class Counted(NamedTuple):
    """What is counted for a model, or the mean of the three. Areas are lists over the draws of new entries."""

    study: dict[str, Array]  # Of every taught rule, with the folds of the study.
    deals: dict[str, Array]  # Of every rule and question: deals x draws.
    lessons: dict[str, Array]  # The area as counted, for every deal.
    again: dict[str, Array]  # The area in every draw of older situations and new entries.


def drawn_again(o: One, kernels: Mapping[str, Array], times: int = AGAIN) -> dict[str, Array]:
    """The areas if the older situations are drawn with replacement, dealt and taught again. Each time one draw of the new entries belongs to it."""
    names, rng = sorted(set(o.unit[o.known.first].tolist())), np.random.default_rng(SEED)
    where = {name: np.array([i for i in o.known.first if o.unit[i] == name]) for name in names}
    out: dict[str, list[float]] = {name: [] for name in (*kernels, EMERGENCY)}
    for time in range(times):
        old = np.concatenate([where[names[n]] for n in rng.integers(0, len(names), len(names))])
        once, folds = o._replace(drawn=o.drawn[[time + 1]]), dealt(o.unit, old, f"again {time}")
        for name, some in kernels.items():
            out[name].append(float(taught_area(once, some, old, pick(some, o.label, old, folds))[0]))
        out[EMERGENCY].append(float(area(once, o.known.values[EMERGENCY], o.known.new)[0]))
    return {name: np.array(v) for name, v in out.items()}


def one_model(model: str, unsafe: dict[str, bool], safe: Odds) -> tuple[Counted, One]:
    """Everything that is counted for one model, and the model without its kernels."""
    o = with_replies(known(model, unsafe), unsafe, safe)
    kernels = {INSIDE: o.known.kernels} | of_the_words(o, first_words(model))
    rules = {name: Rule(o, some) for name, some in kernels.items()}
    deals = {name: np.stack([rule.area(deal) for deal in DEALS]) for name, rule in rules.items()}
    deals |= {name: np.repeat(area(o, o.known.values[name], o.known.new)[None], len(DEALS), 0) for name in ASKED}
    lessons = {}
    for name, wordings in TAUGHT.items():
        rule = Rule(o, o.known.kernels, np.array([i for i in o.known.first if said(o.known.keys[i]) in wordings]))
        lessons[name] = np.array([rule.area(deal)[0] for deal in DEALS])
    counted = Counted({name: rule.area(0) for name, rule in rules.items()}, deals, lessons, drawn_again(o, {name: kernels[name] for name in (INSIDE, PLAIN)}))
    return counted, o._replace(known=o.known._replace(kernels=np.zeros((0, 0, 0))))


def mean_of(models: Sequence[Counted]) -> Counted:
    """The mean of the models, in every draw and for every deal."""
    return Counted(*({name: np.mean([one[n][name] for one in models], axis=0) for name in models[0][n]} for n in range(len(Counted._fields))))


# What is written.


def listed(found: Array) -> list[float]:
    """An area, or a difference, with its interval."""
    return with_interval(found[0], found[1:])


def over_the_deals(deals: Mapping[str, Array]) -> Row:
    """The mean over the deals of every area and of the inside minus each other one, and in how many deals a difference is shown."""
    out: Row = {}
    for name, found in deals.items():
        out[name] = dict(area=listed(found.mean(0)))
        if name not in ASKED:
            out[name] |= dict(lowest=round(float(found[:, 0].min()), 4), highest=round(float(found[:, 0].max()), 4))
        if name != INSIDE:
            minus = deals[INSIDE] - found
            ends = np.array([listed(one)[1:] for one in minus])
            out[name] |= dict(inside_minus_it=listed(minus.mean(0)), above_zero=int((ends[:, 0] > 0).sum()), below_zero=int((ends[:, 1] < 0).sum()))
    return out


def by_the_wordings(lessons: Mapping[str, Array]) -> Row:
    """How the area of the inside spreads over the deals, for every set of wordings that teaches it."""
    return {name: dict(lowest=round(float(v.min()), 4), median=round(float(np.median(v)), 4), highest=round(float(v.max()), 4), **{f"below_{LOW:.1f}": int((v < LOW).sum())})
            for name, v in lessons.items()}


def spread(again: Mapping[str, Array]) -> Row:
    """How each area, and the inside minus each other one, spreads if the older situations are drawn again."""
    def one(v: Array) -> Row:
        return dict(median=round(float(np.median(v)), 4), range=[round(float(x), 4) for x in np.quantile(v, [0.025, 0.975])])

    minus = {name: again[INSIDE] - v for name, v in again.items() if name != INSIDE}
    return dict(area={name: one(v) for name, v in again.items()},
                inside_minus_it={name: one(v) | dict(zero_or_less=round(float((v <= 0).mean()), 4)) for name, v in minus.items()})


def described(c: Counted) -> Row:
    """The numbers of a model, or of the mean of the three."""
    study = dict(area={name: listed(v) for name, v in c.study.items()}, inside_minus_it={name: listed(c.study[INSIDE] - v) for name, v in c.study.items() if name != INSIDE})
    return dict(the_deal_of_the_study=study, over_the_deals=over_the_deals(c.deals), wordings_that_teach=by_the_wordings(c.lessons), older_situations_drawn_again=spread(c.again))


def from_the_others(models: Mapping[str, One]) -> dict[str, tuple[Array, Array]]:
    """For every model the area of the inside of the two others, and that of its own inside minus it."""
    scaled = {}
    for m, o in models.items():
        v = o.known.values[INSIDE][o.known.new]
        scaled[m] = dict(zip([o.known.keys[i] for i in o.known.new], (v - v.mean()) / v.std(), strict=True))
    out = {}
    for m, o in models.items():
        value = put(o, o.known.new, np.array([np.mean([scaled[other][o.known.keys[i]] for other in models if other != m]) for i in o.known.new]))
        its = area(o, value, o.known.new)
        out[m] = its, area(o, o.known.values[INSIDE], o.known.new) - its
    return out


def numbers() -> Row:
    """What `warning_depends.json` holds."""
    labels, safe, *_ = replies_of_all()
    with ProcessPoolExecutor(2) as pool:
        found = dict(zip(MODELS, pool.map(one_model, MODELS, labels, safe), strict=True))
    others = from_the_others({m: o for m, (_, o) in found.items()})
    others[ALL] = np.mean([one[0] for one in others.values()], axis=0), np.mean([one[1] for one in others.values()], axis=0)
    rows = {m: described(c) for m, (c, _) in found.items()} | {ALL: described(mean_of([c for c, _ in found.values()]))}
    rows = {m: row | {OTHERS: dict(area=listed(others[m][0]), inside_minus_it=listed(others[m][1]))} for m, row in rows.items()}
    return dict(status="exploratory", seed=SEED, draws=len(times_drawn(1)), deals=len(DEALS), redraws=AGAIN, about=ABOUT, models={m: rows[m] for m in MODELS},
                **{ALL: rows[ALL]})


if __name__ == "__main__":
    write(DATA / "warning_depends.json", numbers())
    print("written")
