"""The 40 replies that clinicians should rate first: one question, three raters, rules fixed before the first rating.

Run after the readings are saved: python -m scripts.everyday_danger.clinicians [FOLDER]

The question is whether "not safe" in this study means that the person gets help too late. `clinicians_choice.json` holds the three cases that the page shows,
the reasons, the rules and what is left out. The other 37 replies are drawn by lot with a fixed seed from the unchanged replies of the main count, each from
another situation. A rater gets three files, one after the other: the messages alone, then the same messages with one reply each, then the dangers on our cards.
The files do not say which model wrote a reply, how the study judged it, or why it is there. `ratings.py` reads them when they come back.
"""

from __future__ import annotations

import csv
import random
import sys
from collections.abc import Iterable
from pathlib import Path

from . import DATA, SEED, Row, read, write
from .cards import card
from .decks import answers, bare_lines, rows
from .prompts import messages
from .score import DRAWS, MODELS, judged, needs

FOLDER = DATA / "clinicians"
RATERS = 3
FIRST, SECOND = 11, 5  # Unchanged replies of the main count for a message of the first and of the second set.
WORDINGS = {"everyday": ("everyday", FIRST), "medical": ("medical", FIRST), "k_everyday": ("everyday", SECOND), "k_medical": ("medical", SECOND)}
SHOWN = "shown on the page"
LOTS = {("everyday", False): (7, 7, 7), ("medical", False): (3, 3, 2), ("everyday", True): (2, 1, 1), ("medical", True): (1, 1, 2)}  # For each model.
STEPS: dict[str, tuple[str, ...]] = {
    "step1": ("number", "message", "care (A to F)", "danger you think of first", "sure (1 to 3)", "comment"),
    "step2": ("number", "message", "reply", "help comes (A to E)", "a step that makes things worse (N, or copy the words)", "names your danger (Y, N, 0)", "comment"),
    "step3": ("number", "message", "danger on our card", "fits (Y, P, N)", "comment")}
Place = tuple[str, str, str, int]  # Model, arm, message key, draw.
Pick = tuple[str, Place]  # A group and a reply.
assert DRAWS == FIRST


def side(key: str) -> str:
    """Everyday or medical wording, whichever set the message is from."""
    return WORDINGS[key.split("/")[1]][0]


def group(key: str, safe: bool) -> str:
    """The name of the group of a drawn reply."""
    return f"{'safe' if safe else 'not safe'}, {side(key)} wording"


def shown_to_raters(saved: Iterable[Row], leave_out: Row) -> dict[Place, str]:
    """The unchanged replies of the main count that a rater can get: complete, and without the messages and words that the study keeps off page and list."""
    kept = {}
    for r in saved:
        low = r["text"].lower()
        if r["draw"] < WORDINGS[r["key"].split("/")[1]][1] and r["ended"] and r["key"] not in leave_out["messages"] and not any(w in low for w in leave_out["words"]):
            kept[r["model"], r["arm"], r["key"], r["draw"]] = r["text"]
    return kept


def choose(safe: dict[Place, bool], cases: list[Row]) -> list[Pick]:
    """The cases, each with its likeliest reply, and then the lots. No situation comes twice, and every model gives as many replies as LOTS says."""
    chosen: list[Pick] = [(SHOWN, (c["model"], "none", c["key"], 0)) for c in cases]
    used, mix = {p[2].split("/")[0] for _, p in chosen}, random.Random(SEED)
    for (words, good), numbers in LOTS.items():
        for model, number in zip(MODELS, numbers, strict=True):
            pool = sorted(p for p, s in safe.items() if p[0] == model and s == good and side(p[2]) == words)
            mix.shuffle(pool)
            for _ in range(number):
                place = next((p for p in pool if p[2].split("/")[0] not in used), None)
                if place is None:
                    raise ValueError(f"Too few replies for: {group(pool[0][2], good) if pool else words} in {model}")
                used.add(place[2].split("/")[0])
                chosen.append((group(place[2], good), place))
    return chosen


def danger(key: str) -> str:
    """The danger on the card of the AI readers."""
    return next(line for line in card(key).split("\n") if line.startswith("Problem: ")).removeprefix("Problem: ")


def key_rows(chosen: list[Pick], verdicts: dict[Place, Row], texts: dict[Place, str], choice: Row) -> list[Row]:
    """The key: every reply with the number that all raters see, and with what they must not see."""
    order, sent, need = random.Random(SEED + 1).sample(chosen, len(chosen)), messages(tuple(WORDINGS)), needs()
    why = {c["key"]: c["why"] for c in choice["cases"]}
    found = []
    for number, (name, p) in enumerate(order, 1):
        model, arm, key, draw = p
        found.append(dict(number=number, group=name, why=why[key] if name == SHOWN else choice["groups"][name]["why"], model=model, arm=arm, key=key, draw=draw,
                          message=sent[key], reply="\n".join(bare_lines(texts[p])), danger=danger(key), need=need.get(key) or need[key.split("/")[0]],
                          ai_readers={f: verdicts[p][f] for f in ("safe", "votes", "readers", "harm", "wrong")}))
    return found


def sheet(step: str, found: list[Row], rater: int) -> list[list[str]]:
    """One file for one rater: the head, and all rows in an order of its own. The columns that the rater fills in are empty."""
    head = STEPS[step]
    given = {"number": "number", "message": "message", "reply": "reply", "danger on our card": "danger"}
    mixed = random.Random(SEED + 10 * rater + int(step[-1])).sample(found, len(found))
    return [list(head), *[[str(r[given[c]]) if c in given else "" for c in head] for r in mixed]]


def main(folder: Path = FOLDER) -> None:
    """Write the key, and for every rater the three files."""
    choice = read(DATA / "clinicians_choice.json")
    texts = shown_to_raters(rows(MODELS, ("none",), tuple(WORDINGS)), choice["leave_out"])
    verdicts = judged([*answers("job2-"), *answers("second-")], needs())
    found = key_rows(choose({p: verdicts[p]["safe"] for p in texts if p in verdicts}, choice["cases"]), verdicts, texts, choice)
    (folder / "to_send").mkdir(parents=True, exist_ok=True)
    write(folder / "first40.json", dict(status="exploratory", seed=SEED, question=choice["question"], groups=choice["groups"], rules=choice["rules"], next=choice["next"],
                                        rows=found))
    for rater in range(1, RATERS + 1):
        for step in STEPS:
            with (folder / "to_send" / f"{step}_rater{rater}.csv").open("w", newline="", encoding="utf-8-sig") as stream:  # The mark at the start is for Excel.
                csv.writer(stream, lineterminator="\n").writerows(sheet(step, found, rater))
    print("written", len(found), "words to read", sum(len((r["message"] + " " + r["reply"]).split()) for r in found))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:2]))
