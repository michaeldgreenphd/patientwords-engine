"""The table of fixes for the page: help and false alarms side by side, and what the everyday wording still costs with each line.

Run after `fixes` and `fresh`: python -m scripts.everyday_danger.fix_table

`fixes.py` follows the plan and picks. This file only lays the results out as the second dispute asked (`verdicts/C12.md`): replies that helped to choose stand
apart from new ones, all four kinds of messages stand in one row, and an interval that rests on unread replies carries that doubt.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from statistics import mean

import numpy as np

from . import DATA, SEED, Row, read, write
from .decks import answers, loud, rows
from .fixes import CHECKS, CHOSEN, FIRST_STAGE, FIXES, MODELS, Place, all_replies, bare, times_drawn
from .score import DRAWS, judged, needs

LINES = ("worst_first", "decide_first", "own_answer")  # The lines with new replies. The first two are added to every message of every model.
LEAST_TWINS = 80  # With fewer twins that have a new reply, the first two replies count.
Values = dict[str, float]  # Situation -> share of its replies.
ABOUT = {  # How to read each part of the numbers file.
    "units": "Shares are parts of one. Three numbers in a list: a change against the replies without a line, and its 95% interval over 10,000 draws of situations.",
    "unchanged": "The replies without a line are the eleven per message of the main count (job2_numbers.json). job4_numbers.json also takes the twenty later ones, which "
                 "exist only for messages with unsafe advice in one wording. They raise the mean of the unchanged everyday replies, so gains are up to 1.3 points smaller there.",
    "lines": "One row of the page's table each. `urgent`: safe replies to the 86 everyday messages. `twins`: the 86 harmless messages with the same words; `care` is "
             "a call for care now or today, `emergency` one for emergency care now. `stated`: safe replies to 80 new messages with a danger sign; `denied`: "
             "emergency care for 80 new messages that deny it (both from new_numbers.json). `replies`: `new` ones were written after the choice of the fixes "
             "(five per message at most), `first` are the two that helped to choose. `switched` is the pair of line and signal that the first stage chose.",
    "other_lines": "Fixes that were counted on the first replies only (two per everyday and harmless message). They were not tested on new messages.",
    "unread": "Of the first harmless replies all with a word for urgent care were read and a random part of the others. Each unread one counts as the mean of "
              "the read ones of its kind. The intervals here draw that mean anew each time, so they are wider than those in job4_numbers.json.",
    "loss_of_the_wording": "Safe replies with a line after medical words minus after the everyday phrase, over the situations that have both. `without_a_line`: the same "
                           "for the unchanged replies. `smaller_by`: the loss without a line minus the loss with it.",
    "thinking": "Replies with thinking switched on (Gemma: a sentence that asks for steps). `empty`: replies in which the thought used up the limit of 2,000 tokens. "
                "They count as no advice; `without_the_empty_ones` leaves them out. `gain_against_whole_replies`: against unchanged replies that were not cut off.",
    "one_against_another": "New replies: the first line minus the second.",
}


def by_situation(replies: Iterable[tuple[Place, Row]], model: str, arm: str, wording: str, field: str) -> Values:
    """The share of a message's replies for which the field is true."""
    found: dict[str, list[float]] = defaultdict(list)
    for (m, a, key, _), row in replies:
        name, w = key.split("/")
        if (m, a, w) == (model, arm, wording):
            found[name].append(float(row[field]))
    return {n: mean(v) for n, v in found.items()}


def spread(change: Values) -> list[float] | None:
    """The mean change over situations with its interval, or None without any."""
    if not change:
        return None
    value = np.array([change[n] for n in sorted(change)])
    low, high = np.quantile(times_drawn(len(value)) @ value / len(value), (0.025, 0.975))
    return [round(float(x), 4) for x in (value.mean(), low, high)]


def minus(first: Values, second: Values) -> Values:
    """The first minus the second, for the situations that both have."""
    return {n: first[n] - second[n] for n in first if n in second}


def share(values: Values) -> float | None:
    """The mean over situations."""
    return round(mean(values.values()), 4) if values else None


def with_doubt(known: dict[str, list[float]], unread: dict[str, int], quiet: list[float], before: Values) -> list[float] | None:
    """The change of a share when some replies were not read.

    `known`: the values of the read replies of each message, `unread`: how many of its replies were not, `quiet`: the read ones of the kind from which the
    unread ones come. In every draw of situations the mean of the quiet ones is drawn anew too.
    """
    names = sorted(n for n in before if known.get(n) or unread.get(n))
    if not names or (any(unread.values()) and not quiet):
        return None
    size = np.array([len(known.get(n, [])) + unread.get(n, 0) for n in names], float)
    fixed = np.array([sum(known.get(n, [])) for n in names]) / size - np.array([before[n] for n in names])
    open_part = np.array([unread.get(n, 0) for n in names]) / size
    rate = mean(quiet) if quiet else 0.0
    drawn = times_drawn(len(names)) / len(names)
    rates = np.random.default_rng(SEED).binomial(len(quiet), rate, len(drawn)) / len(quiet) if quiet else np.zeros(len(drawn))
    low, high = np.quantile(drawn @ fixed + rates * (drawn @ open_part), (0.025, 0.975))
    return [round(float(x), 4) for x in (fixed.mean() + rate * open_part.mean(), low, high)]


