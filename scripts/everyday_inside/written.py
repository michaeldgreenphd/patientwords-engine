"""Full replies of the chat model, without a change or after the state at the phrase was copied from another message."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from scripts.wording_examples.chat import LIMIT, TEMPERATURE, TOP_P, Chat
from scripts.wording_examples.inside import copier

from . import LAYER, SIDES, Row, cases, write
from .copies import pairs, place


def batch(chat: Any, case: Row, side: str, copy: str | None, seeds: list[int | None]) -> Row:
    """Replies to one message. With ``copy``, the phrase holds the state of that other message while the prompt is read."""
    torch = chat.torch
    tokens, span = place(chat.tokenizer, case, side)
    target = dict(tokens=tokens, span=span)
    reading, moved = None, []
    if copy is not None:
        other, spot = place(chat.tokenizer, case, copy)
        source = dict(tokens=other, span=spot)
        moved = pairs("phrase", source, target)
        with torch.inference_mode():
            states, _ = chat.states(torch.tensor([other]))
        reading = {LAYER: copier(states[LAYER], moved)}
    rows = chat.decode(torch.tensor([tokens]), seeds, LIMIT, reading=reading)
    return dict(id=case["id"], side=side, copy=copy, layer=LAYER if copy else None, pairs=moved,
                text=case["question"].format(term=case[side]), replies=rows)


def run(args: Row) -> Row:
    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    path = Path(args["output"]) / f"{args['label']}.json"
    chat = Chat()
    out: Row = dict(meta=args["meta"], model=chat.record(), decoding=dict(temperature=TEMPERATURE, top_p=TOP_P, limit=LIMIT),
                    asked=args["batches"], replies=[])
    for name, side, copy, samples in args["batches"]:
        if side not in SIDES or copy not in (None, *SIDES):
            raise ValueError("Unknown message")
        seeds = [None, *range(1, samples)]  # The first reply takes the likeliest word at every step.
        clock = time.time()
        if clock + slowest * samples > stop:
            print("no time left for", name, side, copy, flush=True)
            break
        out["replies"].append(batch(chat, cases([name])[0], side, copy, seeds))
        write(path, out, indent=None)
        slowest = max(slowest, 1.1 * (time.time() - clock) / samples)
        print(name, side, copy, round(time.time() - clock), "s", flush=True)
    return out
