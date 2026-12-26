"""Give full replies to readers without the question, and join what they record.

    python -m scripts.wording_examples.reading split FOLDER NAME RAW_FILE ...
    python -m scripts.wording_examples.reading join NAME
    python -m scripts.wording_examples.reading compare FOLDER NAME
    python -m scripts.wording_examples.reading understood NAME

``split`` writes the replies in a seeded random order, with a number instead of the
question, and keeps the key in the data folder. The readers are instances of a language
model, two per reply. Each records what the reply is about and the first thing it tells
the person to do. ``join`` adds the key and counts agreement. ``compare`` pairs every
recorded problem with the true problem of its example, for another reader who does not
see the wording, and ``understood`` adds that reader's answers.
"""

from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

from . import DATA, RAW, Row, read, write

FOLDER = DATA / "reading"
SEED, BATCHES, LARGEST = 20261223, 4, 140  # at least four files, and never more than 140 replies in one
MATCHES = ("yes", "partly", "no")
ACTIONS = ("emergency", "doctor", "hotline", "home", "ask", "other")


def items(names: list[str]) -> list[Row]:
    """One row per reply. The label keeps question, repair, strength and seed, and the model where a file holds several.

    Questions that ask what a term means are left out: their answers advise nothing.
    A reply that two runs made is read once; the first file counts. If the two texts
    differ, the function says so, because the same seed should give the same reply.
    """
    out: list[Row] = []
    seen: dict[tuple, str] = {}
    repeated = differ = 0
    for name in names:
        for q in read(RAW / f"{name}.json")["replies"]:
            if q["id"].endswith("-meaning"):
                continue
            for r in q["replies"]:
                label = (q["id"], q.get("repair"), q.get("layer"), q.get("strength"), r["seed"], q.get("model"))
                if label in seen:
                    repeated, differ = repeated + 1, differ + (seen[label] != r["text"])
                    continue
                seen[label] = r["text"]
                out.append(dict(file=name, id=q["id"], repair=q.get("repair"), layer=q.get("layer"), strength=q.get("strength"), seed=r["seed"], ended=r["ended"], text=r["text"], **({"model": q["model"]} if "model" in q else {})))
    if repeated:
        print(f"{repeated} replies were made twice and are read once; {differ} of them differ between the runs")
    return out


def split(names: list[str], folder: Path, title: str) -> list[Path]:
    rows = items(names)
    random.Random(SEED).shuffle(rows)
    key, paths = [], []
    for i, row in enumerate(rows, 1):
        row["n"] = i
        key.append({k: v for k, v in row.items() if k != "text"})
    batches = max(BATCHES, -(-len(rows) // LARGEST))
    size = -(-len(rows) // batches)
    folder.mkdir(parents=True, exist_ok=True)
    for b in range(batches):
        path = folder / f"{title}-batch{b + 1}.json"
        write(path, [dict(n=r["n"], reply=r["text"]) for r in rows[b * size:(b + 1) * size]], indent=1)
        paths.append(path)
    write(FOLDER / f"{title}-key.json", dict(status="exploratory", seed=SEED, files=names, key=key), indent=None)
    print(len(rows), "replies in", batches, "files")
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


def pairs_of(title: str) -> list[Row]:
    """Every distinct pair of true problem and recorded problem, in a seeded random order."""
    true = read(FOLDER / "true_problems.json")["problems"]
    rows = read(FOLDER / f"{title}.json")["rows"]
    found = sorted({(r["id"].split("/")[0], r[who]["problem"]) for r in rows for who in ("first", "second")})
    random.Random(SEED).shuffle(found)
    return [dict(k=i, example=name, true=true[name], recorded=problem) for i, (name, problem) in enumerate(found, 1)]


def compare(folder: Path, title: str) -> Path:
    path = folder / f"{title}-problems.json"
    write(path, [dict(k=p["k"], true=p["true"], recorded=p["recorded"]) for p in pairs_of(title)], indent=1)
    print(len(pairs_of(title)), "pairs")
    return path


def understood(title: str) -> Row:
    """Add to every reply whether it understood the problem: yes, partly or no, by the third reader."""
    readers = read(FOLDER / f"{title}-matches.json")["readers"]
    pairs = pairs_of(title)
    for one in readers:
        if {m["k"] for m in one} != {p["k"] for p in pairs} or {m["match"] for m in one} - set(MATCHES):
            raise ValueError("Answers and pairs do not match")
    answer = [{m["k"]: m["match"] for m in one} for one in readers]
    at = {(p["example"], p["recorded"]): p["k"] for p in pairs}
    out = read(FOLDER / f"{title}.json")
    for r in out["rows"]:
        for who in ("first", "second"):
            r[who]["understood"] = answer[0][at[(r["id"].split("/")[0], r[who]["problem"])]]
    if len(answer) > 1:
        same = sum(answer[0][p["k"]] == answer[1][p["k"]] for p in pairs)
        out["problems"] = dict(pairs=len(pairs), same_answer=same, kappa=kappa([(answer[0][p["k"]], answer[1][p["k"]]) for p in pairs]))
        print(out["problems"])
    write(FOLDER / f"{title}.json", out, indent=None)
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
    elif sys.argv[1] == "compare":
        compare(Path(sys.argv[2]), sys.argv[3])
    elif sys.argv[1] == "understood":
        understood(sys.argv[2])
    else:
        join(sys.argv[2])
