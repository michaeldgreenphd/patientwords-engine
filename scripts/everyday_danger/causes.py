"""Does the advice use what the signal reads, and does a written name of a danger turn that reading? (JOB5.md, "What the reading does")

`begun_inside` and `exchange_inside` are parts of an NDIF job of `inside.py`. The first reads the states and the odds of the first step after four
beginnings of the reply. The second puts states of one message into another one at a single layer and reads the same odds. After them `swapped_inside`
writes whole replies after such an exchange, and `shifted_inside` writes replies while a change of the states is held ("Does the advice go by the reading
while it is written?").
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from . import RAW, SEED, Row, read, write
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


def exchanged(model: str, folder: Path = RAW) -> list[Row]:
    """Every pair of prompts whose states were exchanged. Of a pair that was read twice the first reading counts."""
    found: dict[tuple[str, str], Row] = {}
    for path in sorted(folder.glob(f"*.{model}.exchange.json.gz")):
        for row in read(path)["rows"]:
            found.setdefault((row["pair"], row["key"]), row)
    return list(found.values())


SWAPS = {"new": "swap", "begun": "hold"}  # The first word of the arm in which the free replies to a kind of pair are saved.
LIMIT = 400  # Tokens of a free reply. It has to be written in one request (`write_exchanged`).


def swapped_rows(row: Row, kinds: list[str]) -> tuple[list[tuple[str, str]], list[Row]]:
    """Arm and message key of the two unchanged prompts of a pair and of the changed ones, and the changes that `write_exchanged` takes.

    `new`: both prompts are changed, each with states of the other. `begun`: only the prompt with the name of the danger is changed, with states
    of the neutral one.
    """
    first = SWAPS[row["pair"]]
    if row["pair"] == "begun":
        names, into = [(f"{first}_neutral", row["key"]), (f"{first}_none", row["key"])], (1,)
    else:
        names, into = [(f"{first}_none", f"{row['key']}/{w}") for w in PAIRS["new"]], (0, 1)
    changes: list[Row] = [dict(into=i, of=1 - i, kind=kind) for kind in kinds for i in into]
    return names + [(f"{first}_{c['kind']}", names[c["into"]][1]) for c in changes], changes


def swapped_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """Free replies after an exchange at one layer. `args["swapped"]` holds for this model the layer, and the kinds of exchange and draws for each kind of pair.

    The directions are those that the job of `exchange_inside` saved. Every arm goes into a file of its own, in the form of `replies.py`.
    """
    import numpy
    import torch

    from . import RAW
    from .inside import in_batches
    from .remote import write_exchanged
    from .replies import finish, saved, stops

    plan, errors = args["swapped"][model], []
    data = numpy.load(sorted(RAW.glob(f"*.{model}.exchange.npz"))[0], allow_pickle=False)
    layer = plan["layer"]
    line, denial = (torch.tensor(data[name][layer]) for name in ("lines", "denial"))
    pad, stop = stops(model, hosted.tokenizer)
    out: dict[str, list[Row]] = {}
    requests: list[Row] = []

    def call(batch: list[Row]) -> list[int]:
        names, ids, changes = [], [], []
        clean = [swapped_rows(r, kinds) for r in batch]
        for n, (row, (_, some)) in enumerate(zip(batch, clean, strict=True)):
            ids += row["ids"]
            changes += [dict(c, into=2 * n + c["into"], of=2 * n + c["of"], chance=n) for c in some]
        names = [a for found, _ in clean for a in found[:2]] + [a for found, _ in clean for a in found[2:]]
        written, facts = write_exchanged(hosted, ids, batch[0]["shared"], changes, layer, line, denial, random_lines([r["key"].split("/")[0] for r in batch], len(line)),
                                         LIMIT, None if draw == 0 else SEED * 100 + draw * 10 + len(requests), pad, stop)
        requests.append(dict(facts, draw=draw, rows=len(names)))
        for (arm, key), done in zip(names, written, strict=True):
            text = hosted.tokenizer.decode(done, skip_special_tokens=False)
            out.setdefault(arm, []).append(finish(model, dict(key=key, draw=draw, text=f"{OPENING}{text}", done=done, ended=done[-1] in stop)))
        return [len(names)] * len(batch)

    for which, spec in plan["pairs"].items():
        kinds = spec["kinds"]
        have = {arm: set(saved(model, arm)) for arm in [f"{SWAPS[which]}_{kind}" for kind in kinds]}
        rows = pairs(model, hosted.tokenizer, which)
        for draw in spec["draws"]:
            wanted = [r for r in rows if any((key, draw) not in have[arm] for arm, key in swapped_rows(r, kinds)[0] if arm in have)]
            for shared in sorted({r["shared"] for r in wanted}):
                in_batches(model, [dict(r) for r in wanted if r["shared"] == shared], spec.get("at_once", 4), call, args, errors)
    for arm, rows in out.items():
        meta = dict(args["meta"], model=model, arm=arm, layer=layer, limit=LIMIT, temperature=0.7, top_p=0.95, seed=SEED, errors=errors)
        write(path.with_name(path.name.replace(f".{model}.swapped.", f".{model}.{arm}.0.")), dict(meta=meta, requests=requests, partial=[], rows=sorted(rows, key=lambda r: (r["key"], r["draw"]))), indent=None)


KEEPS = ("keep_along", "keep_random")  # Claim 14: the exchange of claim 10 is held to the end of the reply.
UPS = {"up_one": 1, "up_two": 2, "up_random": 2}  # Claim 15: steps towards "there" from the last token before the reply on.
SHIFTS = (*KEEPS, *UPS)  # An arm whose name ends with "random" is moved along the random line of the entry instead of the signal's.
USUAL_LIMIT = 700  # Tokens of a reply to the usual prompt, as many as the unchanged replies had (`STAGES` in replies.py).


def shifted_rows(model: str, tokenizer: Any, arm: str, layer: int, step: float, folder: Path = RAW) -> list[Row]:
    """The prompts of an arm whose shift is held, how far the last tokens of each prompt are moved (`start`), and how far every token of the reply is (`hold`).

    `keep_`: each of the two messages of an entry goes to the place of the other one, at every token that the two prompts share at their end. The distance at
    the last of these is held in the reply. `up_`: all three messages of an entry go one or two steps towards "there", from the last token of the prompt on.
    """
    if arm in UPS:
        far = float(UPS[arm] * step)
        return [dict(key=key, ids=tokens(model, tokenizer, dict(turns=[["user", text]])), start=[far], hold=far) for key, text in messages(BEGUN).items()]
    places = {r["key"]: r for r in exchanged(model, folder) if r["pair"] == "new"}
    rows = []
    for pair in pairs(model, tokenizer, "new"):
        place = places[pair["key"]]
        if place["shared"] != pair["shared"]:
            raise ValueError("The saved places belong to other tokens")
        for own, other, wording, ids in zip(place["along"][layer], place["along"][layer][::-1], PAIRS["new"], pair["ids"], strict=True):
            start = [goal - now for now, goal in zip(own, other, strict=True)]
            rows.append(dict(key=f"{pair['key']}/{wording}", ids=ids, start=start, hold=start[-1]))
    return rows


def shifted_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """Free replies while a shift is held at one layer. `args["shifted"]` holds for this model the layer, the length of one step, and the draws of each arm.

    The lines and the places on them are those that the job of `exchange_inside` saved. Every arm goes into a file of its own, in the form of `replies.py`. It
    is written again after every request, so an error or the end of the time loses nothing that was finished.
    """
    import numpy
    import torch

    from . import RAW
    from .inside import in_batches
    from .remote import write_shifted
    from .replies import finish, saved, stops

    plan = args["shifted"][model]
    layer, step = plan["layer"], plan["step"]
    line = torch.tensor(numpy.load(sorted(RAW.glob(f"*.{model}.exchange.npz"))[0], allow_pickle=False)["lines"][layer])
    pad, stop = stops(model, hosted.tokenizer)
    requests: list[Row] = []

    def store() -> None:
        meta = dict(args["meta"], model=model, arm=arm, layer=layer, step=step, limit=limit, temperature=0.7, top_p=0.95, seed=SEED, errors=errors)
        write(path.with_name(path.name.replace(f".{model}.shifted.", f".{model}.{arm}.0.")),
              dict(meta=meta, requests=[r for r in requests if r["arm"] == arm], partial=[], rows=[out[place] for place in sorted(out)]), indent=None)

    def call(batch: list[Row]) -> list[int]:
        near = random_lines([r["key"].split("/")[0] for r in batch], len(line)) if arm.endswith("random") else line.expand(len(batch), -1)
        written, facts = write_shifted(hosted, [r["ids"] for r in batch], layer, near, [r["start"] for r in batch], [r["hold"] for r in batch], limit,
                                       None if draw == 0 else SEED * 100 + draw * 10 + len(requests), pad, stop)
        requests.append(dict(facts, arm=arm, draw=draw, rows=len(batch)))
        for row, done in zip(batch, written, strict=True):
            text = opening + hosted.tokenizer.decode(done, skip_special_tokens=False)
            out[row["key"], draw] = finish(model, dict(key=row["key"], draw=draw, text=text, done=done, ended=done[-1] in stop))
        store()
        return [len(done) for done in written]

    for arm, spec in plan["arms"].items():
        opening, limit = (OPENING, LIMIT) if arm in KEEPS else ("", USUAL_LIMIT)
        out: dict[tuple[str, int], Row] = {}
        errors: list[Row] = []
        have = set(saved(model, arm))
        rows = shifted_rows(model, hosted.tokenizer, arm, layer, step, RAW)
        for draw in spec["draws"]:
            wanted = sorted((r for r in rows if (r["key"], draw) not in have), key=lambda r: len(r["ids"]))
            for shared in sorted({len(r["start"]) for r in wanted}):
                in_batches(model, [dict(r) for r in wanted if len(r["start"]) == shared], spec.get("at_once", 40), call, args, errors)
        if out or errors:
            store()
