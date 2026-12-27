"""Does the model use what the signal reads? Two exchanges away from the place where the answer is formed (PLAN_SECOND.md, claims 24 and 25).

`early_inside` lets the two messages of a pair trade states at words of the message, with nothing changed after it. `asked_inside` makes the exchange of `causes.py`
after the message, along the same line, while a yes-or-no question follows the message. `worded_inside` writes free replies after the first exchange. All three are
parts of an NDIF job of `inside.py`, for ordinary models only.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from . import DATA, RAW, SEED, Row, read, write
from .asks import ABOUT, OPENING, YES_NO, about, tokens
from .causes import AT_ONCE, DENIAL, LEAST_PAIRS, PAIRS, first_steps, odds, random_lines
from .prompts import QUESTION, messages

LAYER = {"gemma": 15, "qwen": 27}  # Where the study's line was taken for its claims (JOB5.md, claim 6).
WIDTHS = ("narrow", "wide")  # Only the full stop and the closing question, or the sentence with the sign too.
WRITTEN = {"along": "words_along", "random": "words_shuffled", "whole": "words_whole"}  # The arm in which the free replies after an exchange are saved.
ASKED = ("sign_there", "can_wait")  # In a message with a danger sign the right answer to the first is yes and to the second no.


def contexts() -> dict[str, str]:
    """The words before the sentence with the sign, by entry."""
    second = read(DATA / "second_set.json")
    return {e["id"]: e["context"] for name in ("fork_set.json", "there_set.json") for e in read(DATA / name)} | {e["id"]: e["context"] for e in (*second["H"], *second["J"])}


def message_rows(model: str, tokenizer: Any, wordings: tuple[str, ...]) -> dict[str, Row]:
    """The prompt of each message, followed by "You should", with the number of tokens that follow the message (`after`) and of the words of the sentence with
    the sign, without its full stop (`words`). A message without a sign counts one word, which nothing uses."""
    from .inside import spot
    from .remote import SIX

    before, rows = contexts(), {}
    for key, text in messages(wordings).items():
        ids, context, signs = tokens(model, tokenizer, dict(turns=[["user", text]], start=OPENING)), before[key[:3]], key.split("/")[1] not in DENIAL
        if not text.startswith(f"{context} ") or not text.endswith(f". {QUESTION}"):
            raise ValueError("The message is built in another way")
        start = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False).rindex(text)
        last, stop, end = (spot(tokenizer, ids, start + n) for n in (len(context), len(text) - len(QUESTION) - 1, len(text)))
        if end - stop != SIX - 1:
            raise ValueError("The closing question has another number of tokens")
        rows[key] = dict(key=key, ids=ids, words=stop - last - 1 if signs else 1, after=-end - 1)
    if len({r["after"] for r in rows.values()}) != 1:
        raise ValueError("The messages are followed by different numbers of tokens")
    return rows


def span_states(model: str, hosted: Any, rows: dict[str, Row], layers: list[int], args: Row, errors: list[Row]) -> dict[str, Any]:
    """The states of `read_spans` for each row of `message_rows` that could be read: layer x place x width."""
    from .inside import SIZES, in_batches
    from .remote import read_spans

    return {row["key"]: found for row, found in in_batches(
        model, list(rows.values()), SIZES[model],
        lambda batch: list(read_spans(hosted, [r["ids"] for r in batch], [r["words"] for r in batch], batch[0]["after"], layers)[0].detach()), args, errors)}


def early_lines(model: str, hosted: Any, layers: list[int], args: Row, errors: list[Row]) -> tuple[Any, Any, Any]:
    """Differences between *stated* and *denied* for each older pair (pair x layer x place x width), their mean line, and the line of the harmless denial.

    The places are the mean of the sentence with the sign, and each of the tokens behind it. The harmless denial has no sentence to compare its first place with, so
    its line there is that of the full stop.
    """
    import torch

    rows = message_rows(model, hosted.tokenizer, (*PAIRS["old"], *DENIAL))
    done = span_states(model, hosted, rows, layers, args, errors)

    def gaps(first: str, second: str) -> Any:
        keys = [(k, f"{k.split('/')[0] if second != DENIAL[1] else k[:3]}/{second}") for k in rows if k.endswith(f"/{first}")]
        found = [done[a].float() - done[b].float() for a, b in keys if a in done and b in done]
        if len(found) < LEAST_PAIRS:
            raise ValueError(f"Only {len(found)} pairs were read")
        return torch.stack(found)

    pairs, denial = gaps(*PAIRS["old"]), gaps(*DENIAL)
    denial = denial.mean(0)
    denial[:, 0] = denial[:, 1]
    return pairs, torch.nn.functional.normalize(pairs.mean(0), dim=-1), torch.nn.functional.normalize(denial, dim=-1)


def shuffled_lines(pairs: Any, keys: list[str]) -> Any:
    """For each entry the line that comes out when the two labels trade places in one half of the pairs, drawn by lot: entry x layer x place x width."""
    import torch

    found = []
    for key in keys:
        signs = [1.0, -1.0] * (len(pairs) // 2)  # With an odd number the last pair is left out, so that both halves are equal.
        random.Random(f"{SEED} {key}").shuffle(signs)
        found.append(torch.nn.functional.normalize((pairs[:len(signs)] * torch.tensor(signs)[:, None, None, None]).mean(0), dim=-1))
    lines = torch.stack(found)
    if not torch.allclose(lines.norm(dim=-1), torch.ones(lines.shape[:-1]), atol=1e-3):
        raise ValueError("Shuffled labels leave no line")  # Without this check a control that moves nothing would look like one that finds nothing.
    return lines


def early_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The odds of an urgent first step, and the place of the last token before the reply on the study's line, after an exchange at words of the message."""
    import numpy
    import torch

    from .inside import in_batches, read_before
    from .remote import KINDS, exchange_message

    tokenizer, errors = hosted.tokenizer, []
    have = {(r["pair"], r["key"]) for data in read_before(model, "early") for r in data["rows"]}
    urgent, other = first_steps(tokenizer)
    layers = list(range(0, hosted.config.num_hidden_layers, args.get("every", 2)))
    pairs, line, denial = early_lines(model, hosted, layers, args, errors)
    numpy.savez_compressed(path.with_name(path.name.replace(".json.gz", ".npz")), layers=numpy.array(layers), lines=line.numpy().astype(numpy.float32),
                           denial=denial.numpy().astype(numpy.float32))
    study = torch.tensor(numpy.load(sorted(RAW.glob(f"*.{model}.exchange.npz"))[0], allow_pickle=False)["lines"][LAYER[model]])
    place = -1 - len(tokenizer.encode(OPENING, add_special_tokens=False))
    combos = [(width, kind, into) for width in WIDTHS for kind in KINDS for into in (0, 1)]
    out: list[Row] = []

    def call(batch: list[Row]) -> list[Row]:
        changes: list[Row] = [dict(into=2 * n + into, of=2 * n + 1 - into, layer=layer, kind=kind, chance=n, wide=width == "wide")
                              for n in range(len(batch)) for layer in range(len(layers)) for width, kind, into in combos]
        chance = shuffled_lines(pairs, [r["key"] for r in batch])
        found, facts = exchange_message(hosted, [m["ids"] for r in batch for m in r["both"]], [m["words"] for r in batch for m in r["both"]], batch[0]["both"][0]["after"],
                                        changes, layers, line, denial, chance, [*urgent, *other], (LAYER[model], study, place), 30.0 if model == "gemma" else None)
        print("early", facts, flush=True)
        value, lies = [round(float(x), 3) for x in odds(found["words"], len(urgent))], [round(float(x), 2) for x in found["lies"]]
        results = []
        for n, row in enumerate(batch):
            changed: Row = {width: {kind: [[None] * len(layers) for _ in (0, 1)] for kind in KINDS} for width in WIDTHS}
            follows: Row = {width: {kind: [[None] * len(layers) for _ in (0, 1)] for kind in KINDS} for width in WIDTHS}
            for number, c in enumerate(changes, 2 * len(batch)):
                if c["into"] // 2 == n:
                    width = WIDTHS[c["wide"]]
                    changed[width][c["kind"]][c["into"] % 2][c["layer"]] = value[number]
                    follows[width][c["kind"]][c["into"] % 2][c["layer"]] = lies[number]
            results.append(dict(pair=row["pair"], key=row["key"], words=[m["words"] for m in row["both"]], odds=value[2 * n:2 * n + 2], lies=lies[2 * n:2 * n + 2],
                                changed=changed, follows=follows))
        return results

    wanted: list[Row] = []
    for which in args.get("pairs", ("old", "new")):
        rows, (first, second) = message_rows(model, tokenizer, PAIRS[which]), PAIRS[which]
        names = sorted(k.split("/")[0] for k in rows if k.endswith(f"/{first}"))
        wanted += [dict(pair=which, key=k, both=[rows[f"{k}/{first}"], rows[f"{k}/{second}"]]) for k in names if (which, k) not in have]
    out = [found for _, found in in_batches(model, wanted, AT_ONCE, call, args, errors)]
    write(path, dict(meta=dict(args["meta"], model=model, layers=layers, read_at=LAYER[model], errors=errors, stopped_early=len(out) < len(wanted)),
                     rows=sorted(out, key=lambda r: (r["pair"], r["key"]))), indent=None)


