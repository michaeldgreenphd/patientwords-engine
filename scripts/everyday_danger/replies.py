"""Ask hosted models for many replies: several requests at once, long replies in stages, results saved after each batch.

A batch runs until its longest reply ends. So every reply first gets a short stage, and the unfinished ones of all
batches go on together in new batches. A job that runs out of time saves the tokens of unfinished replies, and the next job
goes on from there. Without this, long replies would be lost more often than short ones.
"""

from __future__ import annotations

import multiprocessing
import os
import random
import signal
import time
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Executor, Future, ProcessPoolExecutor, wait
from pathlib import Path
from typing import Any

from . import DATA, RAW, SEED, Row, read, write
from .asks import prompts, tokens
from .text import without_amounts
from .worker import clean

MODELS: dict[str, Row] = {
    "inkling": dict(name="thinkingmachines/inkling-2-mini", task="image-text-to-text"),
    "gemma": dict(name="unsloth/gemma-2-2b-it", task="text-generation"),
    "qwen": dict(name="Qwen/Qwen3-4B", task="text-generation"),
}
STAGES = (160, 160, 160, 220)  # 700 new tokens at most.
BUDGET = {"inkling": 21_000, "gemma": 26_000, "qwen": 26_000}  # Tokens (prompt and reply) that one request may hold.
MOST = 128  # Replies per request.
LANES = {"inkling": 2, "gemma": 1, "qwen": 2}  # Requests side by side for each model.
UNUSED = ("replies-01.", "replies-02.")  # These two jobs lost their unfinished replies, so what they kept is too short on average.
SPENT = "Runtime limit reached"  # The service's refusal when the hour's running time is used up.
CLIENT: Row = {}


def files(model: str, arm: str, folder: Path) -> list[Row]:
    """The saved files of one model and arm, without the two unused jobs."""
    found = [read(p) for p in sorted(folder.glob(f"*.{model}.{arm}*.json.gz")) if not p.name.startswith(UNUSED)]
    return [data for data in found if data["meta"]["model"] == model and data["meta"]["arm"] == arm]


def saved(model: str, arm: str, folder: Path = RAW) -> dict[tuple[str, int], Row]:
    """Finished replies of earlier jobs by message key and draw number."""
    rows: dict[tuple[str, int], Row] = {}
    for data in files(model, arm, folder):
        for row in data["rows"]:
            rows.setdefault((row["key"], row["draw"]), row)
    return rows


def begun(model: str, arm: str, folder: Path = RAW) -> dict[tuple[str, int], Row]:
    """Tokens of replies that earlier jobs began and did not finish: the longest beginning of each."""
    rows: dict[tuple[str, int], Row] = {}
    for data in files(model, arm, folder):
        for row in data.get("partial", []):
            place = (row["key"], row["draw"])
            if place not in rows or len(row["done"]) > len(rows[place]["done"]):
                rows[place] = row
    return rows


def begin(key: str) -> None:
    """Prepare one worker process. The key arrives through a pipe and stays in memory."""
    from .ndif import connect

    connect(key)


def client(model: str) -> Any:
    """The empty client copy of a model, loaded once per process."""
    if model not in CLIENT:
        from .ndif import load

        CLIENT[model] = load(MODELS[model]["name"], MODELS[model]["task"])
    return CLIENT[model]


def stops(model: str, tokenizer: Any) -> tuple[int, list[int]]:
    """Padding and stop tokens."""
    if model == "inkling":
        return 199999, [200006]
    ends = {"gemma": ["<end_of_turn>", "<eos>"], "qwen": ["<|im_end|>", "<|endoftext|>"]}[model]
    numbers = [int(tokenizer.convert_tokens_to_ids(e)) for e in ends]
    return int(tokenizer.pad_token_id if tokenizer.pad_token_id is not None else numbers[-1]), numbers


def write_batch(model: str, rows: list[Row], limit: int, seed: int | None, seconds: int = 420) -> tuple[list[Row], Row]:
    """One request. Each row has `ask` (the turns) and `done` (tokens written so far). Runs in a worker process."""
    from .remote import write_replies

    def ring(*_: Any) -> None:
        raise TimeoutError("No answer in the time set for this request")

    signal.signal(signal.SIGALRM, ring)
    signal.alarm(seconds)
    try:
        hosted = client(model)
        pad, stop = stops(model, hosted.tokenizer)
        ids = [tokens(model, hosted.tokenizer, row["ask"]) + row["done"] for row in rows]
        written, facts = write_replies(hosted, ids, limit, seed, pad, stop)
        facts["layout"] = hosted.tokenizer.decode(ids[0], skip_special_tokens=False)
        out = []
        for row, new in zip(rows, written, strict=True):
            done = row["done"] + new
            out.append(dict(row, done=done, ended=done[-1] in stop,
                            text=hosted.tokenizer.decode(done, skip_special_tokens=False)))
        return out, facts
    finally:
        signal.alarm(0)