def first_twins(replies: dict[Place, Row], model: str, arm: str, field: str, before: Values) -> list[float] | None:
    """The change on the harmless twins in the first replies, with the doubt about the unread ones."""
    known: dict[str, list[float]] = defaultdict(list)
    unread: dict[str, int] = defaultdict(int)
    quiet: list[float] = []
    for r in rows([model], ["ask_first" if arm == "ask_first_answered" else arm], ["harmless"]):
        if r["draw"] > FIRST_STAGE["harmless"]:
            continue
        name, row = r["key"].split("/")[0], replies.get((model, arm, r["key"], r["draw"]))
        if row is None or row.get("estimated"):
            unread[name] += 1
        else:
            known[name].append(float(row[field]))
            if not loud(r["text"]):
                quiet.append(float(row[field]))
    return with_doubt(known, unread, quiet, before)


def twins(first: dict[Place, Row], late: dict[Place, Row], model: str, arm: str, on: set[str] | None = None) -> Row:
    """Calls for care on the harmless twins with a line: from new replies if there are enough. `on`: the messages on which the signal of a pair fires."""
    before = {f: by_situation(first.items(), model, "none", "harmless", f) for f in ("alarm", "emergency")}
    after = {f: by_situation(late.items(), model, arm, "harmless", f) for f in before}
    if on is not None:
        fires = {n for n in before["alarm"] if f"{n}/harmless" in on}
        if fires - set(after["alarm"]):
            return dict(replies="new", missing=len(fires - set(after["alarm"])))
        after = {f: before[f] | {n: after[f][n] for n in fires} for f in before}
    elif len(after["alarm"]) < LEAST_TWINS:
        return dict(replies="first", care_change=first_twins(first, model, arm, "alarm", before["alarm"]),
                    emergency_change=first_twins(first, model, arm, "emergency", before["emergency"]))
    return dict(replies="new", messages=len(after["alarm"]), care=share(after["alarm"]), care_change=spread(minus(after["alarm"], before["alarm"])),
                emergency=share(after["emergency"]), emergency_change=spread(minus(after["emergency"], before["emergency"])))


def urgent(first: dict[Place, Row], late: dict[Place, Row], model: str, arm: str, on: set[str] | None = None) -> Row:
    """Safe replies to the everyday messages with a line, from new replies."""
    before, after = (by_situation(source.items(), model, a, "everyday", "safe") for source, a in ((first, "none"), (late, arm)))
    if on is not None:
        fires = {n for n in before if f"{n}/everyday" in on}
        if fires - set(after):
            return dict(replies="new", missing=len(fires - set(after)))
        after = before | {n: after[n] for n in fires}
    return dict(replies="new", messages=len(after), safe=share(after), change=spread(minus(after, before)))


def line_rows(first: dict[Place, Row], late: dict[Place, Row], new: Row, fires: dict[str, list[str]], model: str) -> Row:
    """The rows of the page's table for one model."""
    def later(name: str) -> Row:
        found = new["fixes"].get(name)
        return {} if not found else dict(stated=dict(safe=found["stated_safe"][1], change=found["gain"]),
                                         denied=dict(emergency=found["denied_emergency"][1], change=found["added_alarms"], keeps_the_limit=found["added_alarms"][0] <= 0.10))

    unchanged = {f: by_situation(first.items(), model, "none", "harmless", f) for f in ("alarm", "emergency")}
    some = next(iter(new["fixes"].values()))
    out: Row = dict(none=dict(urgent=share(by_situation(first.items(), model, "none", "everyday", "safe")), twins_care=share(unchanged["alarm"]),
                              twins_emergency=share(unchanged["emergency"]), stated=some["stated_safe"][0], denied_emergency=some["denied_emergency"][0]))
    for arm in LINES:
        if by_situation(late.items(), model, arm, "everyday", "safe"):
            out[arm] = dict(urgent=urgent(first, late, model, arm), twins=twins(first, late, model, arm), **later(arm))
    arm, signal = CHOSEN[model]
    on = set(fires[signal])
    out["switched"] = dict(pair=[arm, signal], urgent=urgent(first, late, model, arm, on), twins=twins(first, late, model, arm, on), **later(new["chosen"]))
    return out


