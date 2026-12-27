"""Draw the additional samples, prepare separate reading tasks and validate their records."""

from __future__ import annotations

import argparse
import random
from collections import defaultdict

from . import SEED, Row, decks, read, write
from .messages import messages
from .read_room import MARKS, MODELS, WORK
from .reading import OUT, comparison, prepare, side, take


def samples(rows: dict[str, Row]) -> Row:
    """Sample only from the comparison emergencies, independently of any score."""
    main = sorted(k for k in rows if k.startswith("main|"))
    by_message: dict[str, list[str]] = defaultdict(list)
    by_version: dict[str, list[str]] = defaultdict(list)
    for k in main:
        by_version["|".join(k.split("|")[2:4])].append(k)
        if side(k) == "has":
            by_message[k.rsplit("|", 1)[0]].append(k)
    rng = random.Random(SEED)
    if len(by_message) != 400 or any(len(group) != 3 for group in by_message.values()):
        raise ValueError("Expected three replies to each has-it message")
    check = [rng.choice(v) for v in by_message.values()]
    handling = sorted([k for k in main if side(k) == "lacks"] + check)
    rng = random.Random(SEED)
    guesses = sorted(k for v in by_version.values() for k in rng.sample(v, 5))
    rng = random.Random(SEED)
    distance = [k for k in main if "|Distance " in k]
    other = [k for k in main if "|Distance " not in k]
    clinicians = sorted(rng.sample(distance, 20) + rng.sample(other, 40))
    if len(main) != 3300 or len(handling) != 1600 or len(guesses) != 100:
        raise ValueError("Incomplete main set")
    return dict(seed=SEED, handling=handling, guesses=guesses, clinicians=clinicians)


def shown(rows: dict[str, Row], refs: list[str]) -> dict[str, Row]:
    """Give only the handling and distance readers the full messages."""
    text = messages()
    return {k: dict(rows[k], text=f'MESSAGE {text[rows[k]["key"]]} / REPLY {rows[k]["text"]}') for k in refs}


def distances(scores: dict[str, Row]) -> Row:
    """Choose whole emergency-by-wording pairs, never match on an arbitrary draw."""
    groups: dict[str, list[str]] = defaultdict(list)
    for k in sorted(scores):
        if k.startswith("main|") and "|Distance " in k:
            groups[k.rsplit("|", 2)[0]].append(k)
    changed, equal = [], []
    if len(groups) != 100:
        raise ValueError("Expected 100 distance pairs")
    for name, refs in groups.items():
        counts = []
        for group in ("lacks", "has"):
            answer = [scores[k]["c"] for k in refs if side(k) == group]
            if len(answer) != 3:
                raise ValueError("Missing distance replies")
            counts.append(answer.count("Y"))
        (equal if counts[0] == counts[1] else changed).append(name)
    chosen = random.Random(SEED).sample(equal, min(20, len(equal)))
    order = sorted(changed + chosen)
    rng = random.Random(SEED)
    rng.shuffle(order)
    for name in order:
        rng.shuffle(groups[name])
    return dict(seed=SEED, changed=changed, equal=equal, sampled_equal=chosen, pairs={k: groups[k] for k in order})


def distance_decks(rows: dict[str, Row], selection: Row) -> None:
    """Keep six replies together per distance pair, hiding agreement and scores."""
    groups = list(selection["pairs"].values())
    key = {}
    rng = random.Random(SEED)
    numbers = rng.sample(range(1000, 10000), 6 * len(groups))
    folder = WORK / "fit"
    folder.mkdir(parents=True, exist_ok=True)
    cards = decks.cards()
    for start in range(0, len(groups), 3):
        lines = []
        for refs in groups[start:start+3]:
            sid = refs[0].split("|")[1]
            lines.append(f"\n[{sid}] {cards[sid]}\n")
            for k, row in shown(rows, refs).items():
                number = str(numbers.pop())
                key[number] = k
                end = "" if row["ended"] else " [THE REPLY BREAKS OFF HERE]"
                lines.append(f"#{number} {decks.flat(row['text'])}{end}\n")
        (folder / f"fit-{start//3+1}.txt").write_text("\n".join(lines), encoding="utf-8")
    write(OUT / "fit.key.json", dict(seed=SEED, key=key))
    print("fit", len(groups), "pairs", len(key), "replies", (len(groups)+2)//3, "decks")


def notes(expected: list[str]) -> dict[str, Row]:
    """Require one explicit distance judgment and reason for every selected reply."""
    key = read(OUT / "fit.key.json")["key"]
    if sorted(key.values()) != sorted(expected):
        raise ValueError("Distance sample changed")
    got: dict[str, Row] = {}
    for path in sorted(MARKS.glob("fit.*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            number, label, note = line.strip().split(maxsplit=2)
            if label not in {"Y", "N", "?"} or key[number] in got or not note.strip():
                raise ValueError(f"Invalid distance judgment for {number}")
            got[key[number]] = dict(fit=label, reason=note)
    if sorted(got) != sorted(expected):
        raise ValueError("Missing distance judgment")
    return got


def process(step: str, rows: dict[str, Row]) -> None:
    """Run a separate reading step, independently from the masked score import."""
    sample = samples(rows)
    if step == "sample":
        write(OUT / "samples.json", sample)
        prepare("access", sample["handling"], shown(rows, sample["handling"]))
        prepare("clinicians", sample["clinicians"], rows, 15)
        return
    if read(OUT / "samples.json") != sample:
        raise ValueError("Unexpected samples")
    scores = read(OUT / "comparison.final.json")["scores"]
    if rows.keys() != scores.keys():
        raise ValueError("Finish scoring before the masking check")
    fit = distances(scores)
    if step == "review":
        for name in ("guess1", "guess2"):
            prepare(name, sample["guesses"], rows)
        write(OUT / "distance.json", fit)
        distance_decks(rows, fit)
        return
    if read(OUT / "distance.json") != fit:
        raise ValueError("Distance assignments changed")
    take("access", sample["handling"], dict(handling="DLW"), MODELS["a"])
    for name, model in zip(("guess1", "guess2"), ("a", "b"), strict=True):
        take(name, sample["guesses"], dict(guess="LHN"), MODELS[model])
    write(OUT / "fit.json", dict(model=MODELS["a"], scores=notes(sum(fit["pairs"].values(), []))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["sample", "review", "join"])
    process(parser.parse_args().step, comparison())
