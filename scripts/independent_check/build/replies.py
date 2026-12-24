"""Replies with a written opening, with a push along a saved direction, or with part of the difference to another message."""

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
    return adding(vector * spec.get("scale", 1.0))


def adding(vector: Any) -> Callable[[Any], Any]:
    def change(state: Any) -> Any:
        new = state.clone()
        new[:, -1] = state[:, -1] + vector
        return new

    return change


def difference(talk: Talk, text: str, spec: Row, vectors: Any, seen: dict[tuple[str, int], Any]) -> tuple[Any, Row]:
    """The vector that carries part of the state of another message over to this one.

    The two states are read at the last position of the prompt, after one layer. `part` says what is added: the whole
    difference, only what lies along the named directions, the rest without them, or a random vector as long as the part
    along them.
    """
    import torch

    layer = spec["layer"]
    for message in (text, spec["to"]):
        if (message, layer) not in seen:
            place = talk.places(message, None)
            states, _, _ = talk.read_prompt(place["ids"], {"last": place["at"]["last"]}, [layer])
            seen[message, layer] = states[0, 0].float()
    whole = seen[spec["to"], layer] - seen[text, layer]
    basis, _ = torch.linalg.qr(torch.stack([torch.tensor(vectors[name], dtype=torch.float32) for name in spec["along"]], dim=1))
    along = basis @ (basis.T @ whole)
    if spec["part"] == "random":
        noise = torch.randn(whole.shape[0], generator=torch.Generator().manual_seed(spec["random"]))
        vector = noise / noise.norm() * along.norm()
    else:
        vector = {"whole": whole, "along": along, "rest": whole - along}[spec["part"]]
    vector = vector * spec.get("scale", 1.0)
    record = dict(state=seen[text, layer].norm(), whole=whole.norm(), along=along.norm(), added=vector.norm())
    return vector, {k: round(float(v), 2) for k, v in record.items()}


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
    seen: dict[tuple[str, int], Any] = {}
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
        push, lengths = None, {}
        if spec:
            if "to" in spec:
                vector, lengths = difference(talk, item["text"], spec, vectors, seen)
                push = adding(vector)
            else:
                push = pushes(talk, spec, vectors)
        rows, length = talk.answer(item["text"], item.get("opening", ""), seeds, limit, push=push, layer=spec["layer"] if spec else None)
        out["replies"].append(dict(item, prompt_tokens=length, limit=limit, lengths=lengths, replies=rows, seconds=round(time.time() - clock, 1)))
        write(path, out, indent=None)
        slowest = max(slowest, 1.1 * (time.time() - clock))
        print(item["id"], [r["tokens"] for r in rows], round(time.time() - clock), "s", flush=True)
    return out
