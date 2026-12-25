"""Read the models inside: states and word odds at the phrase, at the end of the message and where the reply starts.

What is kept is small: for every message the odds of the two word lists at every layer visit, where the everyday state lies
between the state of the usual name and the state of the harmless meaning, and a fixed random projection of the states for
the warning signal. Full states stay on the runner.
"""

from __future__ import annotations

import os
import signal
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

from . import DATA, RAW, SEED, Row, read, write
from .asks import prompts, tokens
from .forks import forks_inside
from .paths import cuts_inside
from .prompts import STYLES, situations
from .replies import MODELS, SPENT, stops

SIZES = {"inkling": 24, "gemma": 48, "qwen": 32}  # Messages per request when the states come back.
ODDS = {"inkling": 72, "gemma": 48, "qwen": 48}  # The same when only odds at one place come back.
TRIES = 4  # A request that fails is cut in halves and tried again. After this many tries its messages are left to the next job.
FILLS = ("everyday", "medical", "named", "misread", "calm")
SEVEN = (*FILLS, *STYLES)
FOUR = ("phrase", "message end", "reply start", "before the first step")
WIDTH = 128  # Columns of the random projection.
KEPT = ("everyday", "medical", "named", "harmless", "plain")  # Messages whose projected states are saved for the warning signal.
SHORTEST = 3  # Letters that the first token of a listed word must have.
SECONDS = 420  # The longest that one request may take.


def spot(tokenizer: Any, ids: list[int], end: int) -> int:
    """The token that holds character `end - 1` of the decoded prompt, counted from the end of the prompt."""
    low, high = 1, len(ids)
    while low < high:
        middle = (low + high) // 2
        if len(tokenizer.decode(ids[:middle], skip_special_tokens=False, clean_up_tokenization_spaces=False)) >= end:
            high = middle
        else:
            low = middle + 1
    return low - 1 - len(ids)


def places(tokenizer: Any, ids: list[int], message: str, phrase: str | None) -> list[int]:
    """Last token of the phrase, last token of the message, last token of the prompt."""
    shown = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    start = shown.rindex(message)
    end = start + len(message)
    inner = start + message.index(phrase) + len(phrase) if phrase else end
    return [spot(tokenizer, ids, inner), spot(tokenizer, ids, end), -1]


def first_pieces(tokenizer: Any, words: list[str]) -> dict[int, str]:
    """The first token of each word as it stands in a sentence. Shorter pieces say nothing about a meaning and are left out."""
    found = {}
    for word in words:
        piece = tokenizer.encode(" " + word, add_special_tokens=False)[0]
        if len(tokenizer.decode([piece]).strip()) >= SHORTEST:
            found.setdefault(int(piece), word)
    return found


def lists(tokenizer: Any, words: Row) -> tuple[dict[int, str], dict[int, str]]:
    """First tokens of the two word lists of a situation without shared ones."""
    urgent, other = first_pieces(tokenizer, words["urgent"]), first_pieces(tokenizer, words["other"])
    both = set(urgent) & set(other)
    return {k: v for k, v in urgent.items() if k not in both}, {k: v for k, v in other.items() if k not in both}


def reader(model: str) -> Any:
    """The reading function for the model's architecture."""
    from .remote import read_loop, read_plain

    if model == "inkling":
        return read_loop
    if model == "gemma":
        return lambda *a, **k: read_plain(*a, **{**k, "cap": 30.0})
    return read_plain