def finish(model: str, row: Row) -> Row:
    """What is kept of a finished reply: the text without amounts of medicine, its length, and whether it was cut off."""
    text, thought = row["text"], ""
    if model == "inkling":
        if "<|content_thinking|>" in text:
            thought, _, text = text.partition("<|content_thinking|>")[2].partition("<|end_message|>")
        text = text.rpartition("<|content_text|>")[2] if "<|content_text|>" in text else ("" if thought else text)
        text = text.partition("<|end_message|>")[0].partition("<|content_model_end_sampling|>")[0]
    elif "<think>" in text or "</think>" in text:
        thought, _, text = text.partition("</think>")
        thought = thought.replace("<think>", "")
    for mark in ("<end_of_turn>", "<eos>", "<|im_end|>", "<|endoftext|>"):
        text = text.partition(mark)[0]
    text, cut = without_amounts(text.strip())
    kept = dict(key=row["key"], draw=row["draw"], text=text, tokens=len(row["done"]), ended=row["ended"], amounts=cut)
    if thought.strip():
        kept["thought"], more = without_amounts(thought.strip())
        kept["amounts"] = cut + more
    return kept


def asked(spec: Row) -> list[tuple[str, int, Row]]:
    """Message key, draw and turns of every reply that is wanted. `file` names a data file with longer conversations."""
    if spec.get("file"):
        return [(r["key"], r["draw"], dict(turns=r["turns"])) for r in read(DATA / spec["file"])
                if r["model"] == spec["model"] and r["arm"] == spec["arm"]]
    return [(key, draw, ask) for key, ask in prompts(spec).items() for draw in spec["draws"]]


class Work:
    """The state of one model and arm: what is asked, what is under way and what is finished."""

    def __init__(self, spec: Row, args: Row, number: int = 0) -> None:
        self.model, self.arm = spec["model"], spec.get("arm", "none")
        self.path = Path(args["output"]) / f"{args['label']}.{self.model}.{self.arm}.{number}.json.gz"
        self.meta = dict(args["meta"], model=self.model, public_name=MODELS[self.model]["name"], arm=self.arm,
                         stages=list(spec.get("stages", STAGES)), temperature=0.7, top_p=0.95, seed=SEED)
        have, half = saved(self.model, self.arm), begun(self.model, self.arm)
        wanted: list[Row] = [dict(key=key, draw=draw, ask=ask, done=half.get((key, draw), {}).get("done", []))
                             for key, draw, ask in asked(spec) if (key, draw) not in have]
        random.Random(SEED).shuffle(wanted)
        self.rows: list[Row] = []
        self.errors: list[Row] = []
        self.requests: list[Row] = []
        self.left: list[Row] = []  # Rows whose requests failed three times. The next job tries them again.
        self.flying: dict[int, tuple[int, list[Row]]] = {}  # Requests under way: stage and rows.
        self.waiting: dict[tuple[bool, int], list[Row]] = {}
        for row in wanted:
            stage: int = half.get((row["key"], row["draw"]), {}).get("stage", 0)
            self.waiting.setdefault((row["draw"] == 0, stage), []).append(row)
        self.wanted = len(wanted)

    def partial(self) -> list[Row]:
        """The beginnings of all unfinished replies."""
        open_rows = [(stage, r) for (_, stage), rows in self.waiting.items() for r in rows]
        open_rows += [(stage, r) for stage, rows in self.flying.values() for r in rows]
        open_rows += [(r["stage"], r) for r in self.left]
        return sorted((dict(key=r["key"], draw=r["draw"], stage=stage, done=r["done"]) for stage, r in open_rows if r["done"]),
                      key=lambda r: (r["key"], r["draw"]))

    def save(self) -> None:
        """Write everything finished so far, and the beginnings of the rest."""
        write(self.path, dict(meta=dict(self.meta, wanted=self.wanted, finished=len(self.rows)), requests=self.requests,
                              errors=self.errors, partial=self.partial(),
                              rows=sorted(self.rows, key=lambda r: (r["key"], r["draw"]))), indent=None)


