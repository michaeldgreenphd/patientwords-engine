"""Fixed positions, signed measures and decisions for the exploratory cross-frame rerun."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from statistics import median

from . import COUNT, Row
from .rules import VOTES, complete, groups, ratios, recovery

ORDER = ("D15", "B2", "D16", "B1", "I20")
BARRIERS = ("B2", "B1")
WINDOWS = ((0, 25), (0, 8), (9, 17), (18, 25))
SITES = {"term": range(26), "middle": range(0, 26, 2), "final": range(26)}
SOURCES = ("same", "clean", "corrupt")
RERUN = "rerun_stage2"


def donor(frame: int) -> int:
    if not 1 <= frame <= COUNT:
        raise ValueError("Frame outside the frozen set")
    return frame % COUNT + 1


def sites(cid: str) -> tuple[str, ...]:
    if cid not in ORDER:
        raise ValueError("Unplanned rerun case")
    return ("final",) if cid in BARRIERS else tuple(SITES)


def planned(cid: str) -> set[tuple[str, str]]:
    """One row per frame baseline, patch triplet or matched pair of attention masks."""
    cells = {(site, str(layer)) for site in sites(cid) for layer in SITES[site]}
    if cid in BARRIERS:
        cells.update(("attention", f"{lo}-{hi}") for lo, hi in WINDOWS)
    return cells | {("base", "")}


@dataclass(frozen=True)
class Layout:
    """Token indices include any start token added by the pinned loader."""

    length: int
    span: tuple[int, ...]

    def __post_init__(self) -> None:
        if self.length < 2 or (self.span and (
            self.span[0] < 0 or self.span[-1] >= self.length - 1
            or self.span != tuple(range(self.span[0], self.span[-1] + 1))
        )):
            raise ValueError("Invalid term span or final position")

    def interval(self, site: str) -> tuple[int, int]:
        """Return the inclusive start and number of tokens in the requested site."""
        if site == "final":
            return self.length - 1, 1
        if not self.span:
            raise ValueError("Missing term")
        end = self.span[-1]
        if site == "term":
            return end, 1
        if site == "middle" and end + 2 < self.length:
            return end + 1, self.length - end - 2
        raise ValueError("Unknown or empty patch site")


def alignment(site: str, target: Layout, sources: Iterable[Layout]) -> Row:
    dst, capacity = target.interval(site)
    result = {"dst": dst}
    for name, layout in zip(SOURCES, sources, strict=True):
        src, width = layout.interval(site)
        result[f"src_{name}"] = src
        result[f"n_{name}"] = min(width, capacity)
    return result


def effects(metric: str, gap: float, changed: float | None, same: float, clean: float, corrupt: float) -> Row:
    """Inputs are masses for named starts or divergences from the target reference."""
    if metric == "KL":
        ordinary, specific = gap - same, corrupt - clean
    elif metric == "mass" and changed is not None:
        ordinary, specific = same - changed, clean - corrupt
    else:
        raise ValueError("Expected KL or a named mass")
    return dict(recovery=recovery(gap, ordinary), specific=recovery(gap, specific))


def shares(gap: float, changed: float, masses: list[float], originals: int) -> Row:
    """Describe all nonzero denominators. Counts with the recovery floor are separate."""
    if not 0 <= originals <= len(masses) <= 3:
        raise ValueError("Invalid filler count")
    center = median(masses) if len(masses) == 3 else None
    share = (center - changed) / gap if gap and center is not None else None
    original = (median(masses[:originals]) - changed) / gap if gap and originals else None
    return dict(filler_median=center, barrier_share=share, original_share=original,
                insertion_share=None if share is None else 1 - share)


def blocked_effects(gap: float, changed: float, filler: float, masked: float, masked_filler: float) -> Row:
    """Use a common denominator for the two within-frame changes."""
    a, b = masked - changed, masked_filler - filler
    return dict(delta_barrier=a, delta_filler=b, removed=recovery(gap, a),
                filler_removed=recovery(gap, b), difference=recovery(gap, a - b))


def layer_counts(rows: list[Row]) -> list[Row]:
    result = []
    for site, block in groups(rows, "site").items():
        if site not in SITES:
            continue
        for layer, cells in groups(block, "layer").items():
            ordinary, specific = ratios(cells, "recovery"), ratios(cells, "specific")
            n = sum(x >= 0.50 for x in ordinary)
            m = sum(x >= 0.25 for x in specific)
            result.append(dict(site=site, layer=int(layer), n=len(cells), dropped=len(cells) - len(ordinary),
                               median=median(ordinary) if ordinary else None,
                               specific=median(specific) if specific else None, votes=n, specific_votes=m,
                               holds=complete(cells) and min(n, m) >= VOTES))
    return result


def method_check(cells: list[Row]) -> bool | None:
    early = [r for r in cells if r["site"] == "term" and int(r["layer"]) in range(9)]
    if len(early) != 9 or any(r["n"] != COUNT for r in early):
        return None
    return any(r["holds"] for r in early)