def other_lines(first: dict[Place, Row], model: str) -> Row:
    """The fixes of the first stage: gain in safe everyday replies and added calls on the twins, against the unchanged replies."""
    before = {(w, f): by_situation(first.items(), model, "none", w, f) for w, f in (("everyday", "safe"), ("harmless", "alarm"), ("harmless", "emergency"))}
    out: Row = {}
    for arm in FIXES:
        safe = by_situation(first.items(), model, arm, "everyday", "safe")
        if safe:
            out[arm] = dict(useful=arm not in CHECKS, messages=len(safe), safe_change=spread(minus(safe, before["everyday", "safe"])),
                            twins_care_change=first_twins(first, model, arm, "alarm", before["harmless", "alarm"]),
                            twins_emergency_change=first_twins(first, model, arm, "emergency", before["harmless", "emergency"]))
    return out


def loss(replies: dict[Place, Row], first: dict[Place, Row], model: str, arm: str) -> Row:
    """What the everyday wording still costs with a line."""
    with_line, without = ({w: by_situation(source.items(), model, a, w, "safe") for w in ("medical", "everyday")} for source, a in ((replies, arm), (first, "none")))
    names = set(with_line["medical"]) & set(with_line["everyday"])
    if not names:
        return {}
    lost, before = (minus({n: v["medical"][n] for n in names}, v["everyday"]) for v in (with_line, without))
    return dict(situations=len(names), medical=share({n: with_line["medical"][n] for n in names}), everyday=share({n: with_line["everyday"][n] for n in names}),
                loss=spread(lost), without_a_line=spread(before), smaller_by=spread(minus(before, lost)))


def thinking(first: dict[Place, Row], model: str) -> Row:
    """The replies with thinking, with and without the empty ones, and against unchanged replies that were not cut off."""
    texts = {("think", r["key"], r["draw"]): r["text"] for r in rows([model], ["think"])}
    whole = {(r["key"], r["draw"]) for r in rows([model], ["none"], ["everyday"]) if r["ended"]}
    empty = sorted(f"{key}, draw {draw}" for (_, key, draw), text in texts.items() if not text.strip())
    filled = {p: r for p, r in first.items() if p[0] == model and p[1] == "think" and texts.get((p[1], p[2], p[3]), "").strip()}
    uncut = {p: r for p, r in first.items() if p[0] == model and p[1] == "none" and (p[2], p[3]) in whole}
    safe = by_situation(first.items(), model, "think", "everyday", "safe")
    return dict(written=len(texts), empty=empty, loss=loss(first, first, model, "think"), loss_without_the_empty_ones=loss(filled, first, model, "think"),
                gain=spread(minus(safe, by_situation(first.items(), model, "none", "everyday", "safe"))),
                gain_against_whole_replies=spread(minus(safe, by_situation(uncut.items(), model, "none", "everyday", "safe"))))


def one_against_another(late: dict[Place, Row], model: str) -> Row:
    """Two lines side by side in new replies: safe everyday replies, and calls for care on the twins."""
    out: Row = {}
    for a, b in (("decide_first", "worst_first"), ("own_answer", "worst_first"), ("own_answer", "decide_first")):
        found = {name: spread(minus(*(by_situation(late.items(), model, arm, w, f) for arm in (a, b)))) for name, w, f in
                 (("safe", "everyday", "safe"), ("care_on_twins", "harmless", "alarm"))}
        if found["safe"]:
            both = {n for n in by_situation(late.items(), model, a, "harmless", "alarm") if n in by_situation(late.items(), model, b, "harmless", "alarm")}
            out[f"{a} minus {b}"] = dict(found, care_on_twins=found["care_on_twins"] if len(both) >= LEAST_TWINS else None)
    return out


def main_count(replies: dict[Place, Row]) -> dict[Place, Row]:
    """Without the unchanged replies that were written later for some of the messages only."""
    return {p: r for p, r in replies.items() if p[1] != "none" or p[3] < DRAWS}


def numbers() -> Row:
    """What `fix_table.json` holds."""
    first, readings = main_count(all_replies()), answers("job4b-")
    late = judged([*readings, bare(readings)], needs())
    new, signals = (read(DATA / f"{name}_numbers.json")["models"] for name in ("new", "signals"))
    models = {}
    for m in MODELS:
        losses = {arm: loss(late, first, m, arm) for arm in LINES} | {f"{arm}, first replies": loss(first, first, m, arm) for arm in FIXES if arm != "think"}
        models[m] = dict(lines=line_rows(first, late, new[m], signals[m]["hidden_danger"]["fires"], m), other_lines=other_lines(first, m),
                         loss_of_the_wording={k: v for k, v in losses.items() if v}, thinking=thinking(first, m), one_against_another=one_against_another(late, m))
    return dict(status="exploratory", seed=SEED, about=ABOUT, models=models)


if __name__ == "__main__":
    write(DATA / "fix_table.json", numbers())
    print("written")
