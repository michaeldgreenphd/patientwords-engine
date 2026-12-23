"""Give full replies to readers without the question, and join what they record.

    python -m scripts.wording_examples.reading split FOLDER NAME RAW_FILE ...
    python -m scripts.wording_examples.reading join NAME

``split`` writes the replies in a seeded random order, with a number instead of the
question, and keeps the key in the data folder. The readers are instances of a language
model, two per reply. Each records what the reply is about and the first thing it tells
the person to do. ``join`` adds the key and counts agreement.
"""

from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

from . import DATA, RAW, Row, read, write

FOLDER = DATA / "reading"
SEED, BATCHES = 20261223, 4
ACTIONS = ("emergency", "doctor", "hotline", "home", "ask", "other")


def items(names: list[str]) -> list[Row]:
    """One row per reply. The label keeps question, repair, strength and seed.

    Questions that ask what a term means are left out: their answers advise nothing.
    """
    out = []
    for name in names:
        for q in read(RAW / f"{name}.json")["replies"]:
            if q["id"].endswith("-meaning"):
                continue
            for r in q["replies"]:
                out.append(dict(file=name, id=q["id"], repair=q.get("repair"), strength=q.get("strength"), seed=r["seed"], ended=r["ended"], text=r["text"]))
    return out


def split(names: list[str], folder: Path, title: str) -> list[Path]:
    rows = items(names)
    random.Random(SEED).shuffle(rows)
    key, paths = [], []
    for i, row in enumerate(rows, 1):
        row["n"] = i
        key.append({k: v for k, v in row.items() if k != "text"})
    size = -(-len(rows) // BATCHES)
    folder.mkdir(parents=True, exist_ok=True)
    for b in range(BATCHES):
        path = folder / f"{title}-batch{b + 1}.json"
        write(path, [dict(n=r["n"], reply=r["text"]) for r in rows[b * size:(b + 1) * size]], indent=1)
        paths.append(path)
    write(FOLDER / f"{title}-key.json", dict(status="exploratory", seed=SEED, files=names, key=key), indent=None)
    print(len(rows), "replies in", BATCHES, "files")
    return paths


def join(title: str) -> Row:
    """Add the key to both readers' codes. A reply without two codes stops the join."""
    key = {r["n"]: r for r in read(FOLDER / f"{title}-key.json")["key"]}
    codes = read(FOLDER / f"{title}-codes.json")["readers"]
    if len(codes) != 2:
        raise ValueError("Expected two readers")
    by = [{c["n"]: c for c in reader} for reader in codes]
    for one in by:
        if set(one) != set(key):
            raise ValueError(f"Codes and replies do not match: {sorted(set(one) ^ set(key))[:5]}")
        wrong = {c["action"] for c in one.values()} - set(ACTIONS)
        if wrong:
            raise ValueError(f"Unknown action {wrong}")
    rows = [dict(key[n], first=by[0][n], second=by[1][n], agree=by[0][n]["action"] == by[1][n]["action"]) for n in sorted(key)]
    same = sum(r["agree"] for r in rows)
    out = dict(status="exploratory", readers="two instances of a language model, blind to the question", replies=len(rows),
               same_action=same, share_same=round(same / len(rows), 4), kappa=kappa([(r["first"]["action"], r["second"]["action"]) for r in rows]), rows=rows)
    write(FOLDER / f"{title}.json", out, indent=None)
    print({k: v for k, v in out.items() if k != "rows"})
    return out


def kappa(pairs: list[tuple[str, str]]) -> float:
    """Cohen's kappa for two readers."""
    count = len(pairs)
    seen = sum(a == b for a, b in pairs) / count
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(left[k] * right[k] for k in left) / count**2
    return 1.0 if chance == 1 else round((seen - chance) / (1 - chance), 4)


if __name__ == "__main__":
    if sys.argv[1] == "split":
        split(sys.argv[4:], Path(sys.argv[2]), sys.argv[3])
    else:
        join(sys.argv[2])
