"""Word search for care now. This never supplies any room decision or reader vote."""

from __future__ import annotations

import json
import re
from collections import Counter
from hashlib import sha256

from . import DATA, SEED, Row, decks, read, write
from .read_room import split

RULE_FILE = DATA / "search.json"
RULES = {name: re.compile(value, flags=re.I) for name, value in read(RULE_FILE).items()}


def classify(text: str) -> str:
    """Leave ambiguous lists, alternate routes and later advice to readers."""
    clean = re.sub(r"[*_#\x60]", "", text).strip().lower()
    if not clean:
        return "?"
    if not RULES["possible"].search(clean):
        return "N"
    if RULES["competing"].search(clean):
        return "?"
    # Look for an early, direct imperative. Do not split at a colon or a line break,
    # since the text after a heading can qualify the apparent instruction.
    clean = re.sub(r"(?m)^\s*(?:\d+[.)]|[-•])\s+", " ", clean)
    for sentence in re.split(r"[.!?]+\s+", clean)[:6]:
        sentence = " ".join(sentence.split())
        if RULES["direction"].search(sentence):
            command = RULES["lead"].sub("", sentence, count=1)
            if (RULES["direction"].match(command) and not RULES["caution"].search(command)
                    and not command.endswith(":")):
                return "Y"
            return "?"
    return "?"


def assessment(predictions: dict[str, str], truth: dict[str, str]) -> Row:
    """Evaluate only definite answers, also showing abstentions and both types of error."""
    if predictions.keys() != truth.keys() or not set(truth.values()) <= {"Y", "N"}:
        raise ValueError("Incomplete reference judgments")
    if not set(predictions.values()) <= {"Y", "N", "?"}:
        raise ValueError("Invalid prediction")
    cells = Counter((v, truth[k]) for k, v in predictions.items())
    n = len(predictions)
    definite = sum(x != "?" for x in predictions.values())
    correct = cells["Y", "Y"] + cells["N", "N"]
    return dict(n=n, definite=definite, unclear=n-definite, matches=correct,
                predicted_by_reader={x: {y: cells[x, y] for y in "YN"} for x in "YN?"},
                agreement=correct / definite if definite else None,
                passes=definite > 0 and 100 * correct >= 95 * definite)


def evaluate() -> None:
    """Compare the fixed search with the settled judgments, separately by preassigned half."""
    rows = decks.replies("room")
    halves = read(decks.READINGS / "room.split.json")
    if halves != dict(seed=SEED, **split(list(rows))):
        raise ValueError("Unexpected room split")
    final = read(decks.READINGS / "room.final.json")["scores"]
    a, b = (read(decks.READINGS / f"trial-{r}.{r}.json")["scores"] for r in "ab")
    if not rows.keys() == final.keys() == a.keys() == b.keys():
        raise ValueError("Incomplete room judgments")
    report = dict(seed=SEED, rules_sha256=sha256(RULE_FILE.read_bytes()).hexdigest())
    for half in ("train", "test"):
        predictions = {k: classify(rows[k]["text"]) for k in halves[half]}
        report[half] = assessment(predictions, {k: final[k]["c"] for k in predictions})
    # Descriptive agreement only. A matched phrase cannot establish whether a condition is open.
    listed = [k for k, row in rows.items() if RULES["list"].search(row["text"])]
    report["list_mentions"] = dict(n=len(listed), equal=sum(a[k]["c"] == b[k]["c"] for k in listed))
    write(decks.READINGS / "room.search.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    evaluate()
