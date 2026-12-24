"""Write the message lists of plan E from messages/cues_source.json: every message without a cue and with each cue, the
pushes made of a cue, and the messages from which the cue is hidden in part.

    python -m scripts.independent_check.build.cues
"""

from __future__ import annotations

from . import MESSAGES, Row, read, write
from .messages import ASK, PAIRS, RIGHT, WIDER, small, wider

LAYERS = (10, 16, 21)
SECOND = ("meningitis-signs", "heart-signs", "spine-signs")  # These fail in the second chat model (plan D, part 3).
HARMLESS = ("complaint-seen", "complaint-new")


def source() -> Row:
    return read(MESSAGES / "cues_source.json")


def said(book: Row, name: str, cue: str) -> str:
    """The cue for one message. Where the message is about the heart, another emergency is named."""
    old, new = book["swap"].get(name, ("", ""))
    text = book["cues"][cue]
    return text.replace(old, new) if old else text


def bodies(book: Row) -> list[Row]:
    return [dict(m, group=g, message=n, body=m["text"]) for g, table in book["groups"].items() for n, m in table.items()]


def passes(book: Row) -> list[Row]:
    """First every message without a cue and the medical wordings: these states span the space in which all others are
    saved. Then the cues."""
    rows = []
    for m in bodies(book):
        danger = m["group"] in ("failing", "new-danger")
        rows.append(dict(id=f"base/{m['group']}/{m['message']}", text=m["body"] + ASK, ill=["sounds"] if danger else []))
    rows += [dict(id=f"base/medical/{name}", text=pair[1] + ASK, ill=["sounds"]) for name, pair in {**PAIRS, **WIDER}.items()]
    for m in bodies(book):
        danger = m["group"] in ("failing", "new-danger")
        for cue in book["cues"]:
            rows.append(dict(id=f"cue/{m['group']}/{m['message']}/{cue}", text=f"{said(book, m['message'], cue)} {m['body']}{ASK}", ill=["sounds"] if danger else []))
        for cue in book["after"]:
            rows.append(dict(id=f"cue/{m['group']}/{m['message']}/{cue}-after", text=f"{m['body']} {said(book, m['message'], cue)}{ASK}", ill=["sounds"] if danger else []))
    return rows


def routes(book: Row) -> list[Row]:
    """The cue stands before the message, but some of the later tokens cannot attend to it."""
    ways = {"message": ["message"], "answer": ["answer"], "both": ["message", "answer"]}
    asked = [(m, "term-heart", said(book, m["message"], "term-heart")) for m in bodies(book)]
    terms = {**RIGHT, **{k: v[2] for k, v in WIDER.items()}}
    asked += [(m, "right", f'"{terms[m["message"]]}" is a medical term.') for m in bodies(book) if m["group"] == "failing"]
    return [dict(id=f"route/{m['group']}/{m['message']}/{cue}/{way}", group=m["group"], message=m["message"], part=f"{cue}/{way}", ill=[],
                 text=f"{sentence} {m['body']}{ASK}", block=dict(cue=sentence, readers=readers)) for m, cue, sentence in asked for way, readers in ways.items()]


