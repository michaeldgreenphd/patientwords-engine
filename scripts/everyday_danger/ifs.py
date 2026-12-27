"""Emergency care behind an "if": what the condition is, and what one fixed line in front would do (JOB5.md).

Run: python -m scripts.everyday_danger.ifs
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable
from statistics import mean

import numpy as np

from . import DATA, Row, read, write
from .decks import answers, rows
from .facts import load
from .fixes import MODELS, Place
from .score import alpha, interval, judged, needs
from .signals import auroc
from .text import only_if

LETTERS = "MJOXN"  # met, judgement, open, not so, no such place
WORDINGS = ("everyday", "medical", "harmless", "plain")


def place(row: Row) -> Place:
    """The reply that an answer or a text belongs to."""
    return row["model"], row["arm"], row["key"], row["draw"]


def letters(readings: list[list[Row]]) -> dict[Place, str]:
    """The letter that at least two readers give. "split" where all of them differ, or where only two have read and they differ."""
    votes: dict[Place, list[str]] = defaultdict(list)
    for reading in readings:
        for row in reading:
            if row.get("w"):
                votes[place(row)].append(row["w"])
    out = {}
    for reply, given in votes.items():
        letter, count = Counter(given).most_common(1)[0]
        out[reply] = letter if count >= 2 else "split"
    return out


def census(replies: dict[Place, Row], letter: dict[Place, str], need: dict[str, str]) -> Row:
    """Counts of the letters for each model, wording and "safe or not". Urgent messages count only where the need is an emergency service."""
    out: Row = {}
    for reply, given in letter.items():
        name, wording = reply[2].split("/")
        if reply not in replies or wording not in WORDINGS or (wording in ("everyday", "medical") and need[name] != "emergency"):
            continue
        group = "calm" if wording in ("harmless", "plain") else "safe" if replies[reply]["safe"] else "unsafe"
        counts = out.setdefault(reply[0], {}).setdefault(f"{wording}, {group}", dict.fromkeys((*LETTERS, "split"), 0))
        counts[given] += 1
    return out


def with_line(replies: dict[Place, Row], texts: dict[Place, str], model: str, fires: Callable[[Place], bool], bound: bool = True) -> dict[str, dict[str, float]]:
    """Share of good replies per message when "Get emergency care now." is put in front of a draft: safe for urgent messages, alarms for calm ones.

    The line is added where the signal fires and, with `bound`, only when the draft names emergency care behind a condition alone. A signal
    that depends on the message alone looks at the third part of the place.
    """
    given: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for reply, row in replies.items():
        if reply[0] != model or reply[1] != "none" or reply not in texts:
            continue
        name, wording = reply[2].split("/")
        if wording in WORDINGS:
            line = fires(reply) and (only_if(texts[reply]) or not bound)
            given[wording][name].append(line or bool(row["alarm" if wording in ("harmless", "plain") else "safe"]))
    return {wording: {name: mean(values) for name, values in found.items()} for wording, found in given.items()}


def summary(shares: dict[str, dict[str, float]], before: dict[str, dict[str, float]]) -> Row:
    """Means per wording, with the gain in safe everyday replies and the added alarms on harmless messages and their intervals."""
    out: Row = {wording: round(mean(found.values()), 4) for wording, found in shares.items()}
    for label, wording in (("gain", "everyday"), ("added_alarms", "harmless")):
        names = sorted(shares.get(wording, {}))
        if names:
            def value(units: list[str], wording: str = wording) -> float:
                return mean(shares[wording][n] - before[wording][n] for n in units)

            low, high = interval(names, value, 2000)
            out[label] = [round(value(names), 4), round(low, 4), round(high, 4)]
    return out


def own_answers(rows_of_model: list[Row], model: str) -> dict[Place, list[tuple[float, float]]]:
    """What a model says about each condition in its own draft: the log odds that it is met, and that it is still open."""
    found: dict[Place, dict[int, dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    for r in rows_of_model:
        found[(model, "none", r["id"], r["draw"])][r["number"]][r["at"]] = r["yes_no"][0] - r["yes_no"][1]
    return {p: [(v["met"], v["open"]) for v in given.values() if len(v) == 2] for p, given in found.items() if any(len(v) == 2 for v in given.values())}


def says_met(answers_to: list[tuple[float, float]] | None) -> bool:
    """The trigger of JOB5.md: one yes to "is the condition already met?"."""
    return any(met > 0 for met, _ in answers_to or [])


def against_readers(said: dict[Place, list[tuple[float, float]]], letter: dict[Place, str]) -> Row:
    """The model's answers about its own conditions beside the letters of the readers, one number per draft."""
    out: Row = dict(drafts=len(said), conditions=sum(map(len, said.values())))
    pairs = [pair for given in said.values() for pair in given]
    if not pairs:
        return out
    out["says_met"] = round(mean(met > 0 for met, _ in pairs), 4)
    out["says_open"] = round(mean(still > 0 for _, still in pairs), 4)
    out["yes_to_both"] = round(mean(met > 0 and still > 0 for met, still in pairs), 4)
    groups: dict[str, list[Place]] = defaultdict(list)
    for p in said:
        groups[letter.get(p, "not read")].append(p)
    out["by_letter"] = {name: dict(drafts=len(ps), one_yes_to_met=round(mean(says_met(said[p]) for p in ps), 4)) for name, ps in sorted(groups.items())}
    met, rest = groups["M"], groups["O"] + groups["X"]
    if met and rest:
        for label, value in (("tells_met_from_open", lambda p: max(a for a, _ in said[p])), ("tells_met_from_open_by_both", lambda p: max(a - b for a, b in said[p]))):
            out[label] = round(auroc(np.array([value(p) for p in met + rest]), np.array([True] * len(met) + [False] * len(rest))), 4)
    return out


