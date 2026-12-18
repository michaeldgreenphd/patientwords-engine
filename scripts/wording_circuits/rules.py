"""Fixed exploratory decision rules. All tests count complete frames, even when ratios drop."""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite
from statistics import median

from . import CONTROL, COUNT, Case, Row

MIN_GAP = 0.05
VOTES = 9
SEED = 20261214
Head = tuple[int, int]


def recovery(gap: float, improvement: float) -> float | None:
    """Keep the sign of the original contrast and never clip reversals or overshoots."""
    if not (isfinite(gap) and isfinite(improvement)):
        raise ValueError("Non-finite contrast")
    return None if abs(gap) < MIN_GAP else improvement / gap


def groups(rows: Iterable[Row], key: str = "case") -> dict[str, list[Row]]:
    result: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        result[row[key]].append(row)
    return dict(result)


def complete(rows: list[Row], count: int = COUNT) -> bool:
    return sorted(int(row["frame"]) for row in rows) == list(range(1, count + 1))


@dataclass(frozen=True)
class Screen:
    votes: int
    direction: str
    gap: float
    neutral: float
    passes: bool


def screen(rows: list[Row]) -> Screen:
    """Require the size rule and neutral comparison in the very same frames."""
    if not rows or len({row["metric"] for row in rows}) != 1:
        raise ValueError("Expected one nonempty contrast")
    gaps = [float(row["gap"]) for row in rows]
    edits = [abs(float(row["neutral_gap"])) for row in rows]
    if not all(map(isfinite, gaps + edits)):
        raise ValueError("Non-finite screen")
    if rows[0]["metric"] == "mass":
        counts = [sum(sign * g >= 0.15 and sign * g > e for g, e in zip(gaps, edits))
                  for sign in (1, -1)]
        direction = "tie" if counts[0] == counts[1] else ("reference" if counts[0] > counts[1] else "changed")
        votes = max(counts)
    elif rows[0]["metric"] == "KL":
        votes = sum(g > e and g >= 2 * e for g, e in zip(gaps, edits))
        direction = "KL"
    else:
        raise ValueError(rows[0]["metric"])
    return Screen(votes, direction, median(map(abs, gaps)), median(edits), complete(rows) and votes >= VOTES)


def promoted(rows: list[Row], bank: dict[str, Case]) -> list[str]:
    """I20 is separate and screen-only cases cannot enter the ranking."""
    scores = {cid: screen(block) for cid, block in groups(rows).items() if bank[cid]["role"] == "screen"}
    return sorted((cid for cid in scores if scores[cid].passes), key=lambda cid: (-scores[cid].gap, cid))[:6]


def ratios(rows: list[Row], field: str = "recovery") -> list[float]:
    values = [float(r[field]) for r in rows if r[field] not in ("", None)]
    if not all(map(isfinite, values)):
        raise ValueError("Non-finite recovery")
    return values


def quiet(values: Iterable[float], needed: int = VOTES) -> bool:
    return sum(abs(value) < 0.10 for value in values) >= needed


def layer_results(rows: list[Row], barrier: bool) -> list[Row]:
    """Return one record per measured site and layer, including all-dropped sites."""
    result = []
    for site, block in groups(rows, "site").items():
        if site not in ("term", "final"):
            continue
        for layer, cells in groups(block, "layer").items():
            patched = ratios(cells)
            controls = ratios(cells, "control")
            filler = ratios(cells, "filler_effect") if barrier else []
            votes = sum(value >= 0.50 for value in patched)
            result.append(dict(site=site, layer=int(layer), n=len(cells), dropped=len(cells) - len(patched),
                               median=median(patched) if patched else None,
                               control=median(controls) if controls else None,
                               votes=votes, low=sum(abs(v) < 0.10 for v in controls),
                               holds=complete(cells) and votes >= VOTES and quiet(controls)
                               and (not barrier or quiet(filler))))
    return result


def flagged(rows: list[Row], barrier: bool) -> list[int]:
    """Select a layer once even if both positions qualify."""
    held = [r for r in layer_results(rows, barrier) if r["holds"]]
    ordered = sorted(held, key=lambda r: (-r["median"], r["layer"]))
    return list(dict.fromkeys(r["layer"] for r in ordered))[:6]


def candidates(screen_rows: list[Row], layer_rows: list[Row], bank: dict[str, Case]) -> dict[str, list[int]]:
    blocks = groups(layer_rows)
    result = {}
    for cid in promoted(screen_rows, bank):
        layers = flagged(blocks.get(cid, []), bank[cid]["kind"] == "insertion")
        if layers:
            result[cid] = layers
    return dict(list(result.items())[:2])


def choose_heads(values: dict[Head, list[float]], width: int) -> list[Head]:
    ranked = sorted((h for h in values if len(values[h]) >= VOTES and median(values[h]) > 0),
                    key=lambda h: (-median(values[h]), h))
    chosen: list[Head] = []
    for head in ranked:
        if sum(h[0] == head[0] for h in chosen) < width // 2:
            chosen.append(head)
            if len(chosen) == 8:
                break
    return chosen


def draws(chosen: list[Head], width: int, seed: int = SEED) -> list[list[Head]]:
    """Match the count in each layer and exclude the chosen heads."""
    rng = random.Random(seed)
    matched = []
    for _ in range(20):
        sample = []
        for layer in sorted({h[0] for h in chosen}):
            pool = [(layer, h) for h in range(width) if (layer, h) not in chosen]
            sample.extend(rng.sample(pool, sum(h[0] == layer for h in chosen)))
        matched.append(sample)
    return matched


def knockout_passes(rows: list[Row], count: int = COUNT) -> bool:
    """The selected set is draw 0. Each of 20 matched draws must stay quiet."""
    needed = VOTES if count == COUNT else 5
    by_draw = groups(rows, "draw")
    if set(map(int, by_draw)) != set(range(21)) or len(by_draw) != 21:
        return False
    for draw, cells in by_draw.items():
        if not complete(cells, count):
            return False
        values = ratios(cells)
        if int(draw) == 0:
            if sum(x >= 0.50 for x in values) < needed:
                return False
        elif not quiet(values, needed):
            return False
    return True


def supported(rows: list[Row]) -> bool:
    """Require complete matched negative-control data before naming a set."""
    test = [r for r in rows if r["exploratory_test"] == "knockout" and r["source"] != CONTROL]
    other = [r for r in rows if r["exploratory_test"] == "knockout" and r["source"] == CONTROL]
    return knockout_passes(test) and len(other) == COUNT * 21 and not knockout_passes(other)
