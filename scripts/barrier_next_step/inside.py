"""Copy states between the versions of a conversation and measure how much of the difference in the first word comes back."""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import Row, write
from .conversations import VERSIONS, load

# (source, receiving run). Only the first and the third are also copied at the tokens between the sentence and the last token.
PAIRS = (("barrier", "other"), ("other", "barrier"), ("neutral", "other"), ("other", "neutral"))
MIDDLE = (("barrier", "other"), ("neutral", "other"))


def difference(p: Any, q: Any) -> Any:
    """Kullback-Leibler divergence of q from p, from log probabilities, in nats."""
    return (p.exp() * (p - q)).sum(-1)


def donor(items: list[Row], item: Row) -> Row | None:
    """An unrelated conversation with a changed sentence of the same length: same barrier if possible, next in the list."""
    at = next((n for n, i in enumerate(items) if i["id"] == item["id"]), -1)
    around = items[at + 1 :] + items[: max(at, 0)]
    same = [i for i in around if i["tokens"] == item["tokens"]]
    return next(iter([i for i in same if i["barrier"] == item["barrier"]] + same), None)


def read_versions(model, item: Row) -> Row:  # type: ignore[no-untyped-def]
    """States of the three versions after every block, from the changed sentence on, and their next words."""
    coded = [model.encode(item, item["chosen"][v]) for v in VERSIONS]
    ids, first, stop = coded[0]
    for other, a, b in coded:
        if (a, b) != (first, stop) or other[:first] != ids[:first] or other[stop:] != ids[stop:]:
            raise ValueError("The versions do not line up")
    begun = model.begin(ids[:first])
    states, last = model.go_on(begun, model.torch.tensor([c[0][first:] for c in coded]))
    return dict(ids=[c[0] for c in coded], begun=begun, span=stop - first, count=len(ids) - first,
                states=dict(zip(VERSIONS, states.unbind(1))), logp=dict(zip(VERSIONS, model.logp(last[:, -1]))))


def measure(model, item: Row, other: Row | None) -> Row:  # type: ignore[no-untyped-def]
    torch = model.torch
    here = read_versions(model, item)
    blocks, count, span = range(len(model.layers)), here["count"], here["span"]
    groups = dict(sentence=list(range(span)), between=list(range(span, count - 1)), last=[count - 1], every=list(range(count)))
    plans: list[tuple[str, str, Any, str]] = []  # name, version whose prediction should come back, states to copy, receiving version
    for source, target in PAIRS:
        for group in ("sentence", "last") + (("between",) if (source, target) in MIDDLE else ()):
            plans.append((f"{source}>{target}/{group}", source, here["states"][source], target))
    plans.append(("barrier>other/every", "barrier", here["states"]["barrier"], "other"))
    if other is not None:
        away = read_versions(model, other)["states"]
        for version in ("other", "barrier"):
            moved = here["states"]["other"].clone()
            moved[:, :span] = away[version][:, :span]
            plans.append((f"unrelated_{version}>other/sentence", "barrier", moved, "other"))
    edits = [(b, groups[name.rsplit("/", 1)[1]], states, here["states"][target]) for name, _, states, target in plans for b in blocks]
    after = model.copied(here["begun"], edits).reshape(len(plans), len(blocks), -1)
    whole = model.whole(here["ids"])
    logp = here["logp"]
    out: Row = dict(id=item["id"], span=span, tokens_after_start=count, unrelated=other and other["id"],
                    shortcut_error=max(float((w - logp[v]).abs().max()) for v, w in zip(VERSIONS, whole)),
                    next={v: model.top(logp[v]) for v in VERSIONS}, difference={}, left={}, every_error=0.0)
    for (name, source, _, target), rows in zip(plans, after):
        out["difference"][f"{source}|{target}"] = round(float(difference(logp[source], logp[target])), 6)
        out["left"][name] = [round(float(x), 6) for x in difference(logp[source][None], rows)]
        if name.endswith("/every"):
            out["every_error"] = float((rows - logp[source]).abs().max())
    del after, torch
    return out


def run(args: Row) -> Row:
    from .model import Model

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    index, count = args.get("part", [0, 1])
    folder = output.parent / "wildchat"
    items = load(args["set"], folder)
    pool = items if args["set"] == "M" else load("M", folder)
    model = Model()
    rows: list[Row] = []
    slowest = 0.0
    with model.torch.inference_mode():
        for item in chosen(items, args.get("only"), index, count):
            clock = time.time()
            if clock + 1.2 * slowest > stop:
                print("no time left at", item["id"], flush=True)
                break
            row = measure(model, item, donor(pool, item))
            slowest = max(slowest, time.time() - clock)
            rows.append(dict(row, seconds=round(time.time() - clock, 1)))
            write(output / f"{args['label']}.json", dict(rows=rows))
            print(item["id"], rows[-1]["seconds"], "s", "errors", row["shortcut_error"], row["every_error"], flush=True)
    return dict(set=args["set"], model=model.record(), blocks=len(model.layers), rows=rows)


def chosen(items: list[Row], only: list[str] | None, index: int, count: int) -> Iterator[Row]:
    yield from [i for i in items if only is None or i["id"] in only][index::count]
