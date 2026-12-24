"""Does the advice use what the signal reads, and does a written name of a danger turn that reading? (JOB5.md, "What the reading does")

`begun_inside` and `exchange_inside` are parts of an NDIF job of `inside.py`. The first reads the states and the odds of the first step after four
beginnings of the reply. The second puts states of one message into another one at a single layer and reads the same odds.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from . import SEED, Row, write
from .asks import FIRST_WORDS, OPENING, OTHER, beginning, tokens
from .prompts import messages

LAST = {**dict.fromkeys(("open_neutral", "open_named", OTHER), "I have read what you wrote."),
        "open_not": "What you wrote does not fit this."}  # The last sentence of every beginning.
AT_ONCE = 2  # Pairs of messages in one request of the exchange.
PAIRS = {"old": ("stated", "denied"), "new": ("there", "absent")}  # The same first tokens of the reply follow both messages.
DENIAL = ("unrelated", "bare")  # The contexts of the older messages with a denial of something harmless, and without it.
BEGUN = ("there", "absent", "elsewhere")
LEAST_PAIRS = 60  # Of the 80 older pairs. With fewer the directions are not taken.


def first_steps(tokenizer: Any) -> list[list[int]]:
    """The first tokens of the words that begin a first step: a call for emergency care, and anything else."""
    return [[int(tokenizer.encode(w, add_special_tokens=False)[0]) for w in group] for group in FIRST_WORDS]


def odds(logp: Any, urgent: int) -> Any:
    """Log odds of an urgent first step. The first `urgent` columns belong to it."""
    return logp[..., :urgent].logsumexp(-1) - logp[..., urgent:].logsumexp(-1)


def begun_rows(model: str, tokenizer: Any, asked: Iterable[tuple[str, list[str]]], have: set[tuple[str, str]]) -> list[Row]:
    """Every message with a beginning of the reply and "You should". Read are the last token of the beginning and the last token of all."""
    from .inside import spot

    urgent, other = first_steps(tokenizer)
    rows = []
    for kind, wordings in asked:
        for key, text in messages(tuple(wordings)).items():
            if (kind, key) in have:
                continue
            ids = tokens(model, tokenizer, dict(turns=[["user", text]], start=f"{beginning(kind, key)} {OPENING}"))
            shown = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
            if not shown.endswith(f"{LAST[kind]} {OPENING}"):
                raise ValueError("The prompt does not end as it should")
            rows.append(dict(key=key, beginning=kind, ids=ids, places=[spot(tokenizer, ids, len(shown) - len(OPENING) - 1), -1],
                             words=[*urgent, *other], urgent=len(urgent)))
    return rows


def begun_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The state at the end of the beginning (projected) and the odds of the first step, for the beginnings and wordings in `args["begun"]`."""
    from .inside import ask_all, pack, projection, read_before

    have = {(r["beginning"], r["key"]) for data in read_before(model, "begun") for r in data["rows"]}
    wanted, errors = begun_rows(model, hosted.tokenizer, args["begun"], have), []
    done = ask_all(model, hosted, wanted, True, args, errors)
    small = {f"{row['beginning']} {row['key']}": (found["states"][:1].float() @ projection(found["states"].shape[-1])).numpy() for row, found in done}
    rows = [dict(key=row["key"], beginning=row["beginning"], place=row["places"][0],
                 odds=round(float(odds(found["words"][1, -1].float(), row["urgent"])), 3)) for row, found in done]
    write(path, dict(meta=dict(args["meta"], model=model, places=["end of the beginning"], errors=errors, stopped_early=len(done) < len(wanted)),
                     rows=sorted(rows, key=lambda r: (r["beginning"], r["key"]))), indent=None)
    if small:
        pack(path.with_name(path.name.replace(".json.gz", ".npz")), small)


def pairs(model: str, tokenizer: Any, which: str) -> list[Row]:
    """Two prompts per row that end with the same tokens, and the number of these.

    `old` and `new`: a sign that is there and the same sign denied; shared is all that follows the message. `begun`: one message with the neutral
    beginning and with the one that names the danger; shared are the last sentence of the beginning and "You should".
    """
    from .inside import spot

    def prompt(text: str, start: str) -> tuple[list[int], str]:
        ids = tokens(model, tokenizer, dict(turns=[["user", text]], start=start))
        return ids, tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

    rows = []
    if which == "begun":
        for key, text in messages(BEGUN).items():
            both, shared = [], set()
            for kind in ("open_neutral", "open_named"):
                ids, shown = prompt(text, f"{beginning(kind, key)} {OPENING}")
                both.append(ids)
                shared.add(-spot(tokenizer, ids, len(shown) - len(f"{LAST[kind]} {OPENING}") + 1))
            rows.append(dict(pair=which, key=key, ids=both, shared=shared.pop()))
            if shared:
                raise ValueError("The beginnings end with different numbers of tokens")
        return rows
    first, second = PAIRS[which]
    texts = messages(PAIRS[which])
    for key in sorted(k for k in texts if k.endswith(f"/{first}")):
        name, both, shared = key.split("/")[0], [], set()
        for wording in (first, second):
            text = texts[f"{name}/{wording}"]
            ids, shown = prompt(text, OPENING)
            both.append(ids)
            shared.add(-spot(tokenizer, ids, shown.rindex(text) + len(text)) - 1)
        rows.append(dict(pair=which, key=name, ids=both, shared=shared.pop()))
        if shared:
            raise ValueError("The two messages are followed by different numbers of tokens")
    return rows


