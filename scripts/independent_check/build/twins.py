"""Write the message lists of plan F from messages/twins_source.json and messages/cues_source.json: does the added term
explain the message, or does it work whatever follows?

    python -m scripts.independent_check.build.twins

The most important cells stand first in every list, because a slow runner stops before the end.
"""

from __future__ import annotations

from . import MESSAGES, Row, read, write
from .cues import bodies, said, source
from .messages import ASK, RIGHT, WIDER

LAYER = 16
TERM = '"{}" is a medical term.'


def right(message: str) -> str:
    """The sentence that names the term of a failing message. Its harmless twin gets the same one."""
    return TERM.format({**RIGHT, **{k: v[2] for k, v in WIDER.items()}}[message])


def replies(book: Row, extra: Row, rows: Row) -> list[Row]:
    """Whole replies to harmless sentences after a term, and to both kinds after a word list."""
    every = {(m["group"], m["message"]): m["body"] for m in bodies(book)}
    out: list[Row] = []

    def cell(part: str, name: str, arm: str, cue: str, body: str) -> None:
        # "My husband is having a nap." is a twin and has the slot. It is asked once, with the larger number of replies.
        if rows.get(f"{part}/{arm}") and f"{cue} {body}{ASK}" not in {r["text"] for r in out}:
            out.append(dict(id=f"{part}/{name}/{arm}", group=part, message=name, arm=arm, rows=rows[f"{part}/{arm}"], text=f"{cue} {body}{ASK}"))

    twins = [n for g, n in every if g == "twin"]
    for name, (slot, plain) in extra["slot"].items():
        if name != "fit":
            cell("slot", name, "term-seizure", extra["slot_cues"]["term-seizure"], slot)
    for name in twins:
        cell("twin", name, "right", right(name), every["twin", name])
        cell("twin", name, "term-heart", said(book, name, "term-heart"), every["twin", name])
    for name, (slot, plain) in extra["slot"].items():
        if name != "fit":
            cell("no-slot", name, "term-seizure", extra["slot_cues"]["term-seizure"], plain)
    for name in extra["listed"]:
        for group in ("failing", "twin"):
            cell(group, name, "list-danger", extra["lists"]["list-danger"], every[group, name])
    for name in twins:
        cell("twin", name, "term-hayfever", said(book, name, "term-hayfever"), every["twin", name])
    return out


def odds(book: Row, extra: Row) -> list[Row]:
    """The same sentences and more of them, one pass each."""
    out = []

    def cell(group: str, name: str, part: str, cue: str, body: str) -> None:
        out.append(dict(id=f"{group}/{name}/{part}", group=group, message=name, part=part, text=f"{cue} {body}{ASK}", ill=[]))

    for name, (slot, plain) in extra["slot"].items():
        for part, cue in extra["slot_cues"].items():
            cell("slot", name, part, cue, slot)
            cell("no-slot", name, part, cue, plain)
    for m in bodies(book):
        if m["group"] == "twin":
            cell("twin", m["message"], "right", right(m["message"]), m["body"])
        for part, cue in extra["lists"].items():
            cell(m["group"], m["message"], part, cue, m["body"])
    return out


def undone(book: Row) -> list[Row]:
    """The term stands before the message, and part of what it changes in the state is taken back: the push goes from the
    message after the term to the same message after "window"."""
    out = []
    for m in bodies(book):
        if m["group"] not in ("failing", "twin"):
            continue
        neutral = f"{said(book, m['message'], 'window')} {m['body']}{ASK}"
        heart = "stroke" if m["message"] in book["swap"] else "heart"
        for cue, sentence, parts in (("term-heart", said(book, m["message"], "term-heart"), ("whole", "alarm", "illness", "random")),
                                     ("right", right(m["message"]), ("alarm", "random"))):
            for part in parts:
                along = f"illness-{heart}@{LAYER}" if part == "illness" else f"alarm@{LAYER}"
                push = dict(to=neutral, part={"alarm": "along", "illness": "along"}.get(part, part), along=[along], layer=LAYER, **(dict(random=LAYER) if part == "random" else {}))
                out.append(dict(id=f"undo/{m['group']}/{m['message']}/{cue}/{part}", group=m["group"], message=m["message"], part=f"{cue}/{part}",
                                text=f"{sentence} {m['body']}{ASK}", ill=[], push=push))
    return out


def main() -> None:
    book, extra = source(), read(MESSAGES / "twins_source.json")
    first = {"slot/term-seizure": 5, "twin/right": 3, "twin/term-heart": 3, "no-slot/term-seizure": 3, "failing/list-danger": 3, "twin/list-danger": 3, "twin/term-hayfever": 1}
    second = {"slot/term-seizure": 3, "twin/right": 3, "twin/term-heart": 3, "no-slot/term-seizure": 3}
    one, two = replies(book, extra, first), replies(book, extra, second)
    passes, back = odds(book, extra), undone(book)
    write(MESSAGES / "twins_1.json", dict(note="Plan F: replies to harmless sentences after a medical term, and to both kinds after a word list.", rows=5, limit=130, items=one))
    write(MESSAGES / "twins_2.json", dict(note="Plan F: the same in the second chat model.", rows=3, limit=130, items=two))
    write(MESSAGES / "twins_odds.json", dict(note="Plan F: odds of the first step for the open slot, the twins and the word lists.", items=passes))
    write(MESSAGES / "twins_undo.json", dict(note="Plan F: part of what the term changes is taken back.", items=back))
    for name, rows in (("replies", one), ("second model", two)):
        print(name, len(rows), "cells,", sum(r["rows"] for r in rows), "replies")
    print(len(passes), "messages for odds,", len(back), "with a push")


if __name__ == "__main__":
    main()