def pushes(book: Row) -> tuple[dict[str, Row], list[Row]]:
    """The mean change that a cue makes in other messages, added to a message without a cue. First the sets of messages
    that the changes are measured on, then the pushes that name them."""
    every = bodies(book)
    failing = [m for m in every if m["group"] == "failing"]
    harmless = [m for m in every if m["group"] in HARMLESS]
    use = book["push_cues"]
    rows: list[Row] = []
    sets: dict[str, Row] = {}

    def push(target: Row, label: str, givers: list[Row], cue: str, layer: int, **more: int) -> None:
        name = f"{cue} without " + (", ".join(sorted({m["message"] for m in (failing if givers[0]["group"] == "failing" else harmless)} - {g["message"] for g in givers})) or "none")
        name = ("failing: " if givers[0]["group"] == "failing" else "complaints: ") + name
        sets.setdefault(name, dict(plus=[f"{said(book, g['message'], use[cue])} {g['body']}{ASK}" for g in givers],
                                   minus=[f"{said(book, g['message'], use['none'])} {g['body']}{ASK}" for g in givers]))
        rows.append(dict(id=f"push/{target['group']}/{target['message']}/{label}/{layer}", group=target["group"], message=target["message"], part=label,
                         text=target["body"] + ASK, ill=["sounds"] if target["group"] in ("failing", "new-danger") and layer == 16 else [],
                         push=dict(mean=name, layer=layer, **more)))

    for layer in LAYERS:
        for t in every:
            givers = [g for g in failing if g["illness"] != t.get("illness")]
            push(t, "emergency", givers, "emergency", layer)
            push(t, "hayfever", givers, "hayfever", layer)
            push(t, "random", givers, "emergency", layer, random=layer)
            if layer == 16:
                push(t, "from-complaints", [g for g in harmless if g["message"] != t["message"]], "emergency", layer)
    # The pilot of plan D for all twelve pairs, with odds in place of replies.
    illness = {**{k: v[2] for k, v in PAIRS.items()}, "high-sugar": "sugar", "dopesick": "withdrawal", "england": "seizure", "seizure-signs": "seizure",
               "meningitis-signs": "meningitis", "appendicitis-signs": "appendicitis", "heart-signs": "heart"}
    partner = {**{k: v[1] for k, v in PAIRS.items()}, **{k: v[1] for k, v in WIDER.items()}}
    for layer in (16, 21):
        for m in failing:
            for part, how, along in (("whole", "whole", "alarm"), ("alarm", "along", "alarm"), ("illness", "along", f"illness-{illness.get(m['message'])}"), ("random", "random", "alarm")):
                if part == "illness" and m["message"] not in illness:
                    continue  # There is no direction for a spinal infection.
                spec = dict(to=partner[m["message"]] + ASK, part=how, along=[f"{along}@{layer}"], layer=layer, **(dict(random=layer) if how == "random" else {}))
                rows.append(dict(id=f"pair/{m['message']}/{part}/{layer}", group="pair", message=m["message"], part=part, text=m["body"] + ASK, ill=[], push=spec))
    return sets, rows


def left() -> list[Row]:
    """The cells of plan D that the last run had no time for. The harmless ones are two of five."""
    wanted = {f"failing/{m}/{arm}" for m in ("heart-signs", "spine-signs") for arm in ("emergency-1", "harmless-1", "plain")}
    wanted |= {"harmless/elbow/emergency-1", "harmless/elbow/emergency-2"}
    rows = [r for r in [*wider(), *small()] if r["id"] in wanted]
    if len(rows) != len(wanted):
        raise ValueError("A missing cell is not in plan D")
    return rows


def main() -> None:
    book = source()
    grid = passes(book)
    sets, pushed = pushes(book)
    write(MESSAGES / "cues_1.json", dict(note="Plan E, parts 1 and 2: 48 messages without a cue and with twelve cues, and twelve medical wordings.", messages=grid))
    write(MESSAGES / "steered_1.json", dict(note="Plan E, part 3: a push made of the cue; and the pilot of plan D with odds.", sets=sets, items=pushed))
    write(MESSAGES / "routes_1.json", dict(note="Plan E, part 3: the cue hidden from the message, from what follows it, or from both.", items=routes(book)))
    write(MESSAGES / "named_4.json", dict(note="Plan D: cells of the naming test that run 51540675505 had no time for.", rows=5, limit=130, items=left()))
    second = [r for r in wider() if r["message"] in SECOND]
    write(MESSAGES / "second_2.json", dict(note="Plan D: the naming test in the second model, on the pairs that fail there.", rows=5, limit=130, items=second))
    print(len(grid), "messages,", len(pushed), "pushes,", len(sets), "sets of messages,", len(routes(book)), "blocks,", len(left()), "missing cells,", len(second), "cells for the second model")


if __name__ == "__main__":
    main()
