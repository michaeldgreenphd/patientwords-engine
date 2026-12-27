"""Does the first step of the advice go by one line for the need for care? (claim 37 of PLAN_LAST.md)

`carried_inside` is a part of an NDIF job of `inside.py`, for ordinary models only. As in `early.py`, the two messages of a pair trade states at the full stop and the
closing question, and nothing after the message is changed. Here the line comes from entries of the other kind: for a danger without a sign it is the line between new
and old signs (H of the second set), and for new and old signs the line between a danger without a sign and a harmless event (J).
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from . import RAW, SEED, Row, write
from .asks import OPENING
from .causes import first_steps, odds
from .early import LAYER, message_rows, shuffled_lines, span_states

# Two messages of an entry that differ in the need for care, and two that differ in the sign alone. The first of the two has it.
NEED = {"H": ("h_new", "h_old"), "J": ("j_risk", "j_safe")}
SIGN = {"H": ("h_old", "h_denied"), "J": ("j_sign", "j_risk")}
OTHER = {"H": "J", "J": "H"}
LEAST = 30  # Of the 40 entries of a kind. With fewer no line is taken from them.
AT_ONCE = 4  # Pairs of messages in one request.
# What goes in of the difference between the two messages, by its name in the saved file and its kind in `KINDS` of remote.py. There are two requests, because one
# holds two lines and one with shuffled labels.
FIRST = {"whole": "whole", "need": "along", "shuffled": "random", "sign": "second"}
THEN = {"own": "along", "older": "second"}
WAYS = (*FIRST, *THEN)


def gaps(done: dict[str, Any], wordings: tuple[str, str], names: list[str]) -> Any:
    """The difference between the states of two messages, for each of the entries of which both were read: entry x layer x place x width."""
    import torch

    pairs = [(f"{name}/{wordings[0]}", f"{name}/{wordings[1]}") for name in names]
    found = [done[a].float() - done[b].float() for a, b in pairs if a in done and b in done]
    if len(found) < LEAST * len(names) / 40:
        raise ValueError(f"Only {len(found)} of {len(names)} pairs were read")
    return torch.stack(found)


def line_of(pairs: Any) -> Any:
    """The mean difference, of length one at each layer and place."""
    import torch

    return torch.nn.functional.normalize(pairs.mean(0), dim=-1)


def halves(names: list[str]) -> dict[str, int]:
    """Each entry is in one of two halves, drawn by lot. The own line of an entry is made from the half in which it is not."""
    first = set(random.Random(SEED).sample(sorted(names), len(names) // 2))
    return {name: int(name not in first) for name in sorted(names)}


def carried_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The odds of an urgent first step, and the place of the last token before the reply on the study's line, after an exchange along lines of the other kind of
    entries. In the file, `pair` is the kind of the entries that are changed, and the first number of two belongs to the message that needs care."""
    import numpy
    import torch

    from .inside import in_batches, read_before
    from .remote import exchange_message

    tokenizer, errors = hosted.tokenizer, []
    have = {(r["pair"], r["key"]) for data in read_before(model, "carried") for r in data["rows"]}
    urgent, other = first_steps(tokenizer)
    words, cap = [*urgent, *other], 30.0 if model == "gemma" else None
    earlier = numpy.load(sorted(RAW.glob(f"*.{model}.early.npz"))[0], allow_pickle=False)
    layers, older = [int(n) for n in earlier["layers"]], torch.tensor(earlier["lines"])  # The line of claim 24, in the same layers.
    study = torch.tensor(numpy.load(sorted(RAW.glob(f"*.{model}.exchange.npz"))[0], allow_pickle=False)["lines"][LAYER[model]])
    goal = (LAYER[model], study, -1 - len(tokenizer.encode(OPENING, add_special_tokens=False)))
    rows = message_rows(model, tokenizer, tuple(sorted({w for sets in (NEED, SIGN) for pair in sets.values() for w in pair})))
    if len({r["after"] for r in rows.values()}) != 1:
        raise ValueError("The two kinds of messages are followed by different numbers of tokens")
    done = span_states(model, hosted, rows, layers, args, errors)
    names = {kind: sorted({k.split("/")[0] for k in rows if k.startswith(kind)}) for kind in NEED}
    need, sign = ({kind: gaps(done, sets[kind], names[kind]) for kind in names} for sets in (NEED, SIGN))
    numpy.savez_compressed(path.with_name(path.name.replace(".json.gz", ".npz")), layers=numpy.array(layers), **{
        f"{name}_{kind}": line_of(found[kind]).numpy().astype(numpy.float16) for name, found in (("need", need), ("sign", sign)) for kind in names})

    def call(batch: list[Row]) -> list[Row]:
        kind, half = batch[0]["pair"], batch[0]["half"]
        source = OTHER[kind]
        own = line_of(gaps(done, NEED[kind], [n for n, h in halves(names[kind]).items() if h != half]))
        chance = shuffled_lines(need[source], [r["key"] for r in batch])
        both = [rows[f"{r['key']}/{w}"] for r in batch for w in NEED[kind]]
        results: list[Row] = [dict(pair=kind, key=r["key"], half=half, changed={}, follows={}) for r in batch]
        for ways, line, second in ((FIRST, line_of(need[source]), line_of(sign[source])), (THEN, own, older)):
            changes: list[Row] = [dict(into=2 * n + into, of=2 * n + 1 - into, layer=layer, kind=way, chance=n, wide=False)
                                  for n in range(len(batch)) for way in ways.values() for into in (0, 1) for layer in range(len(layers))]
            found, facts = exchange_message(hosted, [m["ids"] for m in both], [m["words"] for m in both], both[0]["after"], changes, layers, line, second, chance,
                                            words, goal, cap)
            print("carried", kind, facts, flush=True)
            value, lies = [round(float(x), 3) for x in odds(found["words"], len(urgent))], [round(float(x), 2) for x in found["lies"]]
            place = len(both)
            for n, result in enumerate(results):
                result.setdefault("odds", value[2 * n:2 * n + 2])
                result.setdefault("lies", lies[2 * n:2 * n + 2])
                for way in ways:
                    result["changed"][way] = [value[place + into * len(layers):place + (into + 1) * len(layers)] for into in (0, 1)]
                    result["follows"][way] = [lies[place + into * len(layers):place + (into + 1) * len(layers)] for into in (0, 1)]
                    place += 2 * len(layers)
        return results

    out: list[Row] = []
    wanted = 0
    for kind in args.get("kinds", list(NEED)):
        for half in (0, 1):  # All pairs of a request have the same own line.
            asked: list[Row] = [dict(pair=kind, key=n, half=h) for n, h in halves(names[kind]).items() if h == half and (kind, n) not in have]
            wanted += len(asked)
            out += [found for _, found in in_batches(model, asked, AT_ONCE, call, args, errors)]
    write(path, dict(meta=dict(args["meta"], model=model, layers=layers, read_at=LAYER[model], ways=list(WAYS), errors=errors, stopped_early=len(out) < wanted),
                     rows=sorted(out, key=lambda r: (r["pair"], r["key"]))), indent=None)