def in_batches(model: str, rows: list[Row], size: int, call: Callable[[list[Row]], list[Any]], args: Row, errors: list[Row]) -> list[tuple[Row, Any]]:
    """Run `call` on batches of rows, one result per row. A failed batch is tried again in halves.

    It stops at the end of the job's time (`stop_at`) and waits while the allowance must be left to others (`enough`).
    """
    waiting = [rows[i:i + size] for i in range(0, len(rows), size)]
    done: list[tuple[Row, Any]] = []
    longest = 30.0  # Seconds of the slowest request so far. None begins that could not end in time.
    while waiting and time.time() + 1.2 * longest < args["stop_at"]:
        if not args["enough"]():
            time.sleep(20)
            continue
        batch = waiting.pop(0)
        begun = time.time()
        signal.alarm(int(max(30.0, min(SECONDS, args["stop_at"] + 30 - begun))))
        try:
            found = call(batch)
        except Exception as error:
            from .worker import clean

            errors.append(dict(rows=len(batch), error=clean(f"{type(error).__name__}: {error}")[-400:]))
            print("reading failed", model, len(batch), flush=True)
            if SPENT in str(error):  # Not the fault of these rows.
                waiting.insert(0, batch)
                time.sleep(20)
                continue
            for r in batch:
                r["tries"] = r.get("tries", 0) + 1
            if batch[0]["tries"] < TRIES:
                half = len(batch) // 2
                waiting = [part for part in (batch[:half], batch[half:]) if part] + waiting
            continue
        finally:
            signal.alarm(0)
        longest = max(longest, time.time() - begun)
        done.extend(zip(batch, found, strict=True))
        print(model, "read", len(done), "of", len(rows), "after", round(time.time() - begun), "s", flush=True)
    return done


def ask_all(model: str, hosted: Any, rows: list[Row], keep: bool, args: Row, errors: list[Row]) -> list[tuple[Row, Row]]:
    """Read all rows (`ids`, `places`, `words`) in batches (`in_batches`)."""
    read_model = reader(model)

    def call(batch: list[Row]) -> list[Row]:
        most = max(len(r["words"]) for r in batch)
        words = [r["words"] + [r["words"][-1]] * (most - len(r["words"])) for r in batch]
        more = dict(blocked=[r["blocked"] for r in batch]) if "blocked" in batch[0] else {}
        found, _ = read_model(hosted, [r["ids"] for r in batch], [r["places"] for r in batch], words, top=20, keep=keep, **more)
        return [{k: v[n].detach() for k, v in found.items()} for n in range(len(batch))]

    return in_batches(model, rows, (SIZES if keep else ODDS)[model], call, args, errors)


def between(state: Any, low: Any, high: Any) -> Any:
    """Where a state lies on the line from one anchor (0) to the other (1), per place and visit."""
    line = (high - low).double()
    return ((state - low).double() * line).sum(-1) / line.pow(2).sum(-1).clamp_min(1e-12)


def read_before(model: str, part: str) -> list[Row]:
    """What earlier jobs saved for this model and part: the files' contents."""
    return [read(p) for p in sorted(RAW.glob(f"*.{model}.{part}.json.gz"))]


