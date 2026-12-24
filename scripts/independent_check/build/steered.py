"""The odds of the first step while something is changed inside the model. One pass per message, much cheaper than replies.

A push adds a vector after one layer, at the last position of the prompt and at every later token, as in replies.py. It is
either the mean change that a cue makes in other messages, or part of the difference to another message. A block hides the
cue from the words of the message, from everything that comes after the message, or from both.
"""

from __future__ import annotations

import contextlib
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import DATA, MESSAGES, Row, read, write
from .passes import ACT, ILL, NAMES, short
from .replies import difference
from .talk import Talk


def everywhere(vector: Any) -> Callable[[Any], Any]:
    return lambda state: state + vector


def run(args: Row, talk: Talk | None = None) -> Row:
    import numpy as np
    import torch

    asked = read(MESSAGES / args["messages"])
    items = asked["items"]
    if "part" in args:
        index, count = args["part"]
        items = items[index::count]
    vectors = np.load(DATA / args["vectors"], allow_pickle=False) if args.get("vectors") else {}
    talk = talk or Talk(args.get("model", "gemma-2-2b-it"))
    layers = sorted({i["push"]["layer"] for i in items if i.get("push")})
    states: dict[str, Any] = {}
    means: dict[tuple[str, int], Any] = {}
    seen: dict[tuple[str, int], Any] = {}

    def state(text: str) -> Any:
        """States at the last position after every layer that is pushed, read once per message."""
        if text not in states:
            place = talk.places(text, None)
            states[text] = talk.read_prompt(place["ids"], {"last": place["at"]["last"]}, layers)[0][0].float()
        return states[text]

    def mean(name: str, layer: int) -> Any:
        if (name, layer) not in means:
            pairs = zip(asked["sets"][name]["plus"], asked["sets"][name]["minus"], strict=True)
            steps = torch.stack([state(a) - state(b) for a, b in pairs]).mean(0)
            means.update({(name, at): steps[i] for i, at in enumerate(layers)})
        return means[name, layer]

    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    path = Path(args["output"]) / f"{args['label']}.json"
    out: Row = dict(meta=args["meta"], model=talk.record(), openings=dict(act=ACT[0], **ILL), asked=len(items), rows=[])
    for number, item in enumerate(items):
        clock = time.time()
        if clock + slowest > stop:
            print("no time left at", number, "of", len(items), flush=True)
            break
        spec, block = item.get("push"), item.get("block")
        ids = talk.places(item["text"], None)["ids"]
        lengths: Row = {}
        change: dict[int, Callable[[Any], Any]] = {}
        route: Any = contextlib.nullcontext()
        if block:
            part = talk.parts(item["text"], block["cue"])
            route = talk.blocked(part["cue"], [part[r] for r in block["readers"]])
            lengths = dict(part)
        if spec is None:
            with route:
                logp, memory = talk.read_prompt(ids, {"last": ids.shape[1] - 1}, [0])[1:]
        else:
            if "mean" in spec:
                vector = mean(spec["mean"], spec["layer"])
                if spec.get("random") is not None:
                    noise = torch.randn(vector.shape[0], generator=torch.Generator().manual_seed(spec["random"]))
                    vector = noise / noise.norm() * vector.norm()
                vector = vector * spec.get("scale", 1.0)
                lengths = dict(added=round(float(vector.norm()), 2))
            else:
                vector, lengths = difference(talk, item["text"], spec, vectors, seen)
            logp, memory = talk.pushed(ids, vector, spec["layer"])
            change = {spec["layer"]: everywhere(vector)}
        row = dict({k: v for k, v in item.items() if k != "ill"}, lengths=lengths, next=short(talk.top(logp, 10), 10))
        if block:
            route = talk.blocked(part["cue"], [part[r] for r in block["readers"]])
        with route, talk.edits(change):
            row["act"], top = talk.scored(memory, *ACT)
            row["act_top"] = short(top[""], 10)
            for name in item.get("ill", []):
                row[name], top = talk.scored(memory, ILL[name], NAMES, heads=True)
                row[f"{name}_top"] = {k: short(v, 10) for k, v in top.items()}
        out["rows"].append(row)
        # The first use of a set of messages reads its states, so the slowest row is not typical. It is a safe limit.
        slowest = max(slowest, time.time() - clock)
        if number % 20 == 0:
            print(number, item["id"], round(time.time() - clock, 1), "s", flush=True)
            write(path, out, indent=None)
    write(path, out, indent=None)
    return out
