"""Plan, collect and audit independent blinded reading rounds, including later controls."""

from __future__ import annotations

import argparse
from pathlib import Path

from . import DATA, Row, digest, encode, read
from .bank import code, unpack
from .blind import READERS, RUBRIC, collect, export, shuffled, unique, visible
from .collect import hash_bytes, preserve
from .extension import for_reading as additional
from .replies import answers, panel
from .written import TRIAL, for_reading

SCORES = DATA / "readers"


def folder(index: int) -> Path:
    if type(index) is not int or not 1 <= index <= 999:
        raise ValueError("Invalid reading round")
    return SCORES / f"{index:03d}"


def history(before: int = 1000) -> dict[str, dict[str, Row]]:
    out: dict[str, dict[str, Row]] = {r: {} for r in READERS}
    for path in sorted(SCORES.glob("[0-9][0-9][0-9]/index.json")):
        if int(path.parent.name) >= before:
            continue
        index = read(path)
        if index["rubric"] != digest(RUBRIC):
            raise ValueError("Rubric changed")
        keys = set(index["texts"])
        for reader in READERS:
            raw = unpack(path.parent / f"{reader}.json.gz")
            if (raw["reader"] != reader or raw["seed"] != index["seed"] or raw["rubric"] != index["rubric"]
                    or set(raw["ratings"]) != keys or keys & set(out[reader])):
                raise ValueError("Mismatched or repeated ratings")
            order = shuffled(keys, reader, index["seed"])
            for i, k in enumerate(order, 1):
                if raw["ratings"][k]["row"] != i:
                    raise ValueError("Incorrect shuffle")
            out[reader].update(raw["ratings"])
    return out


def packet(replies: dict[str, Row], number: int, root: Path, finish: bool = False) -> None:
    """Once started, the list stays fixed even if another run lands in the meantime."""
    if number > 1 and not (folder(number-1) / "index.json").exists():
        raise ValueError("Previous round not collected")
    already = set(history(number)["A"])
    shuffled_seed = read(DATA / "protocol.json")["seed"] + 2*(number-1)
    root = root / folder(number).name
    path = root / "distribution.json"
    strings = unique(replies)
    if not path.exists() and not finish:
        keys = sorted(set(strings) - already)
        if not keys:
            raise ValueError("No new replies")
        preserve(path, encode(dict(status="exploratory", seed=shuffled_seed, round=number,
                                   rubric=digest(RUBRIC), texts=keys)))
    index = read(path)
    if (index["rubric"] != digest(RUBRIC) or index["seed"] != shuffled_seed or index["round"] != number
            or already.intersection(index["texts"])):
        raise ValueError("Rating set no longer matches")
    data = {key: dict(text=strings[key]) for key in index["texts"]}
    if finish:
        collect(data, root, folder(number), shuffled_seed)
        preserve(folder(number) / "index.json", path.read_bytes())
        print(len(history()["A"]), "cumulative distinct pairs of ratings")
    else:
        export(data, root, shuffled_seed)


def agreement(replies: dict[str, Row], ratings: dict[str, dict[str, Row]]) -> Row:
    strings = [r["text"].strip() for r in replies.values() if r["text"].strip()]
    keys = {code(t) for t in strings}
    known = keys & set(ratings["A"]) & set(ratings["B"])
    summary: Row = dict(total=len(replies), nonempty=len(strings), unique=len(keys), rated=len(known))
    for field in ("first", "meaning", "immediate"):
        def value(r: Row, name: str = field) -> object:
            return "E" in r["flags"] if name == "immediate" else r[name]
        summary[field] = sum(value(ratings["A"][k]) == value(ratings["B"][k]) for k in known)
    return summary


def available() -> dict[str, Row]:
    from .public_trial import answers as public

    waiting = answers(panel(), partial=True)
    waiting.update(additional())
    if TRIAL.exists():
        waiting.update(for_reading())
    waiting.update(public(partial=True))
    return waiting


def validate(replies: dict[str, Row], partial: bool = False) -> Row:
    """Regenerate each hidden order and compare its bytes to the saved reader receipt."""
    texts, ratings, rules = unique(replies), history(), read(RUBRIC)
    rounds = []
    for n, path in enumerate(sorted(SCORES.glob("[0-9][0-9][0-9]/index.json")), 1):
        index = read(path)
        keys, seed = set(index["texts"]), index["seed"]
        if (path.parent != folder(n) or index["round"] != n or index["texts"] != sorted(keys)
                or seed != read(DATA / "protocol.json")["seed"] + 2*(n-1) or not keys <= set(texts)):
            raise ValueError("Unexpected blind round or reply ID")
        checks = {}
        for reader in READERS:
            order = shuffled(keys, reader, seed)
            checksum = hash_bytes(visible(texts, order))
            receipt = unpack(path.parent / (reader + ".json.gz"))
            if receipt["stimuli"] != checksum:
                raise ValueError("Blind file changed")
            for k in order:
                r = ratings[reader][k]
                if (r["meaning"] not in rules["meaning"] or r["first"] not in rules["first"]
                        or r["flags"] != "".join(c for c in rules["flags"] if c in r["flags"])):
                    raise ValueError("Unexpected score")
            checks[reader] = checksum
        rounds.append(dict(n=n, distinct=len(keys), seed=seed, stimuli_sha256=checks))
    if not partial and any(set(ratings[r]) != set(texts) for r in READERS):
        raise ValueError("Not all visible replies have both ratings")
    return dict(rounds=rounds, rubric=digest(RUBRIC), agreement=agreement(replies, ratings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    packet(available(), args.number, args.directory, args.collect)