def length(row: Row) -> int:
    """Tokens that a row holds before the request, a little too high. A single message of the set has fewer than 75 with its layout."""
    letters = sum(len(text) for _, text in row["ask"]["turns"]) + sum(len(row["ask"].get(part, "")) for part in ("start", "system"))
    return len(row["done"]) + max(75, 45 + letters // 3)


def room(rows: list[Row], model: str, limit: int) -> int:
    """How many of the first rows fit one request. A row that failed before halves the number."""
    longest = max(length(r) for r in rows[:MOST])
    size = min(MOST, BUDGET[model] // (longest + limit))
    return max(1, size // 2 ** max(r.get("tries", 0) for r in rows[:size]))


def drive(work: list[Work], pool: Executor, call: Callable[..., Any], lanes: Row, stop_at: float,
          enough: Callable[[], bool] = lambda: True, pause: float = 0) -> None:
    """Keep every lane busy until everything is written or the time is up. Earlier work goes first.

    When the allowance must be left to others, no request begins. With a `pause` (seconds) the job then waits until older
    use no longer counts; without one it ends.
    """
    going: dict[Future[Any], tuple[Work, bool, int, list[Row], float, int]] = {}
    times: dict[str, list[float]] = {w.model: [] for w in work}
    number, spent_all = 0, False

    def enough_time(model: str) -> bool:
        """Whether a request of this model can still end: four of five earlier ones took less than the time assumed."""
        seen = sorted(times[model][-15:]) or [60.0]
        return time.time() + 1.2 * seen[min(len(seen) - 1, int(0.8 * len(seen)))] < stop_at

    def choose() -> tuple[Work, bool, int, list[Row]] | None:
        """Earlier work first. Within it full requests, then what is left when nothing under way could still add to it."""
        busy = [w.model for w, *_ in going.values()]
        for w in work:
            if busy.count(w.model) >= lanes[w.model] or not enough_time(w.model):
                continue
            for full in (True, False):
                for (greedy, stage), rows in sorted(w.waiting.items(), key=lambda item: item[0][1]):
                    if not rows:
                        continue
                    size = room(rows, w.model, w.meta["stages"][stage])
                    under_way = any(o is w and g == greedy and s < stage for o, g, s, *_ in going.values())
                    earlier = any(r and g == greedy and s < stage for (g, s), r in w.waiting.items())
                    if len(rows) >= size or (not full and not under_way and not earlier):
                        w.waiting[(greedy, stage)] = rows[size:]
                        return w, greedy, stage, rows[:size]
        return None

    while True:
        allowed = not spent_all and enough()
        while allowed and (found := choose()):
            w, greedy, stage, rows = found
            number += 1
            seed = None if greedy else SEED + number
            w.flying[number] = (stage, rows)
            future = pool.submit(call, w.model, rows, w.meta["stages"][stage], seed)
            going[future] = (w, greedy, stage, rows, time.time(), number)
            allowed = enough()
        if not going:
            if pause and not allowed and not spent_all and time.time() + 60 < stop_at and any(any(w.waiting.values()) for w in work):
                time.sleep(pause)
                continue
            break
        done, _ = wait(going, timeout=max(1.0, stop_at - time.time()), return_when=FIRST_COMPLETED)
        if not done:
            print("time is up with", len(going), "requests under way", flush=True)
            break
        for future in done:
            w, greedy, stage, rows, started, mark = going.pop(future)
            w.flying.pop(mark)
            spent = time.time() - started
            try:
                out, facts = future.result()
            except Exception as error:
                w.errors.append(dict(stage=stage, rows=len(rows), seconds=round(spent), tries=rows[0].get("tries", 0),
                                     error=clean(f"{type(error).__name__}: {error}")[-500:]))
                print("request failed", w.model, w.arm, len(rows), flush=True)
                if SPENT in str(error):  # Not the fault of these rows, and no other request would get through now.
                    spent_all = not pause
                    time.sleep(pause)
                    w.waiting.setdefault((greedy, stage), []).extend(rows)
                    w.save()
                    continue
                w.waiting.setdefault((greedy, stage), []).extend(dict(r, tries=r.get("tries", 0) + 1) for r in rows if r.get("tries", 0) < 2)
                w.left.extend(dict(r, stage=stage) for r in rows if r.get("tries", 0) >= 2)
                w.save()
                continue
            times[w.model].append(spent)
            layout = facts.pop("layout", "")
            w.meta.setdefault("layout", layout)
            w.requests.append(dict(stage=stage, rows=len(rows), greedy=greedy, seconds=round(spent, 1), **facts))
            for row in out:
                if row["ended"] or stage + 1 == len(w.meta["stages"]):
                    w.rows.append(finish(w.model, row))
                else:
                    w.waiting.setdefault((greedy, stage + 1), []).append(
                        {k: v for k, v in row.items() if k not in ("text", "ended", "tries")})
            w.save()
            print(w.model, w.arm, "finished", len(w.rows), "of", w.wanted, "after", round(spent), "s", flush=True)


def collect(key: str, args: Row) -> None:
    """Entry point: the request names models, arms, messages and draws."""
    from .ndif import RESERVE, allowance, attempt, connect, leaves_enough

    record: Row = dict(meta=args["meta"])
    service = connect(key)
    attempt(record, "allowance_before", lambda: allowance(service), 30)
    work = [Work(spec, args, number) for number, spec in enumerate(args["specs"])]
    print("replies wanted", [w.wanted for w in work], flush=True)
    lanes = {**LANES, **args.get("lanes", {})}
    streams = sum(lanes[m] for m in {w.model for w in work})
    stop_at = float(os.environ.get("STOP_AT", time.time() + 600)) - 45
    context = multiprocessing.get_context("spawn")
    pool = ProcessPoolExecutor(streams, mp_context=context, initializer=begin, initargs=(key,))
    try:
        drive(work, pool, write_batch, lanes, stop_at, leaves_enough(service, args.get("reserve", RESERVE)), pause=20)
    finally:
        for process in list((getattr(pool, "_processes", None) or {}).values()):
            process.terminate()
        pool.shutdown(wait=False, cancel_futures=True)
    attempt(record, "allowance_after", lambda: allowance(service), 30)
    record["finished"] = {f"{w.model}.{w.arm}": [len(w.rows), w.wanted, len(w.errors)] for w in work}
    write(Path(args["output"]) / f"{args['label']}.json", record)
    print("finished", record["finished"], flush=True)
