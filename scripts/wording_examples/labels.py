"""Look up public feature descriptions and top activating texts in Neuronpedia's data export.

    python -m scripts.wording_examples.labels wanted.json labels.json

``wanted.json`` maps a label set (``5-gemmascope-res-16k`` or ``20-gemmascope-transcoder-16k``)
to a list of feature numbers. No key is needed. Files are read one at a time and not kept.
"""

from __future__ import annotations

import gzip
import http.client
import io
import json
import re
import sys
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import Row, read, write

STORE = "https://neuronpedia-datasets.s3.us-east-1.amazonaws.com"
BASE = f"{STORE}/v1/gemma-2-2b"
PAGE = "https://www.neuronpedia.org/gemma-2-2b"
SIZE = 16384  # Features in each of these sets.
TEXTS, BEFORE, AFTER = 8, 14, 6


def lines(address: str) -> list[Row]:
    for attempt in range(4):
        try:
            with urllib.request.urlopen(address, timeout=60) as answer:
                raw = answer.read()
            if raw[:2] == b"\x1f\x8b":  # A few files in the export are not compressed.
                raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
            return [json.loads(line) for line in raw.decode("utf-8").split("\n") if line.strip()]
        except (OSError, http.client.HTTPException):  # a read that stops early is not an OSError
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise AssertionError


def excerpt(row: Row) -> Row:
    """The words around the strongest token, which is put in double brackets."""
    tokens = row["tokens"] if isinstance(row["tokens"], list) else json.loads(row["tokens"])
    peak = int(row["maxValueTokenIndex"])
    word = [t.replace("▁", " ").replace("\n", " ") for t in tokens]
    word[peak] = f" [[{word[peak].strip()}]]"
    return dict(value=round(float(row["maxValue"]), 2), text="".join(word[max(0, peak - BEFORE):peak + AFTER]).strip())


def batches(name: str, kind: str) -> dict[int, str]:
    """The numbered files of one set, as the store lists them. Sets differ in how many files they are cut into."""
    with urllib.request.urlopen(f"{STORE}/?list-type=2&max-keys=1000&prefix=v1/gemma-2-2b/{name}/{kind}/batch-", timeout=60) as answer:
        keys = re.findall(r"<Key>([^<]*/batch-(\d+)\.jsonl(?:\.gz)?)</Key>", answer.read().decode())
    if not keys:
        raise ValueError(f"No {kind} files for {name}")
    return {int(number): f"{STORE}/{key}" for key, number in keys}


def files(name: str, wanted: list[int]) -> tuple[list[str], list[str]]:
    """The files that hold these features. All description files are read, because some sets are not sorted."""
    described, shown = batches(name, "explanations"), batches(name, "activations")
    size = SIZE // (max(shown) + 1)
    return list(described.values()), [shown[i] for i in sorted({f // size for f in wanted})]


def gather(name: str, wanted: list[int]) -> dict[str, Row]:
    keep = set(wanted)
    described, shown = files(name, wanted)
    texts: dict[int, list[str]] = defaultdict(list)
    peaks: dict[int, list[Row]] = defaultdict(list)
    for address in described:
        for row in lines(address):
            if int(row["index"]) in keep:
                texts[int(row["index"])].append(row["description"])
    for address in shown:
        for row in lines(address):
            if int(row["index"]) in keep:
                peaks[int(row["index"])].append(excerpt(row))
    found = {}
    for f in sorted(keep):
        best: dict[str, Row] = {}
        for item in sorted(peaks[f], key=lambda x: -x["value"]):
            best.setdefault(item["text"], item)
        found[f"{name}/{f}"] = dict(link=f"{PAGE}/{name}/{f}", descriptions=list(dict.fromkeys(texts[f])), texts=list(best.values())[:TEXTS])
    return found


def main(source: Path, target: Path) -> None:
    wanted = {k: sorted(set(v)) for k, v in read(source).items()}
    known = read(target)["features"] if target.exists() else {}
    todo = {k: [f for f in v if f"{k}/{f}" not in known] for k, v in wanted.items()}
    with ThreadPoolExecutor(4) as pool:
        for part in pool.map(lambda kv: gather(*kv), [kv for kv in todo.items() if kv[1]]):
            known.update(part)
            write(target, dict(source="Neuronpedia public data export", base=BASE, features=known))
    print(len(known), "features;", sum(not v["descriptions"] for v in known.values()), "without a description;",
          sum(not v["texts"] for v in known.values()), "without texts")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