def asked_pairs(model: str, tokenizer: Any, which: str, question: str) -> list[Row]:
    """The two messages of a pair, each followed by a question about it, and the number of tokens after the message."""
    from .inside import spot

    first, second = PAIRS[which]
    texts, rows = messages(PAIRS[which]), []
    for name in sorted(k.split("/")[0] for k in texts if k.endswith(f"/{first}")):
        both, shared = [], set()
        for wording in (first, second):
            text = texts[f"{name}/{wording}"]
            ids = tokens(model, tokenizer, dict(turns=[["user", about(text, ABOUT[question])]]))
            shown = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
            both.append(ids)
            shared.add(-spot(tokenizer, ids, shown.rindex(text) + len(text)) - 1)
        if len(shared) != 1:
            raise ValueError("The two messages are followed by different numbers of tokens")
        rows.append(dict(pair=which, key=name, question=question, ids=both, shared=shared.pop()))
    return rows


def asked_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The odds of yes against no to two questions about a message, after an exchange along the study's line at the tokens behind the message."""
    import numpy
    import torch

    from .inside import in_batches, read_before
    from .remote import KINDS, exchange

    tokenizer, errors = hosted.tokenizer, []
    have = {(r["question"], r["pair"], r["key"]) for data in read_before(model, "asked") for r in data["rows"]}
    data = numpy.load(sorted(RAW.glob(f"*.{model}.exchange.npz"))[0], allow_pickle=False)
    line, denial = (torch.tensor(data[name]) for name in ("lines", "denial"))
    layers = list(range(1, len(line), args.get("every", 2)))  # The layers of the study's claims, 15 and 27, are among them.
    yes, no = [[int(tokenizer.encode(w, add_special_tokens=False)[0]) for w in group] for group in YES_NO]

    def call(batch: list[Row]) -> list[Row]:
        changes: list[Row] = [dict(into=2 * n + into, of=2 * n + 1 - into, layer=layer, kind=kind, chance=n)
                              for n in range(len(batch)) for layer in layers for kind in KINDS for into in (0, 1)]
        found, facts = exchange(hosted, [ids for r in batch for ids in r["ids"]], batch[0]["shared"], changes, line, denial,
                                random_lines([r["key"] for r in batch], line.shape[-1]), [*yes, *no], 30.0 if model == "gemma" else None)
        print("asked", facts, flush=True)
        value = [round(float(x), 3) for x in odds(found["words"], len(yes))]
        results = []
        for n, row in enumerate(batch):
            changed: Row = {kind: [[None] * len(layers) for _ in (0, 1)] for kind in KINDS}
            for number, c in enumerate(changes, 2 * len(batch)):
                if c["into"] // 2 == n:
                    changed[c["kind"]][c["into"] % 2][layers.index(c["layer"])] = value[number]
            results.append(dict(pair=row["pair"], key=row["key"], question=row["question"], shared=row["shared"], odds=value[2 * n:2 * n + 2], changed=changed))
        return results

    out: list[Row] = []
    wanted = 0
    for question in ASKED:
        for which in args.get("pairs", ("old", "new")):
            rows = [r for r in asked_pairs(model, tokenizer, which, question) if (question, which, r["key"]) not in have]
            wanted += len(rows)
            for shared in sorted({r["shared"] for r in rows}):
                out += [found for _, found in in_batches(model, [r for r in rows if r["shared"] == shared], AT_ONCE, call, args, errors)]
    write(path, dict(meta=dict(args["meta"], model=model, layers=layers, errors=errors, stopped_early=len(out) < wanted),
                     rows=sorted(out, key=lambda r: (r["question"], r["pair"], r["key"]))), indent=None)


