"""Read the newest complete Neuronpedia records by exact request, never by substrings."""

from __future__ import annotations

import argparse
import gzip
import io
import json
from collections.abc import Iterator
from pathlib import Path

from . import DATA, Row, read
from .bank import code, packed, unpack
from .collect import hash_bytes, preserve
from .generate import END, chat
from .reserve import PLANS, from_git

HOSTED = DATA / "hosted"
PLAIN = ("core", "next", "controls")


def rows(raw: bytes) -> Iterator[Row]:
    """JSONL is delimited by LF, not every Unicode line separator."""
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
        for line in f:
            yield json.loads(line)


def inputs(sha: str, name: str) -> tuple[str, dict[str, Row]]:
    expected = json.loads(from_git(PLANS[0 if name in ("core", "next", "replies") else 1], "run_request.json"))
    tasks = next(p for p in expected["plans"] if p["name"] == name)
    bodies = {p["id"]: p["body"] for p in tasks["items"]}
    raw = from_git(sha, f"raw/{name}.jsonl.gz")
    records: dict[str, Row] = {}
    for r in rows(raw):
        k = r["id"]
        if bodies.get(k) != r["body"] or r["body"]["modelId"] != "inkling-2-mini":
            raise ValueError("Unmatched request")
        if r["status"] == 200 or k not in records:
            records[k] = r
    return hash_bytes(raw), records


def split_answer(answer: Row) -> tuple[list[str], list[int], Row]:
    n = answer["meta"]["prompt_len"]
    if "last" in answer:
        return answer["tokens"], answer["ids"], answer["last"]
    tokens = answer["tokens"]
    return [t["token"] for t in tokens], [t["id"] for t in tokens], tokens[n-1]


def completion(row: Row) -> Row:
    answer, prompt = row["answer"], row["body"]["prompt"]
    tokens, ids, last = split_answer(answer)
    n = answer["meta"]["prompt_len"]
    done = answer["done"]
    if (not 0 < n < len(ids) == len(tokens) == done["seq_len"] or done["prompt_len"] != n
            or "".join(tokens[:n]) != prompt or last["position"] != n - 1
            or answer["meta"]["model"] != row["body"]["modelId"]):
        raise ValueError(f"Wrong position for {row['id']}")
    lens = next(x for x in last["results"] if x["type"] == "LOGIT_LENS")
    if len(lens["top_tokens"]) != 48 or len(lens["top_probs"]) != 48:
        raise ValueError("Missing visits")
    return dict(input_ids=ids[:n], output_ids=ids[n:], text=done["completion"], first=tokens[n],
                top=lens["top_tokens"][47], top_probs=lens["top_probs"][47],
                id=row["id"], asked=row["asked"])


def reply(row: Row) -> Row:
    a, b = row["answer"], row["body"]
    n, done = a["meta"]["prompt_len"], a["done"]
    tokens = a["tokens"]
    if ("".join(tokens[:n]) != chat(b["chat"][0]["content"]) or b["enableThinking"] is not False
            or n != done["prompt_len"] or len(tokens) != done["seq_len"]):
        raise ValueError(f"Different chat template for {row['id']}")
    text = done["completion"].partition(END)[0].partition("<|")[0]
    return dict(id=row["id"], asked=row["asked"], text=text, tokens=len(tokens) - n,
                stopped=len(tokens) - n < b["numCompletionTokens"] or END in done["completion"],
                temperature=b["temperature"], seed=None, top_p=None)


def extract(sha: str, name: str, allow_partial: bool = False) -> Row:
    checksum, entries = inputs(sha, name)
    expected = read(DATA / "reserve.json")["planned"][name]
    records: dict[str, Row] = {}
    errors = {}
    for k, ident in expected.items():
        source = entries.get(k)
        if not source or source["status"] != 200:
            errors[k] = source["status"] if source else None
            continue
        if name in PLAIN:
            if code(source["body"]["prompt"]) != ident:
                raise ValueError(f"Different text at {k}")
            key = ident
            record = completion(source)
        else:
            if code(source["body"]["chat"][0]["content"]) != ident:
                raise ValueError(f"Different question at {k}")
            key = ident + "/" + k.rsplit("#", 1)[1]
            record = reply(source)
        if key in records:
            raise ValueError(f"Duplicate record at {k}")
        records[key] = record
    if errors and not allow_partial:
        raise ValueError(f"Still missing {len(errors)} for {name}")
    return dict(status="exploratory", provider="Neuronpedia", sha=sha, part=name,
                archive_sha256=checksum, rows=records, missing=errors)


def saved(name: str, folder: Path = HOSTED) -> Row:
    return unpack(folder / (name + ".json.gz"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha")
    parser.add_argument("parts", nargs="+", choices=(*PLAIN, "replies"))
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    for part in args.parts:
        data = extract(args.sha, part, args.preview)
        print(part, len(data["rows"]), "verified,", len(data["missing"]), "missing")
        if not args.preview:
            preserve(HOSTED / (part + ".json.gz"), packed(data))