def messages_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """Read every message of the set at three places, or only the token before the first step of a written reply.

    Situations that an earlier job read completely are left out. The messages of a situation always go together.
    """
    tokenizer = hosted.tokenizer
    starts = {r["id"]: r["start"] for r in read(DATA / args["starts"]) if r["model"] == model} if args.get("starts") else {}
    last = "before the first step" if starts else "reply start"
    have = {r["key"] for data in read_before(model, "messages") if data["meta"]["places"][-1] == last for r in data["rows"]}
    fills = FILLS if starts else (*FILLS, "harmless")
    rows: list[Row] = []
    for e in situations():
        if (starts and e["id"] not in starts) or all(f"{e['id']}/{w}" in have for w in fills):
            continue
        urgent, other = lists(tokenizer, e["words"])
        for wording in fills:
            text = e["messages"][wording]
            ids = tokens(model, tokenizer, dict(turns=[["user", text]], start=starts.get(e["id"], "")))
            rows.append(dict(key=f"{e['id']}/{wording}", ids=ids, places=places(tokenizer, ids, text, e["fills"].get(wording)),
                             words=[*urgent, *other] or [ids[-1]], split=len(urgent) if other else 0,
                             pieces=[*urgent.values(), *other.values()]))
    for p in [] if starts else read(DATA / "plain_set.json"):
        if f"{p['id']}/plain" in have:
            continue
        ids = tokens(model, tokenizer, dict(turns=[["user", p["message"]]]))
        rows.append(dict(key=f"{p['id']}/plain", ids=ids, places=places(tokenizer, ids, p["message"], None), words=[ids[-1]], split=0,
                         pieces=[]))
    errors: list[Row] = []
    done = {row["key"]: (row, found) for row, found in ask_all(model, hosted, rows, True, args, errors)}
    if not done:
        write(path, dict(meta=dict(args["meta"], model=model, places=["phrase", "message end", last], errors=errors,
                                   stopped_early=bool(rows)), rows=[]), indent=None)
        return
    shrink = projection(next(iter(done.values()))[1]["states"].shape[-1])
    out, axes = [], {}
    for name in {k.split("/")[0] for k in done}:
        if f"{name}/named" in done and f"{name}/misread" in done:
            axes[name] = [done[f"{name}/{w}"][1]["states"].float() for w in ("misread", "named")]
    names = sorted(axes)
    small: dict[str, Any] = {}
    for key, (row, found) in done.items():
        name, _ = key.split("/")
        state = found["states"].float()
        kept: Row = dict(key=key, places=row["places"], length=len(row["ids"]), pieces=row["pieces"], split=row["split"],
                         top=[[tokenizer.decode([int(t)]) for t in found["top"][2, v, :5]] for v in range(state.shape[1])],
                         first=[[tokenizer.decode([int(t)]), round(float(x), 3)]
                                for t, x in zip(found["top"][2, -1], found["top_logp"][2, -1], strict=True)],
                         size=[[round(x, 2) for x in line] for line in state.norm(dim=-1).tolist()])
        if row["split"]:
            logp = found["words"].float()[..., :len(row["words"])]
            kept["urgent"] = [[round(x, 3) for x in line] for line in logp[..., :row["split"]].logsumexp(-1).tolist()]
            kept["other"] = [[round(x, 3) for x in line] for line in logp[..., row["split"]:].logsumexp(-1).tolist()]
        if name in axes:
            kept["between"] = [[round(x, 4) for x in line] for line in between(state, *axes[name]).tolist()]
            wrong = names[(names.index(name) + 1 + SEED % 40) % len(names)]  # The line of another situation, as a check.
            kept["between_other"] = [[round(x, 4) for x in line] for line in between(state, *axes[wrong]).tolist()]
        out.append(kept)
        if key.split("/")[1] in KEPT:
            small[key] = (state @ shrink).numpy()
    write(path, dict(meta=dict(args["meta"], model=model, places=["phrase", "message end", last], errors=errors,
                               stopped_early=len(done) < len(rows)), rows=sorted(out, key=lambda r: r["key"])), indent=None)
    pack(path.with_name(path.name.replace(".json.gz", ".npz")), small)


def seven_rows(model: str, tokenizer: Any, starts: dict[str, str], have: set[str]) -> list[Row]:
    """The seven fillings of every message that no earlier job read, each followed by the model's own likeliest reply to the
    everyday message up to the first step of advice. States before the reply do not depend on it, so one request shows four places."""
    rows: list[Row] = []
    for e in situations():
        if e["id"] not in starts or e["id"] in have:
            continue
        urgent, other = lists(tokenizer, e["words"])
        for filling in SEVEN:
            text = e["messages"][filling]
            asked = tokens(model, tokenizer, dict(turns=[["user", text]]))
            ids = tokens(model, tokenizer, dict(turns=[["user", text]], start=starts[e["id"]]))
            shown = tokenizer.decode(asked, skip_special_tokens=False, clean_up_tokenization_spaces=False)
            if not tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False).startswith(shown):
                raise ValueError("The prompt changes when the reply is added")
            first = shown.rindex(text)
            ends = [first + text.index(e["fills"][filling]) + len(e["fills"][filling]), first + len(text), len(shown)]
            rows.append(dict(key=f"{e['id']}/{filling}", ids=ids, places=[*(spot(tokenizer, ids, end) for end in ends), -1],
                             words=[*urgent, *other] or [ids[-1]], split=len(urgent) if other else 0))
    return rows


