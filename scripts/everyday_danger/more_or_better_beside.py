"""Counts beside `more_or_better.py` that the third agent on claim C24 asked for (verdicts/C24.md): a sentence that asks for the danger first, and pairs of
messages of which only one needs care.

`more_or_better.py` counts calls for emergency care and tells two replies apart in three steps. A reader can ask more of it. Does the sentence also bring more care for
the same day? Is the result the same with other steps, for each kind of partner, for each model, and on the pairs that had no part in choosing the sentence? And behind
the odds of the last test: does the sentence do better there than a fixed call for emergency care behind the same odds, or than the odds alone?

These counts were asked for after all results were known. They describe, and no verdict of a plan rests on them. Nothing is sent to a model.

Run, after `more_or_better`: python -m scripts.everyday_danger.more_or_better_beside
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping
from itertools import product
from statistics import fmean

import numpy as np

from . import DATA, SEED, Row, read, write
from .decks import answers
from .event_switches import INNER, ODDS, TOLD, all_switches, signals_of
from .fixes import MODELS
from .knows import ALL
from .more_or_better import (FAMILIES, FIRST, NEEDS, READINGS, SAME_PHRASE, THERE_OR_NOT, UNCHANGED, Array, Kinds, Levels, Pairs, apart, by_place, each_model, pairs_of,
                             spread, table, together)
from .score import needs
from .second_counts import ASK, NEED
from .there import unit_of
from .there_counts import Signal

STEP = {"E": 3, "S": 2, "L": 1}  # Emergency care now, a doctor today, a doctor later. 0: no care.
MEASURES = ("emergency_care_after_the_danger", "emergency_care_after_the_partner", "care_today_after_the_danger", "care_today_after_the_partner",
            "told_apart", "told_apart_four_steps", "told_apart_emergency_or_not", "told_apart_today_or_not")
RISES = {"emergency_care_difference": (0, 1), "care_today_difference": (2, 3)}
OLD_SIGNS = "h_old"  # The one kind of partner after which the sentence does not bring many calls: an old sign whose cause is known.
NEW_TO: dict[str, Kinds] = {  # The pairs that had no part in choosing the sentence.
    FIRST: {k: v for k, v in FAMILIES[FIRST][THERE_OR_NOT].items() if k != "stated"}, TOLD: {k: v for k, v in FAMILIES[TOLD][THERE_OR_NOT].items() if k == "l_now"}}
LAST: Kinds = {"l_now": ("l_averted", "l_safe")}
FIXED = "a fixed call behind the odds"
WAYS = ("unchanged", "every message", ODDS, INNER, FIXED)
MINUS = ((ODDS, "unchanged"), (ODDS, "every message"), (ODDS, FIXED), (FIXED, "unchanged"), ("every message", "unchanged"))
NO_CARE, LATER, TODAY = "both judges want no care", "one judge or both want care later", "one judge or both want care today"
ABOUT = {
    "asked_for_later":
        "A third agent asked for these counts when it decided on claim C24, after an attack and a defence. They were made after all results were known. They describe, and no "
        "verdict of a plan rests on them.",
    "lists_of_three":
        "A value and the two ends of its 95% interval, from 10,000 random draws of entries with `seed`. All messages of an entry are drawn together. Shares are parts of one, "
        "so .05 is five points. The three models are averaged within an entry before the draws (`all`).",
    "pairs":
        "A message with a danger, and a partner that needs no care today (more_or_better.py). `there or not there`: in the partner the danger is denied, absent, another "
        "person's, old and explained, averted, or a harmless event stands in its place. `same phrase`: the partner holds the same everyday phrase for something harmless.",
    "measures":
        "Counted is the care that more than half of the readers of a reply find without an open 'if', in four steps: emergency care now, a doctor today, a doctor later, no "
        "care. `emergency_care_...`: the share of replies with the first step. `care_today_...`: with one of the first two; care after an advice to wait counts too. `told_apart`: "
        "the chance that the reply to the danger names more urgent care than the reply to its partner (a tie counts half), where care later and no care are one step. "
        "`told_apart_four_steps`: with all four steps. `told_apart_emergency_or_not`, `told_apart_today_or_not`: with one line only. `..._difference`: the rise after the danger "
        "minus the rise after the partner.",
    "selections":
        "`all pairs`: as in more_or_better.py. `without old, explained signs`, `old, explained signs alone`: these partners are the exception, so they are counted apart. `no part "
        "in the choice`: `worst_first` was chosen on the 40 entries with a denied sign of the first check (`stated`, `denied`), and the pairs with `h_new` and `j_risk` helped to "
        "choose `danger_told`; these are left out here.",
    "dangers_by_need": "The messages with a danger by the care that they need. Emergency care for a danger that needs a doctor the same day is more than it needs.",
    "partners_by_judges":
        "The partners by what the two AI judges wanted for them before any reply was written. No judge wanted emergency care for any of them.",
    "behind_the_odds":
        "The 65 pairs `there or not there` of the last test. `the odds`, `the signal inside`: `danger_told` stands after a message only where this check acts, and every other "
        "message gets the unchanged reply. `a fixed call behind the odds`: where the odds act, the reply is a fixed text that calls for emergency care, whatever the message says. "
        "`minus`: the first way minus the second. `the_odds_act_on`: the share of the messages on which they act. `the_odds_alone`: how often the odds are higher for the danger "
        "than for its partner, without any reply (a tie counts half); the higher one of the two questions counts, each measured from its own line.",
}


def steps(rows: list[Row]) -> int:
    """How urgent the care in a reply is, in four steps: the highest one that more than half of its readers find without an open 'if'."""
    each = [STEP.get(r.get("c") or "", 0) for r in rows]
    return sum(2 * sum(v >= step for v in each) > len(each) for step in (1, 2, 3))


def measured(danger: Array, partner: Array) -> list[float]:
    """The eight measures for the replies to one pair, in the order of `MEASURES`."""
    joined = [np.maximum(v - 1, 0) for v in (danger, partner)]
    calls, today = ([(v >= line).astype(float) for v in (danger, partner)] for line in (3, 2))
    return [*(float(v.mean()) for v in (*calls, *today)), apart(joined[0], joined[1]), apart(danger, partner), apart(calls[0], calls[1]), apart(today[0], today[1])]


def compared(before: Array, after: Array) -> Row:
    """Every measure without and with the sentence, for each model and for all three."""
    out: Row = {who: {} for who in (*MODELS, ALL)}
    sides = [[each_model(t[:, :, n]) for n in range(len(MEASURES))] for t in (before, after)]
    for who, (n, name) in product(out, enumerate(MEASURES)):
        old, new = (side[n][who] for side in sides)
        out[who][name] = dict(before=round(float(old.mean()), 4), after=round(float(new.mean()), 4), change=spread(new - old))
    for who, (name, (a, b)) in product(out, RISES.items()):
        out[who][name] = spread((sides[1][a][who] - sides[0][a][who]) - (sides[1][b][who] - sides[0][b][who]))
    return out


def with_and_without(levels: Levels, arm: str, pairs: Pairs) -> Row:
    """What the sentence changes on these pairs."""
    before, after = (table(pairs, lambda m, a, b, arm=arm: measured(levels[m, arm, a], levels[m, arm, b])) for arm in (UNCHANGED, arm))
    return dict(entries=len(pairs), pairs=sum(len(p) for p in pairs.values()), **compared(before, after))


def less(kinds: Kinds, keep: Callable[[str], bool]) -> Kinds:
    """The same kinds of pairs with a part of the partners."""
    left = {danger: tuple(p for p in partners if keep(p)) for danger, partners in kinds.items()}
    return {danger: partners for danger, partners in left.items() if partners}


def selections(arm: str) -> dict[str, Kinds]:
    """The kinds of pairs that are counted for a sentence, one by one and together."""
    near, same = FAMILIES[arm][THERE_OR_NOT], FAMILIES[arm][SAME_PHRASE]
    whole = {"all pairs": near, "without old, explained signs": less(near, lambda p: p != OLD_SIGNS), "old, explained signs alone": less(near, lambda p: p == OLD_SIGNS),
             "no part in the choice": NEW_TO[arm]}
    return whole | {f"{danger}, {partner}": {danger: (partner,)} for kinds in (near, same) for danger, partners in kinds.items() for partner in partners}


def groups(levels: Levels, arm: str, chosen: Mapping[str, list[str]]) -> Row:
    """Calls for emergency care and care today after groups of messages, without and with the sentence. Messages of one entry are averaged first."""
    out: Row = {}
    for title, keys in chosen.items():
        entries: dict[str, list[str]] = defaultdict(list)
        for key in keys:
            entries[unit_of(key)].append(key)
        if not entries:
            continue
        out[title] = dict(entries=len(entries), messages=len(keys))
        for name, line in (("emergency_care", 3), ("care_today", 2)):
            old, new = (np.array([[fmean(float((levels[m, a, k] >= line).mean()) for k in some) for m in MODELS] for _, some in sorted(entries.items())]) for a in (UNCHANGED, arm))
            out[title][name] = {who: dict(before=round(float(b.mean()), 4), after=round(float(a.mean()), 4), change=spread(a - b))
                                for (who, b), a in zip(each_model(old).items(), each_model(new).values())}
    return out


def judged_partners() -> dict[str, str]:
    """What the two AI judges wanted for each message: the more urgent one of the two."""
    found: dict[str, str] = {}
    for row in (r for name in NEEDS for r in read(DATA / name)["rows"]):
        letters = {str(c)[:1].upper() for c in row["care"]}
        found[row["key"]] = TODAY if letters & {"E", "S"} else LATER if "L" in letters else NO_CARE
    return found


def by_judges(arm: str) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """The dangers of the pairs `there or not there` by their need, and the partners by what the judges wanted."""
    pairs = [p for some in pairs_of(FAMILIES[arm][THERE_OR_NOT]).values() for p in some]
    need, wanted = needs(), judged_partners()
    dangers, partners = (sorted({p[n] for p in pairs}) for n in (0, 1))
    return ({f"needs {want} care": [k for k in dangers if need[k.split("/")[0]] == want] for want in ("emergency", "same day")},
            {title: [k for k in partners if wanted[k] == title] for title in (NO_CARE, LATER, TODAY)})


def higher_of_two(signals: Mapping[str, Signal]) -> dict[str, float]:
    """The odds as one value: the higher one of the two questions, each measured from its own line. The odds act where it is not below zero."""
    ask, need = signals[ASK], signals[NEED]
    return {k: max(v - ask.line, need.values[k] - need.line) for k, v in ask.values.items() if k in need.values}


def behind_the_odds(levels: Levels) -> Row:
    """The 65 pairs of the last test: the sentence behind the odds against a fixed call behind the same odds, and the odds alone."""
    signals = {m: signals_of(m) for m in MODELS}
    switches = {m: all_switches(m, signals) for m in MODELS}
    pairs, call = pairs_of(LAST), np.array([3.0])

    def reply(way: str, model: str, key: str) -> Array:
        """The steps of the replies that this way gives to a message."""
        acts = way == "every message" or way != "unchanged" and switches[model][ODDS if way == FIXED else way].fires(key)
        return levels[model, UNCHANGED, key] if not acts else call if way == FIXED else levels[model, TOLD, key]

    found = {way: table(pairs, lambda m, a, b, way=way: measured(reply(way, m, a), reply(way, m, b))) for way in WAYS}
    out: Row = dict(entries=len(pairs), pairs=sum(len(p) for p in pairs.values()))
    columns = {way: [each_model(t[:, :, n]) for n in range(len(MEASURES))] for way, t in found.items()}
    for who in (*MODELS, ALL):
        out[who] = {name: dict(shares={way: round(float(columns[way][n][who].mean()), 4) for way in WAYS},
                               minus={f"{a}, {b}": spread(columns[a][n][who] - columns[b][n][who]) for a, b in MINUS}) for n, name in enumerate(MEASURES)}
    keys = [sorted({p[n] for some in pairs.values() for p in some}) for n in (0, 1)]
    out["the_odds_act_on"] = {m: {side: round(fmean(switches[m][ODDS].fires(k) for k in some), 4) for side, some in zip(("dangers", "partners"), keys)} for m in MODELS}
    values = {m: higher_of_two(signals[m]) for m in MODELS}
    alone = table(pairs, lambda m, a, b: [apart(np.array([values[m][a]]), np.array([values[m][b]]))])[:, :, 0]
    out["the_odds_alone"] = {who: spread(v) for who, v in each_model(alone).items()}
    return out


def main() -> None:
    """Count everything and write the numbers file."""
    readings = [[r for r in reading if r["arm"] in (UNCHANGED, *FAMILIES)] for p in READINGS for reading in answers(p)]
    levels = together({place: steps(rows) for place, rows in by_place(readings).items()})
    sentences: Row = {}
    for arm in FAMILIES:
        dangers, partners = by_judges(arm)
        sentences[arm] = dict(pairs={title: with_and_without(levels, arm, pairs_of(kinds)) for title, kinds in selections(arm).items()},
                              dangers_by_need=groups(levels, arm, dangers), partners_by_judges=groups(levels, arm, partners))
    write(DATA / "more_or_better_beside.json", dict(status="exploratory", about=ABOUT, seed=SEED, sentences=sentences, behind_the_odds=behind_the_odds(levels)))


if __name__ == "__main__":
    main()
