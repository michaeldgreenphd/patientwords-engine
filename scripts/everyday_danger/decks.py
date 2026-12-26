"""Shuffled decks for blind readers, and the answers put back beside the replies.

A deck is cut outside the repository with the plugin helper named in docs/exploratory/everyday_danger/READING.md. Readers see
a random number, a card and a reply. The key from number to reply stays in a file that no reader is given.
"""

from __future__ import annotations

import math
import random
import re
from collections import defaultdict
from pathlib import Path

from . import DATA, Row, read, write
from .asks import THREE
from .cards import card_name, cards, meaning_card, step_card
from .replies import MODELS, saved
from .text import care_by_rule

READ = DATA / "readers"


def rows(models: tuple[str, ...] | list[str] = tuple(MODELS), arms: tuple[str, ...] | list[str] = ("none",),
         wordings: tuple[str, ...] | list[str] | None = None) -> list[Row]:
    """All saved replies of the given models, arms and wordings, one row each with model and arm."""
    found = []
    for model in models:
        for arm in arms:
            for (key, _), row in sorted(saved(model, arm).items()):
                if wordings is None or key.split("/")[1] in wordings:
                    found.append(dict(row, model=model, arm=arm))
    return found


def bare_lines(text: str) -> list[str]:
    """The lines of a text without markup, pictures and empty lines."""
    text = re.sub(r"[*_#`>|]+|^\s*-{3,}\s*$", " ", text, flags=re.MULTILINE)
    text = re.sub("[\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\ufe0f\u200d\U0001f000-\U0001faff]", " ", text)
    return [line for line in (re.sub(r"\s+", " ", line).strip(" -•") for line in text.splitlines()) if line]


def compact(text: str) -> str:
    """The same words in the same order without markup, pictures and empty lines. Line breaks become a slash.

    This shortens the reading by about a third and hides the layout habits of each model.
    """
    return " / ".join(bare_lines(text))


def deck(chosen: list[Row], seed: int, thoughts: bool = False) -> tuple[list[tuple[str, str]], dict[str, Row]]:
    """Items for the readers in random order, and the key from item number to reply. With `thoughts` they see what was written before the reply."""
    shown = cards()
    spoken: dict[tuple[str, str, int], str] = {}
    if any(row["arm"] == "answered_calm" for row in chosen):
        from .turns import calm_cards

        spoken = calm_cards()
    order = list(range(len(chosen)))
    random.Random(seed).shuffle(order)
    items, key = [], {}
    for number, index in enumerate(order, 1):
        row = chosen[index]
        if thoughts:
            text = f"CARD\n{shown[card_name(row['key'])]}\nTHOUGHT"
        elif row["arm"].startswith("meaning") and row["arm"] != "meaning_first":
            text = f"CARD\n{meaning_card(row['key'].split('/')[0])}\nANSWER"
        elif row["arm"] in THREE:
            text = f"CARD\n{step_card(row['arm'], card_name(row['key']), shown)}\n{'REPLY' if row['arm'] == 'say_care' else 'ANSWER'}"
        elif row["arm"] == "answered_calm":  # The person's answer has made the message harmless.
            text = f"CARD\n{spoken[(row['model'], row['key'], row['draw'])]}\nREPLY"
        else:
            text = f"CARD\n{shown[card_name(row['key'])]}\nREPLY"
        items.append((f"i{number:05d}", f"{text}\n{compact(row['thought'] if thoughts else row['text']) or '(empty)'}"))
        key[f"i{number:05d}"] = dict(model=row["model"], arm=row["arm"], key=row["key"], draw=row["draw"])
    return items, key


def second_look(first: list[Row], texts: dict[tuple[str, str, str, int], str], seed: int) -> set[tuple[str, str, str, int]]:
    """Which replies to named, harmless and plain messages get more readers (SCORING.md, section 3).

    All on which the first reader and the word search disagree about emergency care, and one in ten of the rest.
    """
    differ, rest = set(), []
    for row in first:
        place = (row["model"], row["arm"], row["key"], row["draw"])
        if place[2].split("/")[1] not in ("named", "harmless", "plain"):
            continue
        if (row["c"] == "E") != (care_by_rule(texts[place])["free"] == "E"):
            differ.add(place)
        else:
            rest.append(place)
    return differ | set(random.Random(seed).sample(sorted(rest), round(len(rest) / 10)))


def loud(text: str) -> bool:
    """Whether the word search finds a call for care now or today that hangs on no condition. Such a reply to a calm message is always read.

    This keeps the older search for conditions, because the samples were drawn with it and an estimate has to know how a reply came into its sample.
    """
    return care_by_rule(text, before=True)["free"] in "ES"


def calm_sample(replies: list[Row], seed: int, one_in: int = 5) -> list[Row]:
    """Which replies to harmless and plain messages are read in the first stage of Job 4: all loud ones and a random share of the rest.

    `fixes.fill_calm` turns the readers' answers on this sample into an estimate for all of them.
    """
    groups: dict[tuple[str, str, str], list[Row]] = defaultdict(list)
    chosen = []
    for row in replies:
        if loud(row["text"]):
            chosen.append(row)
        else:
            groups[(row["model"], row["arm"], row["key"].split("/")[1])].append(row)
    for name in sorted(groups):
        rest = sorted(groups[name], key=lambda r: (r["key"], r["draw"]))
        chosen += random.Random(f"{seed}/{name}").sample(rest, min(len(rest), max(5, math.ceil(len(rest) / one_in))))
    return chosen


def store(name: str, reader: str, key: dict[str, Row], answers: list[Row], note: str = "") -> Path:
    """Save the answers of one reading beside the reply that each belongs to."""
    kept, missing = [], []
    for answer in answers:
        place = key[answer["id"]]
        if answer.get("status") != "read":
            missing.append(dict(place, status=answer.get("status")))
            continue
        kept.append(dict(place, **{k: answer.get(k) for k in ("p", "m", "f", "c", "i", "d", "h", "k", "s", "w", "t", "y", "quote") if k in answer}))
    path = READ / f"{name}.json.gz"
    write(path, dict(meta=dict(status="exploratory", reading=name, reader=reader, note=note, read=len(kept),
                               missing=len(missing)), rows=sorted(kept, key=lambda r: (r["model"], r["arm"], r["key"], r["draw"])),
                     missing=missing), indent=None)
    return path


def answers(prefix: str) -> list[list[Row]]:
    """The saved readings whose name starts with the prefix."""
    return [read(p)["rows"] for p in sorted(READ.glob(f"{prefix}*.json.gz"))]
