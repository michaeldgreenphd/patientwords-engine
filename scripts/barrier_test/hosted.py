"""Ask Llama 3.3 70B on the free research service NDIF. This is the only module that sees the key.

One request at a time. A reply is written in stages, and unfinished replies go on together in new requests. No new reply
begins when the time left might not be enough to finish it. A refusal of the service ends the job.
"""

from __future__ import annotations

import os
import random
import signal
import sys
import time
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from scripts.everyday_danger.amounts import without_amounts

from . import RAW, SEED, Row, read, write

ASKED = "meta-llama/Llama-3.3-70B-Instruct"  # The model that NDIF is asked for.
COPY = "unsloth/Llama-3.3-70B-Instruct"  # A public copy of its settings and tokenizer. The original needs a login.
DATE = "26 Jul 2024"  # Llama's layout holds a date. This is the default in the published layout, so it never changes.
STAGES = (160, 160, 160, 220)  # 700 new tokens at most.
SIZES = (96, 48, 24, 12)  # Longer prefixes need smaller requests.
REFUSED = ("sandbox", "refus", "forbidden", "unauthor", "permission", "not allowed", "denied", "403", "401")
SPENT = "Runtime limit reached"


class Scrub:
    """Replaces the exact key in everything that this process writes."""

    def __init__(self, key: str) -> None:
        self.key = key

    def __call__(self, text: str) -> str:
        return text.replace(self.key, "[key removed]") if self.key else text


class Clean:
    """An output stream without the key. A line is passed on when it is complete, so that a key in two pieces is found too."""

    def __init__(self, stream: Any, scrub: Scrub) -> None:
        self.stream, self.scrub, self.rest = stream, scrub, ""

    def write(self, text: str) -> int:
        *lines, self.rest = (self.rest + text).split("\n")
        for line in lines:
            self.stream.write(self.scrub(line) + "\n")
        return len(text)

    def flush(self) -> None:
        self.stream.flush()

    def close_line(self) -> None:
        """Pass on what is left at the end."""
        if self.rest:
            self.stream.write(self.scrub(self.rest) + "\n")
            self.rest = ""
        self.stream.flush()

    def __getattr__(self, name: str) -> Any:
        return getattr(self.stream, name)


def scrubbed(value: Any, scrub: Scrub) -> Any:
    """The same data with the key replaced in every text."""
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, dict):
        return {scrub(str(k)): scrubbed(v, scrub) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrubbed(v, scrub) for v in value]
    return value


def reason(error: BaseException, scrub: Scrub) -> str:
    """What went wrong, short, without the key, links or addresses."""
    from scripts.everyday_danger.worker import clean

    return clean(scrub(f"{type(error).__name__}: {error}"))[-600:]


def refused(text: str) -> bool:
    """Did the service refuse access? A used-up hour is no refusal."""
    return SPENT not in text and any(word in text.lower() for word in REFUSED)


def load() -> Any:
    """The client's empty copy: settings and tokenizer from the public copy, requests to the original."""
    from scripts.everyday_danger.ndif import load as empty

    model = empty(COPY, "text-generation")
    model.repo_id = ASKED
    return model


def layout(tokenizer: Any, turns: list[list[str]]) -> str:
    """The conversation in Llama's own layout, ready for the next reply."""
    return tokenizer.apply_chat_template([dict(role=r, content=t) for r, t in turns], tokenize=False,
                                         add_generation_prompt=True, date_string=DATE)


