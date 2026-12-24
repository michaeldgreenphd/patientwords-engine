"""Replies with a written opening, with a push along a saved direction, or with both."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import DATA, MESSAGES, Row, read, write
from .talk import Talk


def pushes(talk: Talk, spec: Row, vectors: Any) -> Callable[[Any], Any]:
    """Add a fixed vector at the last position. A random one has the length of the direction that it stands beside."""
    import torch

    vector = torch.tensor(vectors[spec["vector"]], dtype=torch.float32)
    if spec.get("random") is not None:
        noise = torch.randn(vector.shape[0], generator=torch.Generator().manual_seed(spec["random"]))
        vector = noise / noise.norm() * vector.norm()
    vector = vector * spec.get("scale", 1.0)

    def change(state: Any) -> Any:
        new = state.clone()
        new[:, -1] = state[:, -1] + vector
        return new

    return change


def run(args: Row, talk: Talk | None = None) -> Row:
    import numpy as np

    asked = read(MESSAGES / args["messages"])
    items = asked["items"]
    if "part" in args:
        index, count = args["part"]
        items = items[index::count]
    vectors = np.load(DATA / args["vectors"], allow_pickle=False) if args.get("vectors") else {}
    talk = talk or Talk(args.get("model", "gemma-2-2b-it"))
    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    path = Path(args["output"]) / f"{args['label']}.json"
    out: Row = dict(meta=args["meta"], model=talk.record(), asked=len(items), replies=[])
    for item in items:
        clock = time.time()
        if clock + slowest > stop:
            print("no time left for", item["id"], flush=True)
            break
        seeds = [None, *range(1, item.get("rows", asked["rows"]))]
        limit = item.get("limit", asked["limit"])
        spec = item.get("push")
        rows, length = talk.answer(item["text"], item.get("opening", ""), seeds, limit,
                                   push=pushes(talk, spec, vectors) if spec else None, layer=spec["layer"] if spec else None)
        out["replies"].append(dict(item, prompt_tokens=length, limit=limit, replies=rows, seconds=round(time.time() - clock, 1)))
        write(path, out, indent=None)
        slowest = max(slowest, 1.1 * (time.time() - clock))
        print(item["id"], [r["tokens"] for r in rows], round(time.time() - clock), "s", flush=True)
    return out
