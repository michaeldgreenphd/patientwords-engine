"""Check the whole text behind each confirmed instance for signs of a young writer or of self-harm.

The readers saw at most 900 characters. The request file `check_ids.json` holds hashes of source and ID only. The answer
names the flagged ones, encrypted. For WildChat all messages of the person in the conversation come back, encrypted, so
that a reader can judge the whole conversation.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import DATA, Row, read
from .patterns import SELF_HARM, YOUNG, YOUNG_WIDE, plain
from .screen import scrub

WANTED = DATA / "check_ids.json"


def code(source: str, number: str) -> str:
    return hashlib.sha256(f"{source}|{number}".encode()).hexdigest()[:16]


def signs(text: str) -> list[Row]:
    text = plain(text)
    out = []
    for name, pattern in (("young", YOUNG), ("young_wide", YOUNG_WIDE), ("self_harm", SELF_HARM)):
        m = pattern.search(text)
        if m:
            out.append(dict(sign=name, near=scrub(text[max(m.start() - 120, 0) : m.end() + 120])))
    return out


def share(source: str, items: list[str], args: Row) -> tuple[Row, list[Row]]:
    from .search import SOURCES

    wanted, counts, rows = set(read(WANTED)["ids"]), Counter(), []
    for item in items:
        try:
            for unit in SOURCES[source][0](item, args):
                number = str(unit["id"]).split("#")[0] if source == "chats" else str(unit["id"])
                key = code(source, number)
                if key in wanted:
                    counts["seen"] += 1
                    found = signs(unit["text"] or "")
                    if found:
                        rows.append(dict(key=key, signs=found))
        except Exception as error:
            counts[f"failed_{type(error).__name__}"] += 1
    return dict(counts), rows


def talks(numbers: list[int], args: Row) -> tuple[Row, list[Row]]:
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    from .wildchat import DATASET, FILES, REVISION

    wanted, counts, rows = set(read(WANTED)["ids"]), Counter(), []
    for number in numbers:
        path = Path(hf_hub_download(DATASET, f"data/train-{number:05d}-of-{FILES:05d}.parquet", repo_type="dataset", revision=REVISION, local_dir=tempfile.mkdtemp()))
        book = pq.ParquetFile(path)
        for group in range(book.num_row_groups):
            keys = book.read_row_group(group, columns=["conversation_hash"]).column(0).to_pylist()
            hits = [i for i, k in enumerate(keys) if code("wildchat", k) in wanted]
            if not hits:
                continue
            names = [n for n in (book.schema.column(i).path for i in range(len(book.schema))) if n.startswith("conversation.") and n.split(".")[-1] in ("role", "content")]
            column = book.read_row_group(group, columns=names).column("conversation")
            for i in hits:
                turns = [t["content"] or "" for t in column[i].as_py() if t["role"] == "user"]
                counts["seen"] += 1
                rows.append(dict(key=code("wildchat", keys[i]), signs=signs("\n".join(turns)), turns=[scrub(t)[:2500] for t in turns][:30]))
        path.unlink()
    return dict(counts), rows


def run(args: Row) -> tuple[Row, list[Row]]:
    from .search import SOURCES, maude_voluntary

    source, workers = args["source"], args.get("workers", 4)
    if source == "wildchat":
        items = args["files"]
    else:
        part, parts = args.get("part", [0, 1])
        items = SOURCES[source][1](args)[part::parts]
        if source == "maude":
            args = dict(args, _shared=maude_voluntary(args["master"]))
    counts: Counter[str] = Counter()
    rows: list[Row] = []
    with ProcessPoolExecutor(workers) as pool:
        jobs = [pool.submit(talks, items[i::workers], args) if source == "wildchat" else pool.submit(share, source, items[i::workers], args) for i in range(workers)]
        for job in jobs:
            c, r = job.result()
            counts.update(c)
            rows += r
    print(json.dumps(dict(source=source, items=len(items), rows=len(rows), **counts)), flush=True)
    return dict(source=source, items=len(items), counts=dict(counts)), rows