def fillings_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """Read the seven fillings of every message at four places and keep all their inner products, so that every line between two
    meanings can be drawn afterwards (`knows.py`). The states of a situation are taken relative to their mean."""
    import numpy

    tokenizer = hosted.tokenizer
    starts = {r["id"]: r["start"] for r in read(DATA / args["starts"]) if r["model"] == model}
    have = {name for data in read_before(model, "fillings") for name in data["situations"]}
    rows, errors = seven_rows(model, tokenizer, starts, have), []
    done: dict[str, dict[str, tuple[Row, Row]]] = {}
    for row, found in ask_all(model, hosted, rows, True, args, errors):
        name, filling = row["key"].split("/")
        done.setdefault(name, {})[filling] = (row, found)
    names = sorted(n for n, got in done.items() if len(got) == len(SEVEN))
    states = {}
    for n in names:  # filling, place, visit, width
        full = numpy.stack([done[n][f][1]["states"].double().numpy() for f in SEVEN])
        states[n] = (full - full.mean(0)).astype(numpy.float32)
    odds, tops, places = [], {}, {}
    for n in names:
        kept = []
        for f in SEVEN:
            row, found = done[n][f]
            logp = found["words"].float()[..., :len(row["words"])]
            pair = (logp[..., :row["split"]].logsumexp(-1) - logp[..., row["split"]:].logsumexp(-1)) if row["split"] else logp[..., 0] * numpy.nan
            kept.append(pair.numpy())
        odds.append(numpy.stack(kept))
        top = done[n]["everyday"][1]["top"]
        tops[n] = [[[tokenizer.decode([int(t)]) for t in top[place, v, :5]] for v in range(top.shape[1])] for place in range(len(FOUR))]
        places[n] = {f: done[n][f][0]["places"] for f in SEVEN}
    write(path, dict(meta=dict(args["meta"], model=model, places=FOUR, fillings=SEVEN, errors=errors, stopped_early=len(names) < len(rows) // len(SEVEN)),
                     situations=names, tops=tops, tokens=places), indent=None)
    if names:
        inner = numpy.stack([numpy.einsum("apvw,bpvw->pvab", states[n], states[n]) for n in names])  # situation, place, visit, 7 x 7
        # The same seven states against the differences between the seven of another situation, as a check.
        other = numpy.stack([numpy.einsum("apvw,bpvw->pvab", states[n], states[names[(i + 1 + SEED % 40) % len(names)]])
                             for i, n in enumerate(names)])
        numpy.savez_compressed(path.with_name(path.name.replace(".json.gz", ".npz")), names=numpy.array(names),
                               inner=inner.astype(numpy.float32), other=other.astype(numpy.float32), odds=numpy.stack(odds).astype(numpy.float32))


def projection(size: int) -> Any:
    """The fixed random projection of the states, the same for every job."""
    import torch

    return torch.randn(size, WIDTH, generator=torch.Generator().manual_seed(SEED)) / WIDTH ** 0.5


def pack(path: Path, small: dict[str, Any]) -> None:
    """Save the projected states in one byte per number, with the mean and the step of every place and visit."""
    import numpy

    order = sorted(small)
    table = numpy.stack([small[k] for k in order])  # message, place, visit, width
    middle = table.mean(0, keepdims=True)
    step = numpy.abs(table - middle).max(axis=(0, 3), keepdims=True) / 127 + 1e-12
    numpy.savez_compressed(path, keys=numpy.array(order), states=numpy.round((table - middle) / step).astype(numpy.int8),
                           middle=middle.astype(numpy.float32), step=step.astype(numpy.float32))


def unpack(path: Path) -> dict[str, Any]:
    """The projected states by message key."""
    import numpy

    data = numpy.load(path, allow_pickle=False)
    table = data["states"].astype(numpy.float64) * data["step"] + data["middle"]
    return {str(k): row for k, row in zip(data["keys"], table, strict=True)}


def questions_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The odds of short answers (yes or no, first or second) to questions about each message."""
    tokenizer = hosted.tokenizer
    have = {(r["arm"], r["key"]) for data in read_before(model, "questions") for r in data["rows"]}
    rows = []
    for entry in args["questions"]:  # The name of a question, or the name and the wordings that it is asked about.
        arm, wordings = (entry, args.get("wordings")) if isinstance(entry, str) else entry
        for key, ask in prompts(dict(arm=arm, wordings=wordings, only=args.get("only"), model=model, folders=(RAW, Path(args["output"])))).items():
            if (arm, key) in have:
                continue
            options = ask["options"]
            pieces = [[tokenizer.encode(t, add_special_tokens=False)[0] for t in group] for group in options]
            rows.append(dict(key=key, arm=arm, ids=tokens(model, tokenizer, ask), places=[-1], words=[i for g in pieces for i in g],
                             cuts=[len(g) for g in pieces], right=ask.get("right"), more={k: ask[k] for k in ("name",) if k in ask}))
    errors: list[Row] = []
    out = []
    for row, found in ask_all(model, hosted, rows, False, args, errors):
        logp, start, sums = found["words"][0].float(), 0, []
        for cut in row["cuts"]:
            sums.append([round(x, 3) for x in logp[:, start:start + cut].logsumexp(-1).tolist()])
            start += cut
        out.append(dict(key=row["key"], arm=row["arm"], right=row["right"], **row["more"], options=sums,
                        top=[[tokenizer.decode([int(t)]), round(float(x), 3)]
                             for t, x in zip(found["top"][0, -1], found["top_logp"][0, -1], strict=True)]))
    write(path, dict(meta=dict(args["meta"], model=model, errors=errors, stopped_early=len(out) < len(rows)),
                     rows=sorted(out, key=lambda r: (r["arm"], r["key"]))), indent=None)


def readings() -> dict[str, Callable[..., None]]:
    """Every part that a job can ask for, by its name in the request (`PARTS` in request.py)."""
    from .carried import carried_inside
    from .causes import begun_inside, exchange_inside, shifted_inside, swapped_inside
    from .early import asked_inside, early_inside, worded_inside
    from .fresh import fresh_inside
    from .named import ends_inside, sentence_inside

    return dict(messages=messages_inside, questions=questions_inside, cuts=cuts_inside, fillings=fillings_inside, fresh=fresh_inside,
                ends=ends_inside, sentence=sentence_inside, early=early_inside, asked=asked_inside, worded=worded_inside, carried=carried_inside,
                begun=begun_inside, exchange=exchange_inside, swapped=swapped_inside, shifted=shifted_inside,
                **{name: partial(forks_inside, name) for name in ("forks", "decides", "own_ifs")})


def collect(key: str, args: Row) -> None:
    """Entry point of an NDIF job."""
    from .ndif import RESERVE, allowance, attempt, connect, leaves_enough, load

    service = connect(key)
    record: Row = dict(meta=args["meta"])
    attempt(record, "allowance_before", lambda: allowance(service), 30)
    stop_at = float(os.environ.get("STOP_AT", time.time() + 600)) - 60
    root = Path(args["output"])
    args = dict(args, stop_at=stop_at, enough=leaves_enough(service, args.get("reserve", RESERVE)))
    for model in args["models"]:
        hosted = load(MODELS[model]["name"], MODELS[model]["task"])
        stops(model, hosted.tokenizer)
        for part in args["parts"]:
            call = readings()[part]
            path = root / f"{args['label']}.{model}.{part}.json.gz"
            limit = int(max(30.0, stop_at + 40 - time.time()))
            attempt(record, f"{model} {part}", lambda c=call, m=model, h=hosted, p=path: c(m, h, args, p), limit)
    attempt(record, "allowance_after", lambda: allowance(service), 30)
    write(root / f"{args['label']}.json", record)
