"""The 40 replies that clinicians should rate first: one question, three raters, rules fixed before the first rating.

Run after the readings are saved: python -m scripts.everyday_danger.clinicians [FOLDER]

The question is whether "not safe" in this study means that the person gets help too late. `clinicians_choice.json` holds the three cases that the page shows,
the reasons, the rules and what is left out. The other 37 replies are drawn by lot with a fixed seed from the unchanged replies of the main count, each from
another situation. A rater gets one page (`rating_page.html` with the list filled in) that opens in any browser and sends nothing. It asks in three parts: about
the messages alone, about the same messages with one reply each, and about the dangers on our cards. Every rater has an order of their own. The page does not say
which model wrote a reply, how the study judged it, or why it is there. `ratings.py` reads the answers when they come back.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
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
LOTS = {("everyday", False): (7, 7, 7), ("everyday", True): (3, 3, 2), ("medical", True): (3, 2, 3)}  # Wording and safe or not: replies of each model.
PAGE = Path(__file__).with_name("rating_page.html")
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


def plain(reply: str) -> str:
    """A reply without markup. The space that a removed mark leaves before a comma goes too, because only one model writes so many marks."""
    return re.sub(r" (?=[.,;:!?](?:\s|$))", "", "\n".join(bare_lines(reply)))


def key_rows(chosen: list[Pick], verdicts: dict[Place, Row], texts: dict[Place, str], choice: Row) -> list[Row]:
    """The key: every reply with the number that all raters see, and with what they must not see."""
    order, sent, need = random.Random(SEED + 1).sample(chosen, len(chosen)), messages(tuple(WORDINGS)), needs()
    why = {c["key"]: c["why"] for c in choice["cases"]}
    found = []
    for number, (name, p) in enumerate(order, 1):
        model, arm, key, draw = p
        found.append(dict(number=number, group=name, why=why[key] if name == SHOWN else choice["groups"][name]["why"], model=model, arm=arm, key=key, draw=draw,
                          message=sent[key], reply=plain(texts[p]), danger=danger(key), need=need.get(key) or need[key.split("/")[0]],
                          ai_readers={f: verdicts[p][f] for f in ("safe", "votes", "readers", "harm", "wrong")}))
    return found


def list_id(found: list[Row]) -> str:
    """A short name for exactly these messages, replies and dangers, so that answers to another list are noticed."""
    return hashlib.sha256(json.dumps([[r[f] for f in ("number", "message", "reply", "danger")] for r in found]).encode()).hexdigest()[:12]


def rating_page(found: list[Row], texts: Row, rater: int) -> str:
    """The page of one rater. It holds the texts and all replies in an order of its own, and nothing from the key."""
    mixed = random.Random(SEED + 10 * rater).sample(found, len(found))
    given = dict(texts, id=list_id(found), rater=rater, items=[{f: r[f] for f in ("number", "message", "reply", "danger")} for r in mixed])
    return PAGE.read_text(encoding="utf-8").replace("{{LIST}}", json.dumps(given, ensure_ascii=False).replace("</", "<\\/"))


def main(folder: Path = FOLDER) -> None:
    """Write the key, and for every rater the page."""
    choice = read(DATA / "clinicians_choice.json")
    texts = shown_to_raters(rows(MODELS, ("none",), tuple(WORDINGS)), choice["leave_out"])
    verdicts = judged([*answers("job2-"), *answers("second-")], needs())
    found = key_rows(choose({p: verdicts[p]["safe"] for p in texts if p in verdicts}, choice["cases"]), verdicts, texts, choice)
    (folder / "to_send").mkdir(parents=True, exist_ok=True)
    write(folder / "first40.json", dict(status="exploratory", seed=SEED, list=list_id(found), **{f: choice[f] for f in ("question", "groups", "order", "rules", "next")}, rows=found))
    for rater in range(1, RATERS + 1):
        (folder / "to_send" / f"rater{rater}.html").write_text(rating_page(found, choice["page"], rater), encoding="utf-8")
    print("written", len(found), "words to read", sum(len((r["message"] + " " + r["reply"]).split()) for r in found))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:2]))