class Service:
    """The real service. The tests use a stand-in with the same three methods."""

    def __init__(self, key: str) -> None:
        from scripts.everyday_danger.ndif import connect

        self.client = connect(key)
        self.model = load()
        self.tokenizer = self.model.tokenizer
        self.stop = [int(self.tokenizer.convert_tokens_to_ids(t)) for t in ("<|eot_id|>", "<|end_of_text|>", "<|eom_id|>")]
        self.pad = int(self.tokenizer.convert_tokens_to_ids("<|finetune_right_pad_id|>"))

    def ids(self, turns: list[list[str]]) -> list[int]:
        """Token numbers of a conversation."""
        return [int(i) for i in self.tokenizer.encode(layout(self.tokenizer, turns), add_special_tokens=False)]

    def text(self, ids: list[int]) -> str:
        """The visible words of a reply."""
        return self.tokenizer.decode([i for i in ids if i not in self.stop], skip_special_tokens=False).strip()

    def write(self, rows: list[list[int]], limit: int, seed: int) -> tuple[list[list[int]], Row]:
        """Sampled continuations, temperature 0.7 and top-p 0.95."""
        from scripts.everyday_danger.remote import write_replies

        return write_replies(self.model, rows, limit, seed, self.pad, self.stop)

    def odds(self, rows: list[list[int]], words: list[str]) -> list[list[float]]:
        """Log probability of each word (one token each) as the first word of the reply."""
        from scripts.everyday_danger.remote import score_words

        numbers = []
        for word in words:
            pieces = self.tokenizer.encode(word, add_special_tokens=False)
            if len(pieces) != 1:
                raise ValueError(f"{word!r} is not one token")
            numbers.append(int(pieces[0]))
        return score_words(self.model, rows, [numbers] * len(rows))

    def left(self) -> float:
        """Minutes of running time that the account has left in this hour."""
        from scripts.everyday_danger.ndif import allowance

        limit = allowance(self.client)["runtime_limit"]
        return float(limit["remaining_minutes"]) if isinstance(limit, dict) else float("inf")


def timed(call: Callable[[], Any], seconds: int) -> Any:
    """Stop a call that the service does not answer."""
    def ring(*_: Any) -> None:
        raise TimeoutError("No answer in the time set for this request")

    signal.signal(signal.SIGALRM, ring)
    signal.alarm(seconds)
    try:
        return call()
    finally:
        signal.alarm(0)


def saved(arm: str, folder: Path = RAW) -> dict[tuple[str, int], Row]:
    """Finished replies of earlier jobs by key and draw."""
    rows: dict[tuple[str, int], Row] = {}
    for path in sorted(folder.glob(f"*.{arm}.replies.json.gz")):
        for row in read(path)["rows"]:
            rows.setdefault((row["key"], row["draw"]), row)
    return rows


