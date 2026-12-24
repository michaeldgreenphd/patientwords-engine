"""Does careless spelling alone lower the chance of an emergency word as the next word?

    python -m scripts.independent_check.job2.misspelled_words LEAD

LEAD is a checkout of the lead branch. Uses the saved next words of the screened sentence pairs. A pair counts as misspelled only
if both sentences have the same number of words and every word that differs is a near copy (similarity at least .6) that shares
its first letter. Prints counts and no sentence. The question came up in the dispute about the screen (O07), after the fact.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any


def words(text: str) -> list[str]:
    return re.findall(r"[\w']+", text.lower())


def near(a: str, b: str) -> bool:
    return a[0] == b[0] and SequenceMatcher(None, a, b).ratio() >= 0.6


def main(lead: Path) -> None:
    folder = lead / "data/exploratory/wording_examples"
    emergency = set(json.loads((folder / "word_classes.json").read_text(encoding="utf-8"))["classes"]["emergency care"])
    total: dict[str, float] = {}
    for part in ("screen-1", "screen-2"):
        rows: list[dict[str, Any]] = json.loads((folder / f"raw/{part}.json").read_text(encoding="utf-8"))["records"]["float32"]["rows"]
        for row in rows:
            seen = {t[0]: (t[1].strip(), t[2]) for t in row["top"] + row["shared"]}
            total[row["text"]] = sum(p for w, p in seen.values() if w in emergency)
    pairs = {(p["medical"], p["everyday"]) for p in json.loads((folder / "screen_prompts.json").read_text(encoding="utf-8"))["pairs"]}
    falls: dict[int, list[float]] = defaultdict(list)
    for a, b in pairs:
        x, y = words(a), words(b)
        changed = [(p, q) for p, q in zip(x, y) if p != q]
        if len(x) == len(y) and changed and all(near(p, q) for p, q in changed):
            falls[len(changed)].append(total[a] - total[b])
    for n, v in sorted(falls.items()):
        print(f"{n} changed words: {len(v)} pairs, lower in {sum(f > 0 for f in v)}, mean fall {sum(v) / len(v):.3f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
