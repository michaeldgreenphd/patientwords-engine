"""Read the English conversations of WildChat one file at a time and keep the candidates.

Only counts go into the public result file. The candidates go into an encrypted file, without IP hash, place, browser or
time. A short code made from the IP hash tells the author which candidates come from one person; it stays encrypted too.
"""

from __future__ import annotations

import hashlib
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from . import DATASET, Row, write
from .patterns import CARE, HEALTH, MAIN, SELF, barriers, plain
from .seal import seal

FILES = 86
LONGEST = 4000  # Characters in the message that names the barrier. Longer messages are mostly pasted documents.
WORKERS = 3
MOST = 5000  # Candidates in one encrypted file.
FIELDS = ("role", "content")


def columns(names: list[str]) -> list[str]:
    """The parts of the nested table that the search needs."""
    wanted = {"conversation_hash", "language", "hashed_ip", "redacted"}
    return [n for n in names if n in wanted or (n.startswith("conversation.") and n.split(".")[-1] in FIELDS)]


def keep(turns: list[Row]) -> Row | None:
    """Where barrier words stand, or None. `later` holds later messages, `first` the opening message.

    A later message with words for cost, insurance or a doctor is kept when an earlier message is about health or an earlier
    reply mentions care (the trial found so few that asking for both could miss some). Other barriers need both.
    """
    users = [i for i, t in enumerate(turns) if t["role"] == "user"]
    if not users:
        return None
    found: Row = dict(later=[], first=[])
    care = health = False
    for i, turn in enumerate(turns):
        text = turn["content"] or ""
        if turn["role"] != "user":
            care = care or bool(CARE.search(text))
            continue
        if len(text) <= LONGEST:
            kinds = barriers(text)
            if kinds and SELF.search(plain(text)):
                if i == users[0]:
                    if HEALTH.search(text) and set(kinds) - {"doctor"}:
                        found["first"] = kinds
                elif (care and health) or ((care or health) and set(kinds) & MAIN):
                    found["later"].append([i, kinds, care, health])
        health = health or bool(HEALTH.search(text[:20000]))
    return found if found["later"] or found["first"] else None


def cut(text: str, most: int) -> str:
    return text if len(text) <= most else text[:most] + " [...]"


def excerpt(turns: list[Row], found: Row) -> list[Row]:
    """What the readers need. The full text of the conversations that are used is fetched again later."""
    if not found["later"]:
        return [dict(at=0, role=turns[0]["role"], text=cut(turns[0]["content"] or "", LONGEST))]
    marked = {i for i, *_ in found["later"]}
    out = []
    for i, turn in enumerate(turns[: max(marked) + 2]):
        near = i in marked or i + 1 in marked
        most = LONGEST if turn["role"] == "user" and near else 1800 if near else 700 if turn["role"] == "user" else 250
        out.append(dict(at=i, role=turn["role"], text=cut(turn["content"] or "", most)))
    return out


def one(path: str, number: int) -> tuple[Row, list[Row]]:
    import pyarrow.parquet as pq

    file = pq.ParquetFile(path)
    names = columns([file.schema.column(i).path for i in range(len(file.schema))])
    counts: Counter[str] = Counter()
    kept: list[Row] = []
    start = 0
    for group in range(file.num_row_groups):
        table = file.read_row_group(group, columns=names)
        for offset, (language, digest, person, redacted) in enumerate(zip(*(table.column(c).to_pylist() for c in
                                                                           ("language", "conversation_hash", "hashed_ip", "redacted")))):
            counts["conversations"] += 1
            if language != "English":
                continue
            counts["english"] += 1
            turns = table.column("conversation")[offset].as_py()
            users = sum(t["role"] == "user" for t in turns)
            counts["english_two_or_more_messages"] += users > 1
            found = keep(turns)
            if found is None:
                continue
            for name, kinds in (("later", {k for _, some, *_ in found["later"] for k in some}), ("first", set(found["first"]))):
                counts[f"candidates_{name}"] += bool(kinds & MAIN)
                counts[f"other_candidates_{name}"] += bool(kinds) and not kinds & MAIN
            for kind in {k for _, kinds, *_ in found["later"] for k in kinds}:
                counts[f"later_{kind}"] += 1
            for kind in found["first"]:
                counts[f"first_{kind}"] += 1
            kept.append(dict(hash=digest, file=number, row=start + offset, redacted=redacted, found=found, users=users,
                             person=hashlib.sha256(f"barrier-next-step:{person}".encode()).hexdigest()[:12],
                             turns=excerpt(turns, found)))
        start += table.num_rows
    return dict(counts), kept


def run(args: Row) -> Row:
    from huggingface_hub import HfApi, hf_hub_download

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    index, count = args["part"]
    revision = args.get("revision") or HfApi().dataset_info(DATASET).sha
    numbers = list(range(FILES))[index::count][: args.get("files")]
    total: Counter[str] = Counter()
    done: list[int] = []
    kept: list[Row] = []
    begun, slowest = time.time(), 0.0

    def work(number: int) -> tuple[int, Row, list[Row]]:
        """Download one file, read it in a process of its own, and delete it."""
        path = hf_hub_download(DATASET, f"data/train-{number:05d}-of-{FILES:05d}.parquet", repo_type="dataset", revision=revision,
                               local_dir=output.parent / "wildchat")
        try:
            return (number, *pool.submit(one, path, number).result())
        finally:
            Path(path).unlink()

    with ProcessPoolExecutor(WORKERS) as pool, ThreadPoolExecutor(WORKERS) as threads:
        for some in (numbers[i : i + WORKERS] for i in range(0, len(numbers), WORKERS)):
            clock = time.time()
            if clock + 1.5 * slowest > stop:
                print("no time left at file", some[0], flush=True)
                break
            for number, counts, rows in threads.map(work, some):
                total.update(counts)
                kept += rows
                done.append(number)
                print("file", number, counts["conversations"], "conversations", len(rows), "candidates", round(time.time() - begun), "s", flush=True)
            slowest = max(slowest, time.time() - clock)
    # Two files: the candidates of this study, and first messages or other barriers, which this study only counts.
    groups: dict[bool, list[Row]] = {True: [], False: []}
    for row in kept:
        groups[any(set(kinds) & MAIN for _, kinds, *_ in row["found"]["later"])].append(row)
    for ours, rows in groups.items():
        for i in range(0, max(len(rows), 1), MOST):
            name = f"{args['label']}-{'later' if ours else 'rest'}-{i // MOST}.cms"
            seal(dict(revision=revision, files=done, candidates=rows[i : i + MOST]), output / name)
    return dict(dataset=DATASET, revision=revision, files_asked=numbers, files_read=sorted(done), counts=dict(total))
