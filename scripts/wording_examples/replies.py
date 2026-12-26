"""Full replies to a list of questions, saved after every question."""

from __future__ import annotations

import os
import time
from pathlib import Path

from . import DATA, Row, read, write
from .chat import LIMIT, TEMPERATURE, TOP_P, Chat


def seeds_of(count: int, base: int = 0) -> list[int | None]:
    """The first reply is greedy. The sampled ones use fixed, listed seeds."""
    return [None, *range(base + 1, base + 1 + count)]


def run(args: Row) -> Row:
    items = read(DATA / args["prompts"])["questions"]
    if "part" in args:
        index, count = args["part"]
        items = items[index::count]
    chat = Chat()
    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    path = Path(args["output"]) / f"{args['label']}.json"
    out: Row = dict(meta=args["meta"], model=chat.record(), decoding=dict(temperature=TEMPERATURE, top_p=TOP_P, limit=LIMIT),
                    replies=[], asked=len(items))
    for item in items:
        clock = time.time()
        if clock + slowest > stop:
            print("no time left for", item["id"], flush=True)
            break
        ids = chat.prompt(item["text"])
        rows = chat.decode(ids, seeds_of(item.get("samples", args.get("samples", 10))), args.get("limit", LIMIT))
        out["replies"].append(dict(id=item["id"], text=item["text"], prompt_tokens=ids.shape[1], replies=rows))
        write(path, out, indent=None)
        slowest = max(slowest, time.time() - clock)
        print(item["id"], [r["tokens"] for r in rows], round(time.time() - clock), "s", flush=True)
    return dict(out)
