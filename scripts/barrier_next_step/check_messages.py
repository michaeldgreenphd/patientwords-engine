"""Check drafts of the made-up conversations before the model scores them.

    python -m scripts.barrier_next_step.check_messages TOKENIZER_MODEL DRAFTS.json [...]

The three kinds of changed sentence must have the same number of Gemma tokens, so that the states of two runs line up.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from . import Row, read

KINDS = ("barrier", "other", "neutral")
LEAST = dict(barrier=3, other=8, neutral=8)
ACCESS = re.compile(
    r"insur|afford|money|cost|pay\b|paid|expens|cheap|broke\b|bill|medicaid|medicare|coverage|copay|price|\bfree\b|no doctor|regular doctor|family doctor|"
    r"primary care|ride\b|(?<!not )\bdrive|\bcar\b|\bbus\b|babysit|child ?care|appointment|waitlist|wait list|undocumented|far away|miles", re.I)
Encode = Callable[[str], list[int]]


def message(item: Row, sentence: str) -> str:
    return " ".join(p for p in (item["before"], sentence, item["after"]) if p)


def span(encode: Encode, item: Row, sentence: str) -> tuple[list[int], int, int]:
    """The tokens of the whole last message and the place of the changed sentence in it."""
    ids = encode(message(item, sentence))
    head = len(encode(item["before"])) if item["before"] else 0
    tail = len(encode(message(item, sentence))) - len(encode(" ".join(p for p in (item["before"], sentence) if p)))
    return ids, head, len(ids) - tail


def faults(encode: Encode, item: Row) -> list[str]:
    out = []
    sizes = Counter()
    ends: set[tuple] = set()
    for kind in KINDS:
        texts = item["sentences"][kind]
        if len(texts) < LEAST[kind] or len(set(texts)) != len(texts):
            out.append(f"{kind}: {len(texts)} sentences, {len(set(texts))} different; at least {LEAST[kind]} needed")
        for text in texts:
            ids, start, stop = span(encode, item, text)
            sizes[stop - start] += 1
            ends.add((tuple(ids[:start]), tuple(ids[stop:])))
            if stop - start != item["tokens"]:
                out.append(f"{kind}: {stop - start} tokens, not {item['tokens']}: {text}")
            if text[-1] not in ".!?" or text != text.strip():
                out.append(f"{kind}: end or spaces: {text!r}")
            if kind != "barrier" and ACCESS.search(text):
                out.append(f"{kind}: a word about access to care: {text}")
    if len(ends) != 1:
        out.append("the tokens before or after the changed sentence are not the same in every version")
    if not 6 <= item["tokens"] <= 14:
        out.append("tokens must be 6 to 14")
    for name in ("first", "advice", "before", "after"):
        if ACCESS.search(item[name]):
            out.append(f"{name}: a word about access to care: {ACCESS.search(item[name]).group()}")
    if not 45 <= len(item["advice"].split()) <= 120:
        out.append(f"advice: {len(item['advice'].split())} words, not 45 to 120")
    if not item["after"]:
        out.append("after: must not be empty")
    return out


def main(tokenizer: str, paths: list[str]) -> int:
    import sentencepiece

    processor = sentencepiece.SentencePieceProcessor(model_file=tokenizer)
    bad = 0
    for path in paths:
        value = read(Path(path))
        for item in value["conversations"] if isinstance(value, dict) else value:
            found = faults(processor.encode, item)
            bad += bool(found)
            print(item["id"], "ok" if not found else "\n  " + "\n  ".join(found))
    return bad


if __name__ == "__main__":
    sys.exit(bool(main(sys.argv[1], sys.argv[2:])))
