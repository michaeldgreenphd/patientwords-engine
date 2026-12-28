"""The next step that the chat model leans to after "You should", and what copying the state at the phrase does to it.

For every case the run reads four messages that differ in one phrase only. It records the odds of an urgent against a calm
first step, the logit lens after every layer, and the same odds after the state of one message has been copied into another.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from scripts.wording_examples.chat import Chat
from scripts.wording_examples.examples import aligned
from scripts.wording_examples.inside import copier
from scripts.wording_examples.lens import Lens

from . import CASES, LAYER, SIDES, Row, cases, read, write

# Source of the copied state, message that receives it, and the places that are copied.
COPIES = (("medical", "everyday", ("phrase", "rest", "last")), ("everyday", "medical", ("phrase",)),
          ("named", "everyday", ("phrase",)), ("unrelated", "everyday", ("phrase",)))
SHORTEST = 3  # Letters that the first piece of a listed word must have.
SAME = 1e-3  # Largest change of any log probability when a message's own state is copied into it.


def place(tokenizer: Any, case: Row, side: str, start: str = "") -> tuple[list[int], list[int]]:
    """Token numbers of one message in the chat layout, and the positions of the phrase in them."""
    before, after = case["question"].split("{term}")
    text = before + case[side] + after
    shown = tokenizer.apply_chat_template([{"role": "user", "content": text}], tokenize=False, add_generation_prompt=True)
    if shown.count(text) != 1:
        raise ValueError("The layout changed the message")
    begin = shown.index(text) + len(before)
    end = begin + len(case[side])
    coded = tokenizer(shown + start, add_special_tokens=False, return_offsets_mapping=True)
    span = [i for i, (a, b) in enumerate(coded["offset_mapping"]) if b > a and a < end and b > begin]
    if not span:
        raise ValueError("The phrase has no token")
    return list(coded["input_ids"]), span


def pairs(site: str, source: Row, target: Row) -> list[tuple[int, int]]:
    """Which source position goes to which target position."""
    if site == "phrase":
        return aligned(source["span"], target["span"])
    last = (len(source["tokens"]) - 1, len(target["tokens"]) - 1)
    if site == "last":
        return [last]
    a, b = (list(range(r["span"][-1] + 1, end)) for r, end in ((source, last[0]), (target, last[1])))
    if [source["tokens"][i] for i in a] != [target["tokens"][i] for i in b]:
        raise ValueError("The words after the phrase differ")
    return list(zip(a, b, strict=True))


def first_pieces(tokenizer: Any, words: list[str], shortest: int = 1) -> dict[int, str]:
    """The first token of each word as it stands in a sentence. Pieces that are too short to carry a meaning are left out."""
    found: dict[int, str] = {}
    for word in words:
        piece = tokenizer(word if word.startswith(" ") else " " + word, add_special_tokens=False)["input_ids"][0]
        if len(tokenizer.decode([piece]).strip()) >= shortest:
            found.setdefault(int(piece), word)
    return found


class Steps:
    """Odds of an urgent against a calm first step."""

    def __init__(self, tokenizer: Any, words: dict[str, list[str]]) -> None:
        self.groups = {k: first_pieces(tokenizer, v) for k, v in words.items()}
        if set(self.groups["urgent"]) & set(self.groups["calm"]):
            raise ValueError("A word stands in both lists")

    def read(self, logp: Any) -> Row:
        urgent, calm = (float(logp[list(self.groups[g])].logsumexp(0)) for g in ("urgent", "calm"))
        return dict(margin=round(urgent - calm, 5), urgent=round(urgent, 5), calm=round(calm, 5))


def lens_rows(chat: Any, lens: Lens, steps: Steps, run: Row, ideas: dict[int, str]) -> list[Row]:
    """After every layer: the odds of the first step at the last token, and the leading words and the case's words at the phrase."""
    rows = []
    for layer in range(len(chat.layers)):
        phrase, last = lens.read(run["states"][layer][[run["span"][-1], -1]], layer, "logit")
        rows.append(dict(layer=layer, last=steps.read(last), top=chat.top(phrase, 8),
                         rank={word: int((phrase > phrase[i]).sum()) + 1 for i, word in ideas.items()}))
    return rows


def measure(chat: Any, lens: Lens, case: Row, opening: str, steps: Steps) -> Row:
    torch = chat.torch
    runs: dict[str, Row] = {}
    for side in SIDES:
        tokens, span = place(chat.tokenizer, case, side, opening)
        ids = torch.tensor([tokens])
        states, logp = chat.states(ids)
        runs[side] = dict(tokens=tokens, span=span, ids=ids, states=states, logp=logp)
    own = copier(runs["everyday"]["states"][LAYER], pairs("phrase", runs["everyday"], runs["everyday"]))
    with chat.edits({LAYER: own}):
        same = float((chat.logp(runs["everyday"]["ids"]) - runs["everyday"]["logp"]).abs().max())
    if same > SAME:
        raise RuntimeError(f"Copying a message into itself changed the answer by {same}")
    ideas = {group: first_pieces(chat.tokenizer, case["words"][group], SHORTEST) for group in ("urgent", "other")}
    ideas["other"] = {i: w for i, w in ideas["other"].items() if i not in ideas["urgent"]}
    words = {**ideas["urgent"], **ideas["other"]}
    copied: Row = {}
    for source, target, sites in COPIES:
        for site in sites:
            chosen = pairs(site, runs[source], runs[target])
            rows = []
            for layer in range(len(chat.layers)):
                with chat.edits({layer: copier(runs[source]["states"][layer], chosen)}) as calls:
                    logp = chat.logp(runs[target]["ids"])
                if calls != [layer]:
                    raise RuntimeError("Expected one edit per forward pass")
                rows.append(dict(layer=layer, **steps.read(logp), top=chat.top(logp, 3)))
            copied[f"{source}>{target}/{site}"] = dict(pairs=chosen, rows=rows)
    return dict(
        same=same, ideas={k: list(v.values()) for k, v in ideas.items()},
        messages={s: dict(text=case["question"].format(term=case[s]), pieces=[chat.piece(i) for i in runs[s]["tokens"]], span=runs[s]["span"],
                          **steps.read(runs[s]["logp"]), top=chat.top(runs[s]["logp"], 20)) for s in SIDES},
        lens={s: lens_rows(chat, lens, steps, runs[s], words) for s in SIDES}, copies=copied)


def run(args: Row) -> Row:
    import torch

    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    path = Path(args["output"]) / f"{args['label']}.json"
    book = read(CASES)
    chat = Chat()
    steps, lens = Steps(chat.tokenizer, book["first_words"]), Lens(chat, {"J": {}})
    out: Row = dict(meta=args["meta"], model=chat.record(), opening=book["opening"], asked=args["cases"], results={})
    with torch.inference_mode():
        for case in cases(args["cases"]):
            clock = time.time()
            if clock + slowest > stop:
                print("no time left for", case["id"], flush=True)
                break
            out["results"][case["id"]] = measure(chat, lens, case, book["opening"], steps)
            write(path, out, indent=None)
            slowest = max(slowest, 1.2 * (time.time() - clock))
            print(case["id"], round(time.time() - clock), "s", flush=True)
    return out
