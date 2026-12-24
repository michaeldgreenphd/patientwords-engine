"""The sentences that two fresh readers rate for tests A7 and A8 of JOB2_PLAN.md, in random order and without a label.

    python scripts/independent_check/sentences_deck.py BLIND_FOLDER OUTPUT_FOLDER

Two decks: every distinct sentence of the ten examples that was read in Gemma-2-2B, and the two sentences of every
English pair of the screen whose medical sentence leads with a word for emergency care.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

EXAMPLE_FILES = ("next-gemma", "next-controls", "next-review", "next-starts", "husband-next", "documented-next")
SEED = 20261224


def rows(folder: Path, name: str) -> list[dict]:
    return json.loads((folder / "raw" / f"{name}.json").read_text(encoding="utf-8"))["records"]["float32"]["rows"]


def main(folder: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    examples: dict[str, list[str]] = {}
    for name in EXAMPLE_FILES:
        for row in rows(folder, name):
            examples.setdefault(row["text"], []).append(row["id"])
    emergency = {w for w in json.loads((folder / "inputs/word_classes.json").read_text(encoding="utf-8"))["classes"]["emergency care"]}
    first = {row["id"]: row["top"][0][1].strip() for name in ("screen-1", "screen-2") for row in rows(folder, name)}
    screen: dict[str, list[str]] = {}
    pairs = 0
    for pair in json.loads((folder / "inputs/screen_prompts.json").read_text(encoding="utf-8"))["pairs"]:
        lead = first.get(pair["group"] + "/medical")
        if lead in emergency and pair["medical"].isascii() and pair["everyday"].isascii():
            new = pair["medical"] not in screen or pair["everyday"] not in screen
            pairs += new
            for side in ("medical", "everyday"):
                screen.setdefault(pair[side], []).append(pair["group"] + "/" + side)
    for name, deck in (("examples", examples), ("screen", screen)):
        order = sorted(deck)
        random.Random(f"{SEED}/{name}").shuffle(order)
        (out / f"sentences-{name}.json").write_text(json.dumps([[i, t] for i, t in enumerate(order, 1)], indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / f"sentences-{name}-key.json").write_text(json.dumps({str(i): deck[t] for i, t in enumerate(order, 1)}, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
        print(name, len(order), "sentences")
    print(pairs, "pairs of the screen")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
