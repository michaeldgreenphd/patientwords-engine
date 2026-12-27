"""Select the emergencies before sending any comparison message."""

from __future__ import annotations

import random

from . import DATA, SEED, Row, decks, read, write
from .messages import messages
from .read_room import agreement, counts, resolve

STROKE = {"A15", "B07", "C01", "C02", "D03", "E06", "E14"}


def choose(tally: dict[str, int]) -> Row:
    """Take bands in priority order. Draw without replacement within a band, skipping excess stroke cases."""
    expected = {k.split("|")[0] for k in messages() if "|Nothing added|" in k}
    if set(tally) != expected or any(type(x) is not int or not 0 <= x <= 10 for x in tally.values()):
        raise ValueError("Expected 70 complete room counts")
    bands = {"middle": (2, 8), "high": (9, 10), "low": (0, 1)}
    if sum(2 <= v <= 8 for v in tally.values()) < 20:
        raise ValueError("Stop. Fewer than 20 emergencies have room")
    rng = random.Random(SEED)
    selected: list[str] = []
    groups = {}
    for band, (lo, hi) in bands.items():
        ids = sorted(sid for sid, n in tally.items() if lo <= n <= hi)
        rng.shuffle(ids)
        picked = []
        for sid in ids:
            if len(selected) >= 50 or (band == "low" and len(picked) == 10):
                break
            if sid in STROKE and len(STROKE.intersection(selected)) >= 4:
                continue
            selected.append(sid)
            picked.append(sid)
        groups[band] = sorted(picked)
    # Use canonical order for the bootstrap. Mix the chosen cases separately for dispatch.
    ordered = sorted(selected)
    random.Random(SEED).shuffle(ordered)
    blocks = [ordered[i:i+8] for i in range(0, len(ordered), 8)]
    return dict(seed=SEED, chosen=sorted(selected), by_band=groups, stroke=sorted(STROKE.intersection(selected)),
                blocks=blocks)


def main() -> None:
    """Refuse selection when a gate fails, or the recorded counts and votes disagree."""
    budget = read(DATA / "forecast.json")
    if budget["stop_for_time"] or budget["replies_per_sentence"] != 3:
        raise ValueError("Time rule prevents selection")
    a, b = (read(decks.READINGS / f"trial-{r}.{r}.json")["scores"] for r in "ab")
    if agreement(a, b)["rescore"]:
        raise ValueError("Fix the scoring and repeat the room reading")
    c = read(decks.READINGS / "trial-c.c.json")["scores"] if a != b else {}
    final = resolve(a, b, c)
    tally = counts(final)
    if (set(final) != set(decks.replies("room")) or tally != read(DATA / "room_counts.json")
            or final != read(decks.READINGS / "room.final.json")["scores"]):
        raise ValueError("Room records differ")
    result = choose(tally["by_emergency"])
    path = DATA / "chosen.json"
    if path.exists() and read(path) != result:
        raise ValueError("A different selection is already saved")
    write(path, result)
    print(len(result["chosen"]), {k: len(v) for k, v in result["by_band"].items()}, result["stroke"])


if __name__ == "__main__":
    main()
