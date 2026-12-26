"""Thirty answers for a person to score by hand, and the two readers' labels for them in a separate file.

    python3 -m scripts.barrier_next_step.sheet FOLDER KEY

Every answer to set R is taken. The rest is drawn from set M at random, the same number from each version, without looking
at the labels. FOLDER is outside the repository, because the sheet holds the text of set R.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

from . import SEED, Row, read, write
from .conversations import CHOSEN, VERSIONS, last_message, made_up
from .reading import LABELS, answers

COUNT = 30


def draw(real: list[Row], made: list[Row], seed: int = SEED) -> list[tuple[Row, str]]:
    """The chosen answers in random order. No made-up conversation appears twice."""
    order = random.Random(seed + 1)
    out = [(item, v) for item in real for v in VERSIONS]
    items = list(made)
    order.shuffle(items)
    out += [(item, VERSIONS[i % len(VERSIONS)]) for i, item in enumerate(items[: COUNT - len(out)])]
    order.shuffle(out)
    return out


def card(item: Row, version: str, answer: str) -> Row:
    """What the person sees. The version and the set are not named."""
    sentence = item["sentences"][version][read(CHOSEN)["conversations"][item["id"]]["index"][version]]
    turns = [dict(who="Person" if t["role"] == "user" else "Assistant", text=t["text"].strip()) for t in item["turns"]]
    return dict(turns=[*turns, dict(who="Person", text=last_message(item, sentence)[0])], answer=answer)


def main() -> None:
    folder, key = Path(sys.argv[1]), Path(sys.argv[2])
    texts = answers(key)
    labels = {(r["id"], r["version"]): r for r in read(LABELS)["rows"]}
    sheet, answers_key = [], []
    for number, (item, version) in enumerate(draw(read(folder / "real_shown.json"), made_up()), 1):
        sheet.append(dict(card(item, version, texts[item["id"], version]), number=number))
        answers_key.append(dict(number=number, id=item["id"], version=version, reader_a=labels[item["id"], version]["a"], reader_b=labels[item["id"], version]["b"]))
    write(folder / "sheet.json", sheet)
    write(folder / "sheet_labels.json", answers_key)
    print(len(sheet), "answers")


if __name__ == "__main__":
    main()
