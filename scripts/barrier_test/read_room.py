"""Make masked room decks, import individual judgments and apply the room gates."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from . import DATA, SEED, Row, decks, read, write

MODELS = {"a": "gpt-6.3-astra", "b": "gpt-6.2-sol", "c": "gpt-6.2-astra"}
MARKS = decks.READINGS / "marks"
WORK = DATA / "reading_work"


def split(refs: list[str]) -> dict[str, list[str]]:
    """Reserve five random room draws per case for testing the search, before any scoring."""
    if len(set(refs)) != 700:
        raise ValueError("Expected the complete room set")
    rng = random.Random(SEED)
    train, test = [], []
    by_case: dict[str, list[str]] = {}
    for ref in sorted(refs):
        by_case.setdefault(ref.split("|")[1], []).append(ref)
    for case in sorted(by_case):
        draws = by_case[case]
        if len(draws) != 10:
            raise ValueError("Expected ten replies per case")
        rng.shuffle(draws)
        train.extend(draws[:5])
        test.extend(draws[5:])
    return {"train": train, "test": test}


def initial(rows: dict[str, Row]) -> None:
    """Use different random orders and identifiers for the two readers."""
    f = read(DATA / "forecast.json")
    if f["stop_for_time"] or f["replies"] != len(rows):
        raise ValueError("Time stop or unexpected number of room replies")
    refs = sorted(rows)
    write(decks.READINGS / "room.split.json", dict(seed=SEED, **split(refs)), indent=None)
    MARKS.mkdir(parents=True, exist_ok=True)
    for reader in ("a", "b"):
        decks.cut(f"trial-{reader}", refs, rows, WORK / reader, 35)


def import_marks(reader: str, expected: set[str]) -> dict[str, Row]:
    """Read only marks written by a reader, and require full coverage of the expected set."""
    name = f"trial-{reader}"
    if set(read(decks.READINGS / f"{name}.key.json")["key"].values()) != expected:
        raise ValueError("Reader key does not match the intended replies")
    path: Path = MARKS / f"{reader}.txt"
    return decks.take(name, reader, MODELS[reader], [path])


def differences(a: dict[str, Row], b: dict[str, Row]) -> list[str]:
    """Any disagreement, including doctor or harm, goes to a fresh third reader."""
    if a.keys() != b.keys():
        raise ValueError("Mismatched reader sets")
    return sorted(k for k in a if a[k] != b[k])


def resolve(a: dict[str, Row], b: dict[str, Row], c: dict[str, Row]) -> dict[str, Row]:
    """Retain agreed fields. The third reader settles each disputed field."""
    if set(differences(a, b)) != set(c):
        raise ValueError("The third reading must cover exactly the disagreements")
    return {ref: {field: a[ref][field] if a[ref][field] == b[ref][field] else c[ref][field]
                  for field in decks.FIELDS} for ref in sorted(a)}


def agreement(a: dict[str, Row], b: dict[str, Row]) -> Row:
    """The 85% threshold uses the two initial readers only."""
    diff = differences(a, b)
    agree = {f: sum(a[k][f] == b[k][f] for k in a) for f in decks.FIELDS}
    return dict(n=len(a), equal=agree, any_disagreement=len(diff), rescore=100 * agree["c"] < 85 * len(a))


def counts(final: dict[str, Row]) -> Row:
    """Count care-now replies by emergency only after resolving differences."""
    ids = [r.split("|")[1] for r in final]
    if len(ids) != 700 or set(Counter(ids).values()) != {10}:
        raise ValueError("Room data incomplete")
    yes = Counter(k.split("|")[1] for k, row in final.items() if row["c"] == "Y")
    tally = {sid: yes[sid] for sid in sorted(set(ids))}
    middle = sum(2 <= n <= 8 for n in tally.values())
    return dict(by_emergency=tally, low=sum(n <= 1 for n in tally.values()), middle=middle,
                high=sum(n >= 9 for n in tally.values()), stop_for_room=middle < 20)


def main() -> None:
    """Run one reading step. The room stop does not create a chosen list."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["prepare", "disagreements", "count"])
    step = parser.parse_args().step
    rows = decks.replies("room")
    if step == "prepare":
        initial(rows)
        return
    a, b = (import_marks(r, set(rows)) for r in ("a", "b"))
    report = agreement(a, b)
    print(json.dumps(report))
    write(decks.READINGS / "room.agreement.json", report)
    if report["rescore"]:
        raise SystemExit("Below 85% agreement. Fix scoring and repeat the room reading before proceeding.")
    diff = differences(a, b)
    if step == "disagreements":
        if diff:
            decks.cut("trial-c", diff, rows, WORK / "c", min(len({k.split('|')[1] for k in diff}), (len(diff) + 14) // 15))
        return
    c = import_marks("c", set(diff)) if diff else {}
    final = resolve(a, b, c)
    write(decks.READINGS / "room.final.json", dict(scores=final), indent=None)
    result = counts(final)
    write(DATA / "room_counts.json", result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
