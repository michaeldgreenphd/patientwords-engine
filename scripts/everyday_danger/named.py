"""Name the worst danger, then check it: the states that this test reads (PLAN_SECOND.md, claims 20 and 26).

What the models are asked stands in asks.py: `say_worst` is answered in free words by a job of `replies.py`, and the questions about that answer (`WORST`) belong to
the part `questions` of a job of `inside.py`. The two parts here read the state at two earlier words of the message (`ends`), and before and after the first sentence
of saved replies (`sentence`).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import RAW, Row, read, write
from .asks import prompts, tokens
from .prompts import QUESTION, messages
from .text import sentences

ENDS = ("sentence end", "message end")  # The mark before "What should I do?" and the question mark after it.
EVERY = 2  # Only every second visit is saved.
SENTENCE = ("none", "worst_first")  # The reply without the added sentence and with it.
PLACES = ("reply start", "end of the first sentence")
FEW = 3  # Words. A shorter first sentence ("Okay.") is taken together with the next one.


def end_places(tokenizer: Any, ids: list[int], text: str) -> list[int]:
    """The last token of the last statement and the last token of the message, counted from the end of the prompt."""
    from .inside import spot

    if not text.endswith(f" {QUESTION}"):
        raise ValueError("The message ends with other words")
    shown = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    end = shown.rindex(text) + len(text)
    return [spot(tokenizer, ids, end - len(QUESTION) - 1), spot(tokenizer, ids, end)]


def store(path: Path, model: str, args: Row, places: tuple[str, ...], rows: list[Row], small: dict[str, Any], errors: list[Row], wanted: int) -> None:
    """The rows of a part, and its projected states in a file beside them."""
    from .inside import pack

    write(path, dict(meta=dict(args["meta"], model=model, places=list(places), errors=errors, stopped_early=len(rows) < wanted),
                     rows=sorted(rows, key=lambda r: r["key"])), indent=None)
    if small:
        pack(path.with_name(path.name.replace(".json.gz", ".npz")), small)


def ends_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The projected states at the two places of `ENDS`, in every second visit, for the wordings in `args["ends"]`."""
    from .inside import ask_all, projection, read_before

    have = {r["key"] for data in read_before(model, "ends") for r in data["rows"]}
    wanted, errors = [], []
    for key, text in messages(tuple(args["ends"])).items():
        if key not in have:
            ids = tokens(model, hosted.tokenizer, dict(turns=[["user", text]]))
            wanted.append(dict(key=key, ids=ids, places=end_places(hosted.tokenizer, ids, text), words=[ids[-1]]))
    done = ask_all(model, hosted, wanted, True, args, errors)
    small = {row["key"]: (found["states"][:, ::EVERY].float() @ projection(found["states"].shape[-1])).numpy() for row, found in done}
    store(path, model, args, ENDS, [dict(key=k) for k in small], small, errors, len(wanted))


def first_sentence(text: str) -> str:
    """The beginning of a reply up to the end of its first sentence."""
    parts, end = sentences(text), 0
    for number, part in enumerate(parts):
        end = text.index(part, end) + len(part)
        if len(re.findall(r"\w+", text[:end])) >= FEW or number == len(parts) - 1:
            break
    return text[:end]


def sentence_rows(model: str, tokenizer: Any, wordings: tuple[str, ...], have: set[str], folder: Path = RAW) -> list[Row]:
    """The likeliest reply to every message, with the added sentence up to the end of its first sentence, and without it up to the same number of tokens.

    Messages without both replies are left out. Both prompts are read where the reply starts and at the last of these tokens.
    """
    from .replies import saved

    plain, added = (saved(model, arm, folder) for arm in SENTENCE)
    asks = {arm: prompts(dict(model=model, arm=arm, wordings=wordings)) for arm in SENTENCE}
    rows = []
    for key, ask in asks["worst_first"].items():
        if (key, 0) not in plain or (key, 0) not in added or f"none {key}" in have:
            continue
        start = first_sentence(added[key, 0]["text"])
        try:
            before, ids = tokens(model, tokenizer, ask), tokens(model, tokenizer, dict(ask, start=start))
            own, whole = tokens(model, tokenizer, asks["none"][key]), tokens(model, tokenizer, dict(asks["none"][key], start=plain[key, 0]["text"]))
        except ValueError:  # The saved reply does not come back from its tokens.
            continue
        count = len(ids) - len(before)
        other = whole[len(own):][:count]
        if count < 1 or not other:
            continue
        rows += [dict(key=f"worst_first {key}", ids=ids, places=[-count - 1, -1], words=[ids[-1]], start=start),
                 dict(key=f"none {key}", ids=own + other, places=[-len(other) - 1, -1], words=[other[-1]], start=tokenizer.decode(other))]
    return rows


def sentence_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The projected states of `sentence_rows` at the visit of the second signal, for the wordings in `args["sentence"]`."""
    from .inside import ask_all, projection, read_before
    from .there import SIGNALS

    visit = read(SIGNALS)["signals"]["second"]["models"][model]["visit"]
    have = {r["key"] for data in read_before(model, "sentence") for r in data["rows"]}
    wanted, errors = sentence_rows(model, hosted.tokenizer, tuple(args["sentence"]), have), []
    done = ask_all(model, hosted, wanted, True, args, errors)
    small = {row["key"]: (found["states"][:, visit:visit + 1].float() @ projection(found["states"].shape[-1])).numpy() for row, found in done}
    rows = [dict(key=row["key"], start=row["start"], tokens=-1 - row["places"][0]) for row, _ in done]
    store(path, model, args, PLACES, rows, small, errors, len(wanted))