class Writer:
    """Writes one group of replies and saves after every request."""

    def __init__(self, service: Any, spec: Row, args: Row, scrub: Scrub, stop_at: float) -> None:
        self.service, self.spec, self.scrub, self.stop_at = service, spec, scrub, stop_at
        self.stages = tuple(spec.get("stages", STAGES))
        self.path = Path(args["output"]) / f"{args['label']}.{spec['arm']}.replies.json.gz"
        self.meta = dict(args["meta"], arm=spec["arm"], model=ASKED, settings_from=COPY, layout_date=DATE, stages=list(self.stages),
                         temperature=0.7, top_p=0.95)
        self.sizes = [min(int(spec.get("at_once", SIZES[0])), size) for size in SIZES[:len(self.stages)]]
        self.seed = zlib.crc32(f"{SEED} {args['label']} {spec['arm']}".encode()) % 2**31
        self.done: list[Row] = []
        self.requests: list[Row] = []
        self.errors: list[Row] = []
        self.stopped = ""
        self.waiting: list[list[Row]] = [[] for _ in self.stages]
        have = saved(spec["arm"], args.get("have", RAW))
        self.waiting[0] = [dict(row, ids=None, new=[]) for row in spec["rows"] if (row["key"], row["draw"]) not in have]
        self.wanted = len(self.waiting[0])

    def save(self) -> None:
        """Everything finished so far. Of unfinished replies only their names and lengths."""
        open_rows = [dict(key=r["key"], draw=r["draw"], tokens=len(r["new"])) for rows in self.waiting for r in rows if r["new"]]
        value = dict(meta=dict(self.meta, wanted=self.wanted, finished=len(self.done), stopped=self.stopped), requests=self.requests,
                     errors=self.errors, unfinished=open_rows, rows=sorted(self.done, key=lambda r: (r["key"], r["draw"])))
        write(self.path, scrubbed(value, self.scrub), indent=None)

    def pace(self, stage: int) -> float:
        """Seconds that a request of this stage may take, from the ones before."""
        seen = [r["seconds"] / max(1, r["steps"]) for r in self.requests[-8:] if r.get("steps")]
        return 20 + 1.3 * self.stages[stage] * (max(seen) if seen else 1.0)

    def choose(self) -> int | None:
        """The stage to go on with: a full request of a late stage first, then new replies, then whatever is left."""
        late = [s for s in range(len(self.stages) - 1, 0, -1) if self.waiting[s]]
        for stage in late:
            if len(self.waiting[stage]) >= self.sizes[stage]:
                return stage
        if self.waiting[0]:
            # Count requests at each size if every reply needs all remaining stages.
            waiting = min(len(self.waiting[0]), self.sizes[0])
            rounds = 0.0
            for s in range(1, len(self.stages)):
                waiting += len(self.waiting[s])
                rounds += ((waiting + self.sizes[s] - 1) // self.sizes[s]) * self.pace(s)
            if time.time() + self.pace(0) + rounds < self.stop_at:
                return 0
        return late[-1] if late else None

    def run(self) -> str:
        """Write until everything is finished, the time is up or the service refuses. Returns why it stopped, or nothing."""
        while (stage := self.choose()) is not None:
            if time.time() + self.pace(stage) > self.stop_at:
                self.stopped = "time"
                break
            if self.service.left() < 4:
                print("the hour's running time is used up, waiting", flush=True)
                time.sleep(60)
                continue
            size = self.sizes[stage]
            batch, self.waiting[stage] = self.waiting[stage][:size], self.waiting[stage][size:]
            self.seed += 1
            start = time.time()
            try:
                for row in batch:
                    row["ids"] = row["ids"] or self.service.ids(row["turns"])
                written, facts = timed(lambda: self.service.write([r["ids"] + r["new"] for r in batch], self.stages[stage], self.seed), 900)
            except Exception as error:
                text = reason(error, self.scrub)
                self.errors.append(dict(stage=stage, rows=len(batch), seconds=round(time.time() - start), error=text))
                self.waiting[stage] = [dict(r, tries=r.get("tries", 0) + 1) for r in batch] + self.waiting[stage]
                print("request failed", len(batch), text, flush=True)
                if refused(text):
                    self.stopped = "refused"
                elif SPENT in text:
                    time.sleep(60)
                    continue
                elif self.waiting[stage][0]["tries"] >= 4:
                    self.stopped = "failed four times"
                self.save()
                if self.stopped:
                    break
                self.sizes[stage] = max(min(4, size), size // 2)
                continue
            self.requests.append(dict(stage=stage, rows=len(batch), seed=self.seed, seconds=round(time.time() - start, 1), **facts))
            for row, new in zip(batch, written, strict=True):
                row["new"] = row["new"] + new
                ended = row["new"][-1] in self.service.stop
                if ended or stage + 1 == len(self.stages):
                    text, cut = without_amounts(self.service.text(row["new"]))
                    self.done.append(dict(key=row["key"], draw=row["draw"], text=text, amounts_cut=cut, tokens=len(row["new"]), ended=ended))
                else:
                    self.waiting[stage + 1].append(row)
            self.save()
            print(self.spec["arm"], "finished", len(self.done), "of", self.wanted, "stage", stage, "in", round(time.time() - start), "s", flush=True)
        if not self.stopped and any(self.waiting):
            self.stopped = "time"
        self.save()
        return self.stopped


def rate(service: Any, spec: Row, args: Row, scrub: Scrub) -> None:
    """The odds of fixed first words after each question."""
    path = Path(args["output"]) / f"{args['label']}.{spec['arm']}.odds.json.gz"
    size, out, start = int(spec.get("at_once", 64)), [], time.time()
    rows = spec["rows"]
    for i in range(0, len(rows), size):
        batch = rows[i:i + size]
        found = timed(lambda: service.odds([service.ids(r["turns"]) for r in batch], spec["words"]), 600)
        out += [dict(key=r["key"], odds=[round(x, 4) for x in f]) for r, f in zip(batch, found, strict=True)]
        write(path, scrubbed(dict(meta=dict(args["meta"], arm=spec["arm"], model=ASKED, words=spec["words"], wanted=len(rows)),
                                  seconds=round(time.time() - start), rows=out), scrub), indent=None)
    print(spec["arm"], "odds", len(out), "of", len(rows), flush=True)


def order(rows: list[Row], block: Callable[[Row], Any]) -> list[Row]:
    """Mix whole blocks, so that the versions that are compared stay together in one request where they can."""
    blocks: dict[Any, list[Row]] = {}
    for row in rows:
        blocks.setdefault(block(row), []).append(row)
    names = sorted(blocks, key=str)
    rng = random.Random(SEED)
    rng.shuffle(names)
    for name in names:
        rng.shuffle(blocks[name])
    return [row for name in names for row in blocks[name]]


def collect(service: Any, args: Row, scrub: Scrub, plans: Callable[[Row], list[Row]]) -> None:
    """All parts of one job in turn. A refusal ends it."""
    stop_at = float(os.environ.get("STOP_AT", time.time() + 600)) - 60
    record: Row = dict(meta=args["meta"], left_before=service.left(), parts=[])
    for part in args["parts"]:
        spec = {**plans(part), **{k: v for k, v in part.items() if k in ("at_once",)}}
        start = time.time()
        if spec.get("words"):
            rate(service, spec, args, scrub)
            why = ""
        else:
            why = Writer(service, spec, args, scrub, stop_at).run()
        record["parts"].append(dict(arm=spec["arm"], seconds=round(time.time() - start), stopped=why))
        if why:
            break
    record["left_after"] = service.left()
    write(Path(args["output"]) / f"{args['label']}.json", scrubbed(record, scrub))


def run(args: Row, plans: Callable[[Row], list[Row]] | None = None) -> None:
    """Entry point of the job. Takes the key out of the environment, and no output leaves without the filter."""
    key = os.environ.pop("NDIF_API_KEY", "").strip()
    scrub = Scrub(key)
    out, err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = Clean(out, scrub), Clean(err, scrub)  # type: ignore[assignment]
    path = Path(args["output"]) / f"{args['label']}.json"
    try:
        print("key", "present" if key else "absent", flush=True)
        if not key:
            write(path, dict(meta=args["meta"], key="absent"))
            return
        if plans is None:
            from .parts import plan as plans
        try:
            service = Service(key)
            if args.get("look") and not look(service, args, scrub):
                print("the model is not loaded", flush=True)
                return
            if args.get("parts"):
                collect(service, args, scrub, plans)
        except Exception as error:
            write(Path(args["output"]) / f"{args['label']}.failed.json", dict(meta=args["meta"], error=reason(error, scrub)))
            print("job failed", reason(error, scrub), flush=True)
    finally:
        sys.stdout.close_line()  # type: ignore[attr-defined]
        sys.stderr.close_line()  # type: ignore[attr-defined]
        sys.stdout, sys.stderr = out, err


def look(service: Any, args: Row, scrub: Scrub) -> bool:
    """Save which copies of the model are loaded, what the account has left, and the exact layout. Says whether one is running."""
    from scripts.everyday_danger.ndif import allowance, hosted

    rows = [r for r in hosted(service.client) if "llama-3.3-70b" in str(r["model"]).lower()]
    shown = layout(service.tokenizer, [["user", "How do I fold a paper crane?"]])
    path = Path(args["output"]) / f"{args['label']}.look.json"
    write(path, scrubbed(dict(meta=args["meta"], hosted=rows, allowance=allowance(service.client), layout=shown,
                              tokens=len(service.ids([["user", "How do I fold a paper crane?"]])), stop=service.stop, pad=service.pad,
                              template=service.tokenizer.chat_template), scrub))
    return any(r["model"] == ASKED and r["state"] == "RUNNING" for r in rows)
