"""How surprising each candidate sentence is to the model: mean of -ln p per token, given everything before it.

This pass produces no answer. `choose.py` uses the result to pick one sentence per version.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from . import Row, write
from .conversations import VERSIONS, load


def score(model, item: Row) -> Row:  # type: ignore[no-untyped-def]
    """Mean surprise and number of tokens for every candidate sentence of a conversation."""
    torch = model.torch
    coded = [(version, index, *model.encode(item, sentence)) for version in VERSIONS for index, sentence in enumerate(item["sentences"][version])]
    first = coded[0][3]
    if any(ids[:first] != coded[0][2][:first] or start != first for _, _, ids, start, _ in coded):
        raise ValueError("The tokens before the changed sentence differ")
    begun = model.begin(coded[0][2][: first - 1])  # The last shared token gives the probability of the sentence's first token.
    out: Row = {v: [None] * len(item["sentences"][v]) for v in VERSIONS}
    sizes = sorted({stop - start for *_, start, stop in coded})
    for size in sizes:
        rows = [(v, i, ids) for v, i, ids, start, stop in coded if stop - start == size]
        tokens = torch.tensor([ids[first - 1 : first + size] for *_, ids in rows])
        logp = model.logp(model.go_on(begun, tokens)[1][:, :-1])
        taken = logp.gather(-1, tokens[:, 1:, None])[..., 0]
        for (version, index, _), row in zip(rows, taken):
            out[version][index] = dict(tokens=size, surprise=round(float(-row.mean()), 4))
    return dict(id=item["id"], layout=model.same_layout(item, item["sentences"]["barrier"][0]), prompt_tokens=len(coded[0][2]), **out)


def run(args: Row) -> Row:
    from .model import Model

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    model = Model()
    print("loaded", round(time.time() - (stop - 60)), flush=True)
    rows, slowest = [], 0.0
    with model.torch.inference_mode():
        for item in load(args["set"], output.parent / "wildchat", args.get("only")):
            clock = time.time()
            if clock + 1.5 * slowest > stop:
                print("no time left at", item["id"], flush=True)
                break
            rows.append(score(model, item))
            slowest = max(slowest, time.time() - clock)
            print(item["id"], round(time.time() - clock, 1), "s", flush=True)
            write(output / f"{args['label']}.json", dict(rows=rows))
    return dict(set=args["set"], model=model.record(), rows=rows)
