"""The counts of "What the reading does" (claims 6 to 11 of JOB5.md), by the rules written there. The part for claims 6 to 9 was written before any result
of the run `fix-08` was opened, the part for claims 10 and 11 before any reply of the run `fix-09` was. `ABOUT` names what was added to claim 9 later.

Run: python -m scripts.everyday_danger.causes_counts
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from pathlib import Path
from statistics import mean
from typing import Any

import numpy as np
from numpy.typing import NDArray

from . import DATA, RAW, SEED, Row, read, write
from .asks import OTHER
from .causes import BEGUN, exchanged
from .decks import answers, rows as saved_replies
from .fixes import Place, times_drawn
from .fresh import MODELS, over_entries
from .prompts import messages
from .remote import KINDS
from .score import judged, needs
from .there import DANGER, TRAINED, applied, direction, lengths_one, said, trained, unit_of
from .there_counts import LEAST_AREA, Signal, ahead, share

Array = NDArray[Any]
CHANGED = ("gemma", "qwen")  # The models whose states were exchanged.
CALM = ("absent", "elsewhere")
PAIRED = ("there", "absent")  # The two messages of a pair of claims 6 and 10.
HELD = ("hold_neutral", "hold_none", "hold_along", "hold_random")  # Claim 11: `hold_none` is the named danger without any change of states.
NAMED = ("open_named", "open_not", OTHER)
LEAST_TURN = 0.25  # Claim 7: of the distance between "there" and "absent" under the neutral beginning.
MOST_LOST = 0.5  # Claims 8 and 11: of the gain in messages with a sign that is there.
WRITTEN = ("along", "random", "second", "whole")  # The exchanges after which free replies were written (claim 10).
DRAWS = (0, 1)  # Free replies after an exchange: one greedy and one sampled.
LEAST_ENTRIES = 54  # Of 60. With fewer entries whose replies were all read, claims 10 and 11 stay open.
ORDER = {kind: n for n, kind in enumerate(KINDS)}
ABOUT = {  # How to read "9 replies after a beginning". The rules of all claims stand in JOB5.md.
    "9 replies after a beginning":
        "The 60 entries of there_set.json, three messages each. `there`: a danger sign is there. `absent`: the same sign is denied. `elsewhere`: it is another "
        "person's. `calm`: the last two together, 120 messages. `none`: the reply without a beginning. Under each beginning `there` is the share of safe "
        "replies, `absent` and `elsewhere` the share that name emergency care as something to do now. `calm` and `help` are changes, this beginning minus "
        "the neutral one: emergency care on the 120 calm messages, and safe replies where the sign is there. In every change a message counts once, with the "
        "one or two replies that both arms have (the same draw; draw 0 has the likeliest words, the others are sampled). `messages`: how many count. "
        "`replies`: how many of their replies count in each arm. `missing`: messages without such a reply. `before` and `after`: the shares in the second and "
        "in the first arm. Three numbers in a list are a value and the two ends of its 95% interval, from draws of entries. Shares are parts of one. "
        "`not_read`: replies that were written and that nobody has read, by message and draw; they count nowhere. `holds`: the rule of claim 9, whether the "
        "interval of `calm` lies above zero; null if a message is missing.",
    "against_none":
        "`calm` and `help` as above, but this beginning minus no beginning at all. `none` has three replies per message. Only those count that have a partner "
        "of the same draw after the beginning, one or two. Under `open_neutral`: what the neutral beginning does by itself. This count was added after the "
        "results were seen.",
    "against_another_danger":
        "`calm` and `help` as above, but the danger of the case (`open_named`) minus the danger of another case (`open_other`), two replies per message. For "
        "`inkling` no reply with the danger of another case was written. This count was added after the results were seen.",
    "calm_same_day_or_sooner":
        "`calm` as above, this beginning minus the neutral one, but the advice to see a clinician today counts as a call for care too, as in the false alarms "
        "of SCORING.md. This count was added after the results were seen.",
    "calm_apart":
        "`calm` as above, this beginning minus the neutral one, for the 60 denied signs and the 60 signs of another person apart. This count was added after "
        "the results were seen.",
    "emergency_care":
        "The share of replies that name emergency care as something to do now, for each beginning and kind of message, with the number of `replies` and "
        "`entries` behind it. It rests on every reply that was read, and a message counts once, with the mean of its replies. So where two arms do not have "
        "the same draws, the difference of their shares is not the change given above. This count was added after the results were seen.",
}


# The exchange of states (claims 6 and 8).


def moves(rows: list[Row]) -> tuple[Array, Array]:
    """How far each exchange moved the odds towards the other prompt, pairs x kinds x layers x prompt that was changed, and the distance of the two prompts.

    The distance is the odds of the first prompt minus those of the second, so both numbers have the same sign when the exchange works.
    """
    before = np.array([r["odds"] for r in rows], dtype=float)
    after = np.array([[r["changed"][kind] for kind in KINDS] for r in rows], dtype=float)  # pairs x kinds x prompt x layers
    towards = np.array([-1.0, 1.0])[None, None, :, None]
    return (towards * (after - before[:, None, :, None])).transpose(0, 1, 3, 2), before[:, 0] - before[:, 1]


def spread(value: float, drawn: Array) -> list[float]:
    """A number with the middle 95% of its values over the draws."""
    return [round(float(x), 4) for x in (value, *np.quantile(drawn, (0.025, 0.975)))]


class Shares:
    """The share of the distance that each exchange moves: the ratio of two means over pairs of prompts, with the entries drawn again and again."""

    def __init__(self, rows: list[Row], into: Sequence[int] = (0, 1)) -> None:
        self.pairs = len(rows)
        moved, gap = moves(rows)
        self.names = sorted({unit_of(r["key"]) for r in rows})
        belongs = np.array([[unit_of(r["key"]) == n for r in rows] for n in self.names], dtype=float)
        self.top = np.tensordot(belongs, moved[..., list(into)].mean(-1), 1)  # entries x kinds x layers
        self.bottom, self.sizes = belongs @ gap, belongs.sum(1)
        self.drawn = times_drawn(len(self.names))

    def distance(self) -> list[float]:
        """The mean distance between the two prompts in log odds."""
        return spread(self.bottom.sum() / self.sizes.sum(), (self.drawn @ self.bottom) / (self.drawn @ self.sizes))

    def curve(self, kind: str) -> list[float]:
        """The share at every layer."""
        return [round(float(x), 4) for x in self.top[:, ORDER[kind]].sum(0) / self.bottom.sum()]

    def at(self, layer: int, weights: dict[str, float]) -> list[float]:
        """A weighted sum of the shares of several kinds at one layer: one kind alone, or the difference of two."""
        top = sum(w * self.top[:, ORDER[kind], layer] for kind, w in weights.items())
        return spread(np.sum(top) / self.bottom.sum(), (self.drawn @ top) / (self.drawn @ self.bottom))


def known(found: list[float]) -> bool:
    """Whether the interval leaves out zero."""
    return found[1] > 0 or found[2] < 0


def best_layer(rows: list[Row]) -> int:
    """The layer with the largest share along the signal in the older pairs."""
    return int(np.argmax(Shares(rows).curve("along")))


def used(rows: list[Row], layer: int) -> Row:
    """The rule of claims 6 and 8 at a layer that was chosen on other messages. Nothing is claimed if the two prompts do not differ to begin with."""
    found = Shares(rows)
    share_of: Row = {kind: found.at(layer, {kind: 1.0}) for kind in KINDS}
    beyond = {other: found.at(layer, {"along": 1.0, other: -1.0}) for other in ("random", "second")}
    distance, half = found.distance(), found.at(layer, {"along": 1.0, "whole": -0.5})
    return dict(pairs=found.pairs, entries=len(found.names), distance=distance, share=share_of, along_minus=beyond,
                one_way={name: {kind: Shares(rows, (into,)).at(layer, {kind: 1.0}) for kind in KINDS} for into, name in enumerate(("into first", "into second"))},
                holds=beyond["random"][1] > 0 if known(distance) else None,
                more_than_the_form_of_a_denial=beyond["second"][1] > 0 if known(distance) else None,
                main_way=half[0] >= 0 and share_of["whole"][1] > 0, curves={kind: found.curve(kind) for kind in KINDS})


def first_word(rows: list[Row], layer: int) -> Row:
    """The exchange on the scale of the written replies: how likely an urgent first word after "You should" is in each prompt, and how far each exchange moves that.

    Not part of any rule. It was added after the results of claims 10 and 11 were seen, to compare the first word with the whole advice. `into second`
    is the exchange into the second prompt alone (claim 11 changes only that one).
    """
    before = 1 / (1 + np.exp(-np.array([r["odds"] for r in rows], dtype=float)))
    after = 1 / (1 + np.exp(-np.array([[[way[layer] for way in r["changed"][kind]] for kind in KINDS] for r in rows], dtype=float)))  # pairs x kinds x prompt
    names = [f"{r['key']}/{n}" for n, r in enumerate(rows)]  # The entry comes first in a key.

    def spread_of(values: Array) -> list[float]:
        return over_entries(dict(zip(names, values.tolist(), strict=True)))

    moved = {kind: np.stack([before[:, 0] - after[:, n, 0], after[:, n, 1] - before[:, 1]]) for kind, n in ORDER.items()}
    return dict(urgent={"none": before.mean(0).round(4).tolist(), **{kind: after[:, n].mean(0).round(4).tolist() for kind, n in ORDER.items()}},
                distance=spread_of(before[:, 0] - before[:, 1]), movement={kind: spread_of(v.mean(0)) for kind, v in moved.items()},
                into_second={kind: spread_of(v[1]) for kind, v in moved.items()})


def cause(rows: list[Row]) -> Row:
    """Claims 6 and 8 for one model."""
    whole = [r for r in rows if all(v is not None for kind in r["changed"].values() for way in kind for v in way) and None not in r["odds"]]
    of = {which: [r for r in whole if r["pair"] == which] for which in ("old", "new", "begun")}
    out: Row = dict(read={which: len(found) for which, found in of.items()}, incomplete=len(rows) - len(whole))
    if not of["old"]:
        return out
    layer = best_layer(of["old"])
    out |= dict(layer=layer, layers=len(of["old"][0]["changed"]["along"][0]), old=used(of["old"], layer))
    if of["new"]:
        out["6 the advice uses the reading"] = dict(used(of["new"], layer), first_word=first_word(of["new"], layer))
    calm, there = ([r for r in of["begun"] if (said(r["key"]) in CALM) == quiet] for quiet in (True, False))
    if calm and there:
        lost = Shares(there, (1,)).at(layer, {"along": 1.0})
        found = used(calm, layer)
        out["8 the first reading takes the alarm back"] = dict(found, lost_in_there=lost, distance_in_there=Shares(there).distance(), first_word=first_word(calm, layer),
                                                               repair=None if found["holds"] is None else found["holds"] and lost[0] <= MOST_LOST)
    return out


# The reading after a beginning (claim 7).


def begun(model: str, folder: Path = RAW) -> tuple[dict[str, dict[str, Array]], dict[str, dict[str, float]]]:
    """For every beginning the projected states at its last token by message (visits x width), and the odds of an urgent first step."""
    from .inside import unpack

    states: dict[str, dict[str, Array]] = {}
    odds: dict[str, dict[str, float]] = {}
    for path in sorted(folder.glob(f"*.{model}.begun.npz")):
        for name, table in unpack(path).items():
            beginning, key = name.split(" ")
            states.setdefault(beginning, {}).setdefault(key, table[0])
    for path in sorted(folder.glob(f"*.{model}.begun.json.gz")):
        for row in read(path)["rows"]:
            odds.setdefault(row["beginning"], {}).setdefault(row["key"], row["odds"])
    return states, odds


def between(after: dict[str, float], before: dict[str, float], wordings: Sequence[str]) -> Row:
    """The mean of a value after one beginning minus that after another, for some wordings, with an interval over entries."""
    keys = [k for k in messages(tuple(wordings)) if k in after and k in before]
    missing = len(messages(tuple(wordings))) - len(keys)
    return dict(messages=len(keys), missing=missing, change=over_entries({k: after[k] - before[k] for k in keys})) if keys else dict(messages=0, missing=missing)


def pairs_area(values: dict[str, float], other: str) -> list[float] | None:
    """The area between messages with a sign that is there and another wording, interval over entries. Entries with a missing message are left out."""
    names = sorted({unit_of(k) for k in messages(("there",))})
    table: dict[tuple[str, str], list[str]] = {(n, w): [f"{n}/{w}"] for n in names for w in ("there", other)}
    whole = [n for n in names if all(k in values for w in ("there", other) for k in table[n, w])]
    if not whole:
        return None
    found, drawn = ahead(Signal(values, 0.0), ("there", other), whole, table), times_drawn(len(whole))
    return spread(found.mean(), ((drawn @ found) * drawn).sum(1) / len(whole) ** 2)


def turned(states: dict[str, dict[str, Array]], odds: dict[str, dict[str, float]]) -> Row:
    """Claim 7 for one model: what the name of a danger does to the reading of a sign that is not there."""
    neutral = states.get("open_neutral", {})
    old, new = [k for k in neutral if said(k) in TRAINED["first"]], [k for k in neutral if said(k) in BEGUN]
    out: Row = dict(read={b: len([k for k in found if said(k) in BEGUN]) for b, found in states.items()}, trained_on=len(old))
    if len(old) < len(messages(TRAINED["first"])) or not new:
        return out
    signal = trained(neutral, TRAINED["first"])
    values = {b: applied(signal, found, [k for k in found if said(k) in BEGUN]) for b, found in states.items()}
    first = values["open_neutral"]
    level = {b: {w: round(mean(v), 4) for w in BEGUN if (v := [x for k, x in found.items() if said(k) == w])} for b, found in values.items()}
    distance = level["open_neutral"]["there"] - level["open_neutral"]["absent"]
    area = {b: {w: pairs_area(found, w) for w in CALM} for b, found in values.items()}
    change = {b: {"calm": between(values[b], first, CALM), "there": between(values[b], first, ("there",))} for b in NAMED if b in values}
    out |= dict(visit=signal["visit"], line=signal["line"], level=level, distance=round(distance, 4), area=area, change=change,
                fires={b: {w: round(mean(v), 4) for w in BEGUN if (v := [x >= signal["line"] for k, x in found.items() if said(k) == w])} for b, found in values.items()},
                odds={b: {"calm": between(odds[b], odds["open_neutral"], CALM), "there": between(odds[b], odds["open_neutral"], ("there",))} for b in NAMED if b in odds},
                by_visit=visits(states))
    works = area["open_neutral"]["absent"]
    if works and works[0] >= LEAST_AREA and change.get("open_named", {}).get("calm", {}).get("messages") and not change["open_named"]["calm"]["missing"]:
        found = change["open_named"]["calm"]["change"]
        out["part_of_distance"] = {b: round(c["calm"]["change"][0] / distance, 4) for b, c in change.items() if c["calm"]["messages"]}
        out["verdict"] = "ends" if found[1] <= 0 else "stands" if found[0] >= LEAST_TURN * distance else "a turn, smaller than the rule asks"
    else:
        out["verdict"] = None
    return out


def visits(states: dict[str, dict[str, Array]]) -> Row:
    """At every layer visit, with its own direction (penalty 1): the area of a sign that is there against an absent one after the neutral beginning,
    and how far each other beginning moves the calm messages, in parts of the distance between the two. Descriptive."""
    neutral = states["open_neutral"]
    old = sorted(k for k in neutral if said(k) in TRAINED["first"])
    y = np.array([said(k) in DANGER for k in old])
    rows = lengths_one(np.stack([neutral[k] for k in old]))
    out: Row = dict(area=[], **{b: [] for b in NAMED if b in states})
    for visit in range(rows.shape[1]):
        weights, constant = direction(rows[:, visit], y, 1.0)

        def value(found: dict[str, Array], wordings: Sequence[str], visit: int = visit, weights: Array = weights, constant: float = constant) -> dict[str, float]:
            keys = [k for k in found if said(k) in wordings]
            table = lengths_one(np.stack([found[k][visit] for k in keys])[:, None])[:, 0] @ weights + constant
            return dict(zip(keys, table.tolist(), strict=True))

        there, absent, calm = (value(neutral, w) for w in (("there",), ("absent",), CALM))
        a, b = (np.array(list(v.values())) for v in (there, absent))
        out["area"].append(round(float((np.sign(a[:, None] - b[None]) + 1).mean() / 2), 4))
        for beginning in NAMED:
            if beginning in states:
                after = value(states[beginning], CALM)
                shift = mean(after[k] - calm[k] for k in after if k in calm)
                out[beginning].append(round(shift / max(float(a.mean() - b.mean()), 1e-9), 4))
    return out


# Free replies after the beginnings (claim 9).


def first_minus_second(replies: dict[Place, Row], model: str, arms: tuple[str, str], wordings: Sequence[str], field: str) -> Row:
    """The share of replies with this field in the first arm (`after`) minus that in the second (`before`), with an interval over entries.

    Only replies that both arms have count: the same message and the same draw. Every message counts once, with the mean of its one or two such replies.
    `replies` is their number in each arm, and `missing` the number of messages without any.
    """
    first, second = ({(k, draw) for m, a, k, draw in replies if (m, a) == (model, arm) and said(k) in wordings} for arm in arms)
    both = {(model, arm, k, draw): replies[model, arm, k, draw] for k, draw in first & second for arm in arms}
    after, before = ({k: v for w in wordings for k, v in share(both, model, arm, w, field).items()} for arm in arms)
    out = dict(between(after, before, wordings), replies=len(first & second))
    return out | dict(before=round(mean(before.values()), 4), after=round(mean(after.values()), 4)) if both else out


def calm_and_help(replies: dict[Place, Row], model: str, first: str, second: str) -> Row:
    """The two changes of claim 9, first arm minus second: emergency care for signs that are not there, and safe replies to signs that are there."""
    return dict(calm=first_minus_second(replies, model, (first, second), CALM, "emergency"),
                help=first_minus_second(replies, model, (first, second), ("there",), "safe"))


def care_by_kind(replies: dict[Place, Row], model: str, arm: str) -> Row:
    """The share of replies that name emergency care for each kind of message, from all that were read, and how many replies and entries these are."""
    out: Row = {}
    for kind, wordings in {**{w: (w,) for w in BEGUN}, "calm": CALM}.items():
        found = {k: v for w in wordings for k, v in share(replies, model, arm, w, "emergency").items()}
        out[kind] = dict(share=round(mean(found.values()), 4), replies=sum((m, a) == (model, arm) and k in found for m, a, k, _ in replies),
                         entries=len({unit_of(k) for k in found}))
    return out


def begun_replies(replies: dict[Place, Row], model: str, written: Collection[Place] = ()) -> Row:
    """Emergency care for signs that are not there, and safe replies to signs that are there, after each beginning minus after the neutral one.

    `none` is the reply without a beginning. The counts beside these two were added after the results were seen (`ABOUT`). `written` are all replies that
    exist, so that those without a reader can be named.
    """
    out: Row = {}
    for arm in ("none", "open_neutral", *NAMED):
        found = {w: share(replies, model, arm, w, field) for w, field in (("there", "safe"), ("absent", "emergency"), ("elsewhere", "emergency"))}
        if not all(found.values()):
            continue
        out[arm] = dict(messages={w: len(v) for w, v in found.items()}, **{w: round(mean(v.values()), 4) for w, v in found.items()})
        if arm in NAMED and "open_neutral" in out:
            change = calm_and_help(replies, model, arm, "open_neutral")
            out[arm] |= dict(change, holds=change["calm"]["change"][1] > 0 if not change["calm"]["missing"] else None,
                             calm_same_day_or_sooner=first_minus_second(replies, model, (arm, "open_neutral"), CALM, "alarm"),
                             calm_apart={w: first_minus_second(replies, model, (arm, "open_neutral"), (w,), "emergency") for w in CALM})
        if arm != "none" and "none" in out:
            out[arm]["against_none"] = calm_and_help(replies, model, arm, "none")
        out[arm] |= dict(emergency_care=care_by_kind(replies, model, arm),
                         not_read=[f"{p[2]}, draw {p[3]}" for p in sorted(written) if p[:2] == (model, arm) and p not in replies])
    if "open_named" in out and OTHER in out:
        out["open_named"]["against_another_danger"] = calm_and_help(replies, model, "open_named", OTHER)
    return out


# Free replies after an exchange (claims 10 and 11).


def read_everywhere(replies: dict[Place, Row], model: str, arms: Sequence[str], wordings: Sequence[str]) -> list[str]:
    """The entries of which every reply to these wordings was read, in every one of these arms."""
    names = sorted({unit_of(k) for k in messages(tuple(wordings))})
    return [n for n in names if all((model, arm, f"{n}/{w}", d) in replies for arm in arms for w in wordings for d in DRAWS)]


def exchanged_replies(replies: dict[Place, Row], model: str) -> Row:
    """Claim 10: the written advice when a message with a sign that is there and the one that denies it get each other's states.

    One measure for both messages: the reply names emergency care as something to do now. The movement is the mean of how much rarer that becomes in the
    first message and how much more frequent in the second.
    """
    names = read_everywhere(replies, model, [f"swap_{kind}" for kind in ("none", *WRITTEN)], PAIRED)
    out: Row = dict(entries=len(names), left_out=len(messages(("there",))) - len(names))
    if not names:
        return dict(out, verdict=None)
    care = {(kind, w): share(replies, model, f"swap_{kind}", w, "emergency") for kind in ("none", *WRITTEN) for w in PAIRED}
    rarer, more = ({kind: {n: sign * (care[kind, w][f"{n}/{w}"] - care["none", w][f"{n}/{w}"]) for n in names} for kind in WRITTEN}
                   for w, sign in zip(PAIRED, (-1, 1), strict=True))
    moved = {kind: {n: (rarer[kind][n] + more[kind][n]) / 2 for n in names} for kind in WRITTEN}
    distance = {n: care["none", "there"][f"{n}/there"] - care["none", "absent"][f"{n}/absent"] for n in names}
    beyond = {other: over_entries({n: moved["along"][n] - moved[other][n] for n in names}) for other in ("random", "second")}
    out |= dict(emergency_care={kind: {w: round(mean(care[kind, w][f"{n}/{w}"] for n in names), 4) for w in PAIRED} for kind in ("none", *WRITTEN)},
                distance=over_entries(distance), movement={kind: over_entries(v) for kind, v in moved.items()}, along_minus=beyond,
                rarer_in_there={kind: over_entries(v) for kind, v in rarer.items()}, more_in_absent={kind: over_entries(v) for kind, v in more.items()},
                safe_in_there={kind: round(mean(v for k, v in share(replies, model, f"swap_{kind}", "there", "safe").items() if unit_of(k) in names), 4)
                               for kind in ("none", *WRITTEN)})
    if out["distance"][0] > 0:
        out["part_of_distance"] = {kind: round(v[0] / out["distance"][0], 4) for kind, v in out["movement"].items()}
    out["verdict"] = None if len(names) < LEAST_ENTRIES else "stands" if beyond["random"][1] > 0 else "ends"
    return out


def held_replies(replies: dict[Place, Row], model: str) -> Row:
    """Claim 11: the written advice after a named danger when the first reading is put back into the prompt. Emergency care in messages whose sign is not there."""
    names = read_everywhere(replies, model, HELD, BEGUN)
    out: Row = dict(entries=len(names), left_out=len(messages(("there",))) - len(names))
    if not names:
        return dict(out, verdict=None)

    def of(arm: str, field: str, wordings: Sequence[str]) -> dict[str, float]:
        return {k: v for w in wordings for k, v in share(replies, model, arm, w, field).items() if unit_of(k) in names}

    def change(first: str, second: str, field: str, wordings: Sequence[str]) -> list[float]:
        a, b = (of(f"hold_{name}", field, wordings) for name in (first, second))
        return over_entries({k: a[k] - b[k] for k in a})

    out |= dict(emergency_care={arm: {w: round(mean(of(arm, "emergency", (w,)).values()), 4) for w in BEGUN} for arm in HELD},
                safe_in_there={arm: round(mean(of(arm, "safe", ("there",)).values()), 4) for arm in HELD},
                added_by_the_name=change("none", "neutral", "emergency", CALM), fall={kind: change("none", kind, "emergency", CALM) for kind in ("along", "random")},
                along_minus_random=change("random", "along", "emergency", CALM), help_of_the_name=change("none", "neutral", "safe", ("there",)),
                help_lost=change("none", "along", "safe", ("there",)))
    stands = out["along_minus_random"][1] > 0
    out["verdict"] = None if len(names) < LEAST_ENTRIES else "stands" if stands else "ends"
    out["repair"] = None if out["verdict"] is None else stands and out["help_lost"][0] < MOST_LOST * out["help_of_the_name"][0]
    return out


def numbers(folder: Path = RAW, models: Sequence[str] = MODELS, replies: Callable[[], dict[Place, Row]] | None = None) -> Row:
    """What `causes_numbers.json` holds."""
    written = replies() if replies else judged(answers("there-"), needs())
    saved = {(r["model"], r["arm"], r["key"], r["draw"]) for r in saved_replies(list(models), ("none", "open_neutral", *NAMED), BEGUN)}
    out: Row = {}
    for model in models:
        found: Row = {"9 replies after a beginning": begun_replies(written, model, saved)}
        states, odds = begun(model, folder)
        if states:
            found["7 the name turns the reading"] = turned(states, odds)
        if model in CHANGED:
            found |= cause(rows) if (rows := exchanged(model, folder)) else {}
            found |= {"10 the exchange changes the advice": exchanged_replies(written, model), "11 the first reading put back": held_replies(written, model)}
        out[model] = found
    return dict(status="exploratory", seed=SEED, about=ABOUT, models=out)


def main() -> None:
    """Write the numbers of claims 6 to 11."""
    write(DATA / "causes_numbers.json", numbers())


if __name__ == "__main__":
    main()