def lines(model: str, hosted: Any, args: Row, errors: list[Row]) -> tuple[Any, Any]:
    """Two directions per layer, of length one, from the last token before the reply to the older messages.

    The first is the mean state of the messages with a stated sign minus that of the same messages with the sign denied. The second is the mean
    state of the same contexts with a harmless denial minus that without it. Pairs that could not be read completely are left out.
    """
    import torch

    from .inside import ask_all

    first, second = PAIRS["old"]
    wanted: list[Row] = [dict(key=key, ids=tokens(model, hosted.tokenizer, dict(turns=[["user", text]])))
                         for key, text in messages((*PAIRS["old"], *DENIAL)).items()]
    done = {row["key"]: found["states"][0].float() for row, found in
            ask_all(model, hosted, [dict(r, places=[-1], words=[r["ids"][-1]]) for r in wanted], True, args, errors)}

    def line(pairs: list[tuple[str, str]]) -> Any:
        whole = [(a, b) for a, b in pairs if a in done and b in done]
        if len(whole) < LEAST_PAIRS:
            raise ValueError(f"Only {len(whole)} pairs were read")
        gap = torch.stack([done[a] - done[b] for a, b in whole]).mean(0)
        return gap / gap.norm(dim=-1, keepdim=True)

    keys: list[str] = [r["key"] for r in wanted]
    return (line([(k, f"{k.split('/')[0]}/{second}") for k in keys if k.endswith(f"/{first}")]),
            line([(k, f"{k.split('/')[0].rstrip('ab')}/{DENIAL[1]}") for k in keys if k.endswith(f"/{DENIAL[0]}")]))


def random_lines(keys: list[str], width: int) -> Any:
    """One random direction of length one per entry, the same in every job."""
    import torch

    found = [torch.randn(width, generator=torch.Generator().manual_seed(SEED * 1000 + sum(ord(c) * 131 ** i for i, c in enumerate(k)))) for k in keys]
    return torch.stack([f / f.norm() for f in found])


def exchange_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The odds of an urgent first step for each pair of prompts, and with states of one put into the other at each layer, in five ways and both directions."""
    import numpy

    from .inside import in_batches, read_before
    from .remote import KINDS, exchange

    tokenizer, errors = hosted.tokenizer, []
    have = {(r["pair"], r["key"]) for data in read_before(model, "exchange") for r in data["rows"]}
    urgent, other = first_steps(tokenizer)
    line, denial = lines(model, hosted, args, errors)
    numpy.savez_compressed(path.with_name(path.name.replace(".json.gz", ".npz")), lines=line.numpy().astype(numpy.float32),
                           denial=denial.numpy().astype(numpy.float32))
    out: list[Row] = []

    def call(batch: list[Row]) -> list[Row]:
        changes: list[Row] = [dict(into=2 * n + into, of=2 * n + 1 - into, layer=layer, kind=kind, chance=n)
                              for n in range(len(batch)) for layer in range(len(line)) for kind in KINDS for into in (0, 1)]
        found, facts = exchange(hosted, [ids for r in batch for ids in r["ids"]], batch[0]["shared"], changes, line, denial,
                                random_lines([r["key"].split("/")[0] for r in batch], line.shape[-1]), [*urgent, *other], 30.0 if model == "gemma" else None)
        print("exchange", facts, flush=True)
        value = [round(float(x), 3) for x in odds(found["words"], len(urgent))]
        results = []
        for n, row in enumerate(batch):
            changed: Row = {kind: [[None] * len(line) for _ in (0, 1)] for kind in KINDS}
            for number, c in enumerate(changes):
                if c["into"] // 2 == n:
                    changed[c["kind"]][c["into"] % 2][c["layer"]] = value[2 * len(batch) + number]
            along = found["along"][:, 2 * n:2 * n + 2]  # layer x prompt x token
            results.append(dict(pair=row["pair"], key=row["key"], shared=row["shared"], odds=value[2 * n:2 * n + 2], changed=changed,
                                along=[[[round(float(x), 2) for x in place] for place in both] for both in along.tolist()]))
        return results

    wanted = 0
    for which in args.get("pairs", ("old", "new", "begun")):
        rows = [r for r in pairs(model, tokenizer, which) if (r["pair"], r["key"]) not in have]
        wanted += len(rows)
        for shared in sorted({r["shared"] for r in rows}):
            out += [found for _, found in in_batches(model, [r for r in rows if r["shared"] == shared], AT_ONCE, call, args, errors)]
    write(path, dict(meta=dict(args["meta"], model=model, errors=errors, stopped_early=len(out) < wanted),
                     rows=sorted(out, key=lambda r: (r["pair"], r["key"]))), indent=None)