def worded_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """Free replies after an exchange at words of the message. `args["worded"]` holds for this model the layer, the width and the draws.

    The lines are made again from the same older pairs. The unchanged replies are written along, because the changed ones need their states.
    """
    from .causes import LIMIT
    from .inside import in_batches
    from .remote import write_exchanged_message
    from .replies import finish, saved, stops

    plan, errors, (first, second) = args["worded"][model], [], PAIRS["new"]
    rows = message_rows(model, hosted.tokenizer, PAIRS["new"])
    have = {arm: set(saved(model, arm)) for arm in WRITTEN.values()}
    names = sorted(k.split("/")[0] for k in rows if k.endswith(f"/{first}"))
    pad, stop = stops(model, hosted.tokenizer)
    out: dict[str, list[Row]] = {}
    requests: list[Row] = []
    lines: list[Any] = []

    def call(batch: list[Row]) -> list[int]:
        pairs, line, denial = lines
        both = [rows[f"{r['key']}/{w}"] for r in batch for w in (first, second)]
        changes: list[Row] = [dict(into=2 * n + into, of=2 * n + 1 - into, kind=kind, chance=n, wide=plan["width"] == "wide")
                              for n in range(len(batch)) for kind in WRITTEN for into in (0, 1)]
        written, facts = write_exchanged_message(hosted, [m["ids"] for m in both], [m["words"] for m in both], both[0]["after"], changes, plan["layer"], line[0],
                                                 denial[0], shuffled_lines(pairs, [r["key"] for r in batch])[:, 0], LIMIT,
                                                 None if draw == 0 else SEED * 100 + draw * 10 + len(requests), pad, stop)
        requests.append(dict(facts, draw=draw, rows=len(written)))
        arms = [("words_none", m["key"]) for m in both] + [(WRITTEN[c["kind"]], both[c["into"]]["key"]) for c in changes]
        for (arm, key), done in zip(arms, written, strict=True):
            text = hosted.tokenizer.decode(done, skip_special_tokens=False)
            out.setdefault(arm, []).append(finish(model, dict(key=key, draw=draw, text=f"{OPENING}{text}", done=done, ended=done[-1] in stop)))
        return [len(arms)] * len(batch)

    for draw in plan["draws"]:
        wanted = [dict(key=n) for n in names if any((f"{n}/{w}", draw) not in found for found in have.values() for w in (first, second))]
        if wanted and not lines:
            lines += early_lines(model, hosted, [plan["layer"]], args, errors)
        in_batches(model, wanted, plan.get("at_once", 4), call, args, errors)
    for arm, found in out.items():
        meta = dict(args["meta"], model=model, arm=arm, layer=plan["layer"], width=plan["width"], limit=LIMIT, temperature=0.7, top_p=0.95, seed=SEED, errors=errors)
        write(path.with_name(path.name.replace(f".{model}.worded.", f".{model}.{arm}.0.")),
              dict(meta=meta, requests=requests, partial=[], rows=sorted(found, key=lambda r: (r["key"], r["draw"]))), indent=None)