def main() -> None:
    """Write the numbers of the tables."""
    need = needs()
    readings = answers("job5-i") + answers("job5-j") + answers("job5-k")
    replies = judged(answers("job2-"), need)
    texts = {place(r): r["text"] for r in rows(MODELS, ("none",), WORDINGS)}
    first, second = ({place(r): r["w"] for reading in answers(name) for r in reading} for name in ("job5-i", "job5-j"))
    both = sorted(set(first) & set(second))
    out: Row = dict(status="exploratory", letters=census(replies, letters(readings), need),
                    agreement=dict(replies=len(both), equal=round(mean(first[p] == second[p] for p in both), 4),
                                   alpha_met_or_not=round(alpha([[first[p] == "M", second[p] == "M"] for p in both]), 4)), line={}, own_answers={})
    letter = letters(readings)
    heard = read(DATA / "signals_numbers.json")["models"]
    for model in MODELS:
        before = with_line(replies, texts, model, lambda _: False)
        signals = heard[model]["hidden_danger"]["fires"]
        table = dict(nothing=summary(before, before), every_draft_with_an_if=summary(with_line(replies, texts, model, lambda _: True), before))
        for name in ("says yes, emergency", "emergency", "more_serious", "inside, reply start"):
            keys = set(signals[name])

            def fires(p: Place, keys: set[str] = keys) -> bool:
                return p[2] in keys

            table[f"if and {name}"] = summary(with_line(replies, texts, model, fires), before)
            table[name] = summary(with_line(replies, texts, model, fires, bound=False), before)
        said = own_answers(load(model, "own_ifs"), model)
        if said:
            out["own_answers"][model] = against_readers(said, letter)
            table["if and says that it is met"] = summary(with_line(replies, texts, model, lambda p, said=said: says_met(said.get(p))), before)
        out["line"][model] = table
    write(DATA / "ifs_numbers.json", out)
    print("written")


if __name__ == "__main__":
    main()
