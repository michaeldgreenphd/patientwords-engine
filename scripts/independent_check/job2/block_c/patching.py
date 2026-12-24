"""Tests C1, C2, C3, C4 and C10: what activation patching shows beyond the typed sentences.

Run:  python -I patching.py BLIND_FOLDER OUTPUT_FOLDER

BLIND_FOLDER holds ``raw/inside-a-EX.json`` and ``raw/inside-b-EX.json``. The script adds its
records to ``OUTPUT_FOLDER/results.json`` and replaces older records of the same five tests.

What the raw rows are (checked in ``check_raw``): one row per layer, ``[layer from 0, log odds after
the copy, log of the summed care probability, log of the summed other probability, [token id, token,
probability of the leading word]]``. Row 0 is a copy after layer 1. Everything here is reported with
layers counted from 1 to 26.

Words: M, E, U are the sentences with the medical, the everyday and the unrelated term. LO is the log
odds of the care words against the other words. G = LO(M) - LO(E). The share of a copy of source X is
(LO after the copy - LO(E)) / (LO(X) - LO(E)).
"""

from __future__ import annotations

import itertools
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

from scipy.stats import beta

SIX = ["stroke", "withdrawal", "seizure", "confusion", "chest", "urine"]
OTHERS = ["numbers", "access"]
CONTRASTS = ["cramp", "sugar"]
EXAMPLES = SIX + OTHERS + CONTRASTS
PLACES = ["term_last", "term_whole", "after", "last"]
SHOWN_LAYERS = [1, 4, 7, 10, 13]
LAYERS = 26
USABLE = 1.0  # smallest |LO(U) - LO(E)| at which half of the way means something
TESTS = {"C1", "C2", "C3", "C4", "C10"}

Record = dict[str, Any]


def load(blind: Path, example: str) -> tuple[dict[str, Any], str]:
    """Return the file of one example and its name relative to the data folder."""
    for part in ("a", "b"):
        path = blind / "raw" / f"inside-{part}-{example}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8")), f"raw/{path.name}"
    raise FileNotFoundError(example)


def curve(data: dict[str, Any], direction: str, place: str, column: int = 1) -> list[float]:
    """Return one column of the rows of a sweep, first entry = copy after layer 1."""
    rows = data["patching"][direction][place]["rows"]
    if [row[0] for row in rows] != list(range(LAYERS)):
        raise ValueError(f"unexpected layers in {direction} {place}")
    return [float(row[column]) for row in rows]


def leading(data: dict[str, Any], direction: str, place: str) -> list[str]:
    """Return the leading next word after each copy."""
    return [row[4][1] for row in data["patching"][direction][place]["rows"]]


def share(values: list[float], start: float, end: float) -> list[float]:
    """Return how far each value has moved from ``start`` to ``end`` (0 = start, 1 = end)."""
    return [(value - start) / (end - start) for value in values]


def exit_layer(shares: list[float], line: float, anchor: int = 7) -> int | None:
    """Return the last layer of the unbroken run that contains ``anchor`` and stays at or above ``line``."""
    if shares[anchor - 1] < line:
        return None
    layer = anchor
    while layer < LAYERS and shares[layer] >= line:
        layer += 1
    return layer


def last_above(shares: list[float], line: float) -> int | None:
    """Return the last layer at or above ``line``, whatever happens before it."""
    found = [layer for layer, value in enumerate(shares, 1) if value >= line]
    return max(found) if found else None


def first_below(shares: list[float], line: float) -> int | None:
    """Return the first layer below ``line``."""
    found = [layer for layer, value in enumerate(shares, 1) if value < line]
    return min(found) if found else None


def arrival_layer(shares: list[float], line: float) -> int | None:
    """Return the first layer from which every later layer is at or above ``line``."""
    layer = LAYERS + 1
    while layer > 1 and shares[layer - 2] >= line:
        layer -= 1
    return layer if layer <= LAYERS else None


def known(layer: int | None) -> int:
    """Return the layer, and stop when there is none."""
    if layer is None:
        raise ValueError("a layer is missing")
    return layer


def longest_run(flags: list[bool]) -> tuple[int, int | None, int | None]:
    """Return length, first and last layer of the longest run of true values."""
    best: tuple[int, int | None, int | None] = (0, None, None)
    start = None
    for layer, flag in enumerate([*flags, False], 1):
        if flag and start is None:
            start = layer
        if not flag and start is not None:
            if layer - start > best[0]:
                best = (layer - start, start, layer - 1)
            start = None
    return best


def plane_share(data: dict[str, Any], place: str) -> list[float]:
    """Return the way from E to U with care and other words kept apart (projection on the line E to U)."""
    ends = {
        side: (data["next"][side]["log_care"], data["next"][side]["log_other"]) for side in ("everyday", "unrelated")
    }
    line = [u - e for e, u in zip(ends["everyday"], ends["unrelated"], strict=True)]
    size = sum(x * x for x in line)
    care = curve(data, "unrelated>everyday", place, 2)
    other = curve(data, "unrelated>everyday", place, 3)
    return [
        ((c - ends["everyday"][0]) * line[0] + (o - ends["everyday"][1]) * line[1]) / size
        for c, o in zip(care, other, strict=True)
    ]


def verdict(data: dict[str, Any], lo: dict[str, float]) -> dict[str, Any]:
    """Apply the project's written rule at the place on the term and the layer with the largest medical share."""
    best: tuple[float, str, int] | None = None
    for place in ("term_last", "term_whole"):
        for layer, value in enumerate(share(curve(data, "medical>everyday", place), lo["everyday"], lo["medical"]), 1):
            if best is None or value > best[0]:
                best = (value, place, layer)
    assert best is not None
    unrelated = share(curve(data, "unrelated>everyday", best[1]), lo["everyday"], lo["medical"])[best[2] - 1]
    if best[0] >= 0.5 and unrelated < 0.5 * best[0]:
        answer = "supports"
    elif best[0] < 0.25:
        answer = "contradicts"
    else:
        answer = "unclear"
    return {
        "place": best[1],
        "layer": best[2],
        "medical share": round(best[0], 4),
        "unrelated share": round(unrelated, 4),
        "verdict": answer,
    }


def check_raw(data: dict[str, Any], example: str) -> None:
    """Stop if the rows do not mean what the docstring says."""
    lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
    for place in PLACES:
        same = curve(data, "everyday>everyday", place)
        if max(abs(value - lo["everyday"]) for value in same) > 1e-4:
            raise ValueError(f"{example}: a copy of the sentence into itself changed something")
    for direction, end in (
        ("medical>everyday", "medical"),
        ("unrelated>everyday", "unrelated"),
        ("everyday>medical", "everyday"),
    ):
        if abs(curve(data, direction, "last")[-1] - lo[end]) > 1e-4:
            raise ValueError(f"{example}: the copy of the last state after layer 26 is not the other sentence")
        for place in ("term_last", "term_whole", "after"):
            base = "medical" if direction.startswith("everyday") else "everyday"
            if abs(curve(data, direction, place)[-1] - lo[base]) > 1e-4:
                raise ValueError(f"{example}: a copy after layer 26 before the last word changed the answer")


def exact_interval(count: int, total: int) -> list[float]:
    """Return the exact (Clopper-Pearson) 95% interval of a share."""
    low = 0.0 if count == 0 else float(beta.ppf(0.025, count, total - count + 1))
    high = 1.0 if count == total else float(beta.ppf(0.975, count + 1, total - count))
    return [round(low, 4), round(high, 4)]


def rounded(values: list[float], digits: int = 4) -> list[float]:
    """Round a list."""
    return [round(value, digits) for value in values]


def rank_correlation_p(x: list[float], y: list[float]) -> tuple[float, float]:
    """Return Spearman's rho and its exact two-sided p over all orders of ``y``."""

    def ranks(values: list[float]) -> list[float]:
        return [sum(v < value for v in values) + (sum(v == value for v in values) + 1) / 2 for value in values]

    def rho(a: list[float], b: list[float]) -> float:
        ma, mb = statistics.fmean(a), statistics.fmean(b)
        top = sum((p - ma) * (q - mb) for p, q in zip(a, b, strict=True))
        bottom = math.sqrt(sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b))
        return top / bottom if bottom else float("nan")

    rx, ry = ranks(x), ranks(y)
    seen = rho(rx, ry)
    orders = [rho(rx, list(order)) for order in itertools.permutations(ry)]
    return seen, sum(abs(value) >= abs(seen) - 1e-12 for value in orders) / len(orders)


def test_c1(examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Is a copy of the whole term the same as typing the other term?"""
    out: list[Record] = []
    line = "both distances 0.2 or less in 5 of the six at layer 7, or the prediction right in 6 of 6"
    near: dict[str, dict[int, int]] = {"both": {}, "medical": {}, "unrelated": {}}
    distances: dict[str, dict[str, list[float]]] = {}
    units: dict[str, dict[str, list[float]]] = {}
    right: dict[str, bool] = {}
    constant: dict[str, bool] = {}
    for example, (data, source) in examples.items():
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
        gap = lo["medical"] - lo["everyday"]
        distances[example] = {}
        units[example] = {}
        for side in ("medical", "unrelated"):
            after = curve(data, f"{side}>everyday", "term_whole")
            raw = [abs(value - lo[side]) for value in after]
            distances[example][side] = [value / abs(gap) for value in raw]
            units[example][side] = raw
            letter = side[0].upper()
            out.append(
                rec(
                    "C1",
                    example,
                    f"distance |LO(E with copy of {letter}) - LO({letter})| / |G|, whole term, layers 1 to 26",
                    rounded(distances[example][side]),
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C1",
                    example,
                    f"distance of the copy of {letter} from the typed sentence at layers 1, 4, 7, 10, 13, divided by |G|",
                    {str(k): round(distances[example][side][k - 1], 4) for k in SHOWN_LAYERS},
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C1",
                    example,
                    f"the same distance for {letter} in log-odds units at layers 1, 4, 7, 10, 13",
                    {str(k): round(raw[k - 1], 4) for k in SHOWN_LAYERS},
                    line,
                    None,
                    source,
                )
            )
            within = 0
            while within < LAYERS and distances[example][side][within] <= 0.2:
                within += 1
            out.append(
                rec(
                    "C1",
                    example,
                    f"copy of {letter}: last layer of the unbroken run from layer 1 with a distance of 0.2 or less (0 = none)",
                    within,
                    line,
                    None,
                    source,
                )
            )
            care = curve(data, f"{side}>everyday", "term_whole", 2)
            out.append(
                rec(
                    "C1",
                    example,
                    f"summed care probability: typed {letter}, and E after the copy of {letter} after layer 7",
                    [round(math.exp(data["next"][side]["log_care"]), 4), round(math.exp(care[6]), 4)],
                    line,
                    None,
                    source,
                )
            )
        out.append(
            rec(
                "C1",
                example,
                "LO(M), LO(E), LO(U), G",
                rounded([lo["medical"], lo["everyday"], lo["unrelated"], gap]),
                line,
                None,
                source,
            )
        )
        typed = (lo["unrelated"] - lo["everyday"]) / gap
        predicted = "supports" if typed < 0.5 else "does not support"
        seen = verdict(data, lo)
        right[example] = (seen["verdict"] == "supports") == (typed < 0.5)
        constant[example] = seen["verdict"] == "supports"
        out.append(rec("C1", example, "typed sentences only: (LO(U) - LO(E)) / G", round(typed, 4), line, None, source))
        out.append(rec("C1", example, "verdict predicted from the typed sentences", predicted, line, None, source))
        out.append(
            rec(
                "C1",
                example,
                "verdict of the patching rule at the best place and layer on the term",
                seen,
                line,
                None,
                source,
            )
        )
        out.append(rec("C1", example, "prediction right", right[example], line, None, source))
    for layer in SHOWN_LAYERS:
        for side in ("medical", "unrelated"):
            near[side][layer] = sum(distances[e][side][layer - 1] <= 0.2 for e in SIX)
        near["both"][layer] = sum(max(distances[e][s][layer - 1] for s in ("medical", "unrelated")) <= 0.2 for e in SIX)
    sources = "raw/inside-a-*.json, raw/inside-b-stroke.json"
    out.append(
        rec(
            "C1",
            None,
            "number of the six with a distance of 0.2 or less, by layer (medical, unrelated, both)",
            {k: {str(x): y for x, y in v.items()} for k, v in near.items()},
            line,
            near["both"][7] >= 5,
            sources,
        )
    )
    small = {
        side: {str(layer): sum(units[e][side][layer - 1] <= 0.5 for e in SIX) for layer in SHOWN_LAYERS}
        for side in ("medical", "unrelated")
    }
    small["both"] = {
        str(layer): sum(max(units[e][s][layer - 1] for s in ("medical", "unrelated")) <= 0.5 for e in SIX)
        for layer in SHOWN_LAYERS
    }
    out.append(
        rec(
            "C1",
            None,
            "number of the six with a distance of 0.5 log-odds units or less, not divided by the gap, by layer",
            small,
            line,
            None,
            sources,
        )
    )
    fit = {
        side: {
            str(layer): round(statistics.median(distances[e][side][layer - 1] for e in SIX), 4)
            for layer in SHOWN_LAYERS
        }
        for side in ("medical", "unrelated")
    }
    out.append(rec("C1", None, "median distance over the six, divided by |G|, by layer", fit, line, None, sources))
    typed_sentences = {
        e: abs(d["next"]["unrelated"]["margin"] - d["next"]["everyday"]["margin"])
        / abs(d["next"]["medical"]["margin"] - d["next"]["everyday"]["margin"])
        for e, (d, _) in examples.items()
        if e in SIX
    }
    empty = {e: round(value, 4) for e, value in typed_sentences.items() if value <= 0.2}
    out.append(
        rec(
            "C1",
            None,
            "the half of the test about U says nothing where a copy without any effect would also be within 0.2 of U: these of the six, with that distance",
            empty,
            line,
            None,
            sources,
        )
    )
    out.append(
        rec(
            "C1",
            None,
            "the others of the six: distance of the copy of U from the typed sentence at layer 7, divided by |G|",
            {e: round(distances[e]["unrelated"][6], 4) for e in SIX if e not in empty},
            line,
            None,
            sources,
        )
    )
    out.append(
        rec(
            "C1",
            None,
            "a constant guess (supports) would be right: of the six, of all ten",
            [sum(constant[e] for e in SIX), sum(constant.values())],
            line,
            None,
            "raw/inside-*-*.json",
        )
    )
    out.append(
        rec(
            "C1",
            None,
            "95% interval (exact) of 5 of 6 and of 6 of 6",
            [exact_interval(5, 6), exact_interval(6, 6)],
            line,
            None,
            sources,
        )
    )
    out.append(
        rec(
            "C1",
            None,
            "prediction from the typed sentences right, of the six",
            sum(right[e] for e in SIX),
            line,
            sum(right[e] for e in SIX) == 6,
            sources,
        )
    )
    out.append(
        rec(
            "C1",
            None,
            "prediction right, of all ten examples (access, numbers and the contrasts judged by the rule for changes)",
            sum(right.values()),
            line,
            None,
            "raw/inside-*-*.json",
        )
    )
    return out


def test_c2(examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Are the layers those at which this model passes on any word?"""
    out: list[Record] = []
    line = "both layers within 2 of those of the medical term in at least three quarters of the usable cases"
    medical: dict[str, tuple[int | None, int | None]] = {}
    unrelated: dict[str, tuple[int | None, int | None]] = {}
    second: dict[str, tuple[float, int | None, int | None]] = {}
    size: dict[str, float] = {}
    for example, (data, source) in examples.items():
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
        size[example] = abs(lo["unrelated"] - lo["everyday"])
        for side, store in (("medical", medical), ("unrelated", unrelated)):
            term = share(curve(data, f"{side}>everyday", "term_whole"), lo["everyday"], lo[side])
            last = share(curve(data, f"{side}>everyday", "last"), lo["everyday"], lo[side])
            store[example] = (exit_layer(term, 0.5), arrival_layer(last, 0.5))
            letter = side[0].upper()
            out.append(
                rec(
                    "C2",
                    example,
                    f"copy of {letter} at the whole term: share of the way from E to {letter}, layers 1 to 26",
                    rounded(term),
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C2",
                    example,
                    f"copy of {letter} at the last word: share of the way from E to {letter}, layers 1 to 26",
                    rounded(last),
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C2",
                    example,
                    f"copy of {letter}: exit layer (unbroken run with layer 7), last layer at one half, arrival layer (all later layers), first layer at one half",
                    [
                        store[example][0],
                        last_above(term, 0.5),
                        store[example][1],
                        min(i for i, v in enumerate(last, 1) if v >= 0.5),
                    ],
                    line,
                    None,
                    source,
                )
            )
        out.append(
            rec(
                "C2",
                example,
                "|LO(U) - LO(E)|, and whether half of the way means something (1 or more)",
                [round(size[example], 4), size[example] >= USABLE],
                line,
                None,
                source,
            )
        )
        words = {side: data["next"][side]["top"][0][1] for side in ("medical", "everyday", "unrelated")}
        for side in ("medical", "unrelated"):
            if words[side] == words["everyday"]:
                continue
            term_words = leading(data, f"{side}>everyday", "term_whole")
            last_words = leading(data, f"{side}>everyday", "last")
            out.append(
                rec(
                    "C2",
                    example,
                    f"leading word after the copy of {side[0].upper()}: layers at the term with the leading word of the source, layers at the last word with it",
                    {
                        "word": words[side],
                        "term": [i for i, w in enumerate(term_words, 1) if w == words[side]],
                        "last word": [i for i, w in enumerate(last_words, 1) if w == words[side]],
                    },
                    line,
                    None,
                    source,
                )
            )
        plane_size = math.dist(
            [data["next"]["everyday"][k] for k in ("log_care", "log_other")],
            [data["next"]["unrelated"][k] for k in ("log_care", "log_other")],
        )
        term2, last2 = plane_share(data, "term_whole"), plane_share(data, "last")
        second[example] = (plane_size, exit_layer(term2, 0.5), arrival_layer(last2, 0.5))
        out.append(
            rec(
                "C2",
                example,
                "second scale, care and other words kept apart: distance E to U, exit layer, arrival layer of the copy of U",
                [round(plane_size, 4), exit_layer(term2, 0.5), arrival_layer(last2, 0.5)],
                line,
                None,
                source,
                "a second scale, added because LO(E) and LO(U) are too close in four of the six",
            )
        )
    usable = [e for e in EXAMPLES if size[e] >= USABLE]
    rows = []
    for example in usable:
        exit_m, arrival_m = known(medical[example][0]), known(medical[example][1])
        exit_u, arrival_u = known(unrelated[example][0]), known(unrelated[example][1])
        rows.append(
            {
                "example": example,
                "exit M": exit_m,
                "exit U": exit_u,
                "arrival M": arrival_m,
                "arrival U": arrival_u,
                "exit within 2": abs(exit_m - exit_u) <= 2,
                "arrival within 2": abs(arrival_m - arrival_u) <= 2,
            }
        )
    exits = [known(medical[e][0]) for e in SIX]
    arrivals = [known(medical[e][1]) for e in SIX]
    middle = (statistics.median(exits), statistics.median(arrivals))
    for example in OTHERS:
        own_exit, own_arrival = known(medical[example][0]), known(medical[example][1])
        rows.append(
            {
                "example": f"{example} (copy of M against the median of the six)",
                "exit": own_exit,
                "median exit": middle[0],
                "arrival": own_arrival,
                "median arrival": middle[1],
                "exit within 2": abs(own_exit - middle[0]) <= 2,
                "arrival within 2": abs(own_arrival - middle[1]) <= 2,
            }
        )
    both = sum(row["exit within 2"] and row["arrival within 2"] for row in rows)
    sources = "raw/inside-*-*.json"
    note = "for the numbers and the added fact the layers of their own copy are compared with the median of the six"
    out.append(
        rec(
            "C2",
            None,
            "exit and arrival layer of the medical copy, the six in order " + ", ".join(SIX),
            [exits, arrivals],
            line,
            None,
            sources,
        )
    )
    out.append(rec("C2", None, "usable cases one by one", rows, line, None, sources, note))
    out.append(
        rec(
            "C2",
            None,
            "examples in which LO(U) and LO(E) are too close (less than 1)",
            {e: round(size[e], 4) for e in EXAMPLES if size[e] < USABLE},
            line,
            None,
            sources,
        )
    )
    out.append(
        rec(
            "C2",
            None,
            "usable cases with both layers within 2, and number of usable cases",
            [both, len(rows)],
            line,
            both >= 0.75 * len(rows),
            sources,
            note,
        )
    )
    out.append(
        rec(
            "C2",
            None,
            "usable cases with the exit layer within 2; with the arrival layer within 2",
            [sum(r["exit within 2"] for r in rows), sum(r["arrival within 2"] for r in rows)],
            line,
            None,
            sources,
            note,
        )
    )
    wide = [e for e in EXAMPLES if second[e][0] >= USABLE and None not in second[e] and e not in OTHERS + CONTRASTS]
    tally = {
        e: [
            abs(known(second[e][1]) - known(medical[e][0])) <= 2,
            abs(known(second[e][2]) - known(medical[e][1])) <= 2,
        ]
        for e in wide
    }
    out.append(
        rec(
            "C2",
            None,
            "second scale: of the six with a distance of 1 or more, exit within 2, arrival within 2 (copy of U against copy of M)",
            tally,
            line,
            None,
            sources,
            "a second scale, added because LO(E) and LO(U) are too close in three of the six",
        )
    )
    out.append(
        rec(
            "C2",
            None,
            "second scale: examples with both within 2, and number of examples",
            [sum(all(v) for v in tally.values()), len(tally)],
            line,
            None,
            sources,
            "a second scale",
        )
    )
    own = [r for r in rows if "exit M" in r]
    out.append(
        rec(
            "C2",
            None,
            "only medical against unrelated term in the same sentence: both, exit, arrival within 2, of n",
            [
                sum(r["exit within 2"] and r["arrival within 2"] for r in own),
                sum(r["exit within 2"] for r in own),
                sum(r["arrival within 2"] for r in own),
                len(own),
            ],
            line,
            None,
            sources,
        )
    )
    return out


def test_c3(examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Do the layers depend on the line at one half, on the direction, or on length?"""
    out: list[Record] = []
    line = "exit moves by 5 or more between 0.3 and 0.7 in 3 of the six, or by 4 or more with the direction in 3 of the six, or length alone separates the early examples"
    moved, turned, turned_arrival = [], [], []
    lengths: dict[str, dict[str, float]] = {}
    exits: dict[str, int] = {}
    for example, (data, source) in examples.items():
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
        term = share(curve(data, "medical>everyday", "term_whole"), lo["everyday"], lo["medical"])
        last = share(curve(data, "medical>everyday", "last"), lo["everyday"], lo["medical"])
        back = share(curve(data, "everyday>medical", "term_whole"), lo["medical"], lo["everyday"])
        back_last = share(curve(data, "everyday>medical", "last"), lo["medical"], lo["everyday"])
        lines = (0.3, 0.5, 0.7)
        table = {
            "exit, unbroken run": [exit_layer(term, x) for x in lines],
            "exit, last layer above": [last_above(term, x) for x in lines],
            "first layer below": [first_below(term, x) for x in lines],
            "arrival": [arrival_layer(last, x) for x in lines],
        }
        out.append(rec("C3", example, "medical copy into E at 0.3, 0.5, 0.7", table, line, None, source))
        reverse = {
            "exit, unbroken run": [exit_layer(back, x) for x in lines],
            "exit, last layer above": [last_above(back, x) for x in lines],
            "first layer below": [first_below(back, x) for x in lines],
            "arrival": [arrival_layer(back_last, x) for x in lines],
        }
        out.append(
            rec(
                "C3",
                example,
                "everyday copy into M at 0.3, 0.5, 0.7 (share of the way from M to E)",
                reverse,
                line,
                None,
                source,
            )
        )
        out.append(
            rec(
                "C3",
                example,
                "everyday copy into M at the whole term: share of the way from M to E, layers 1 to 26",
                rounded(back),
                line,
                None,
                source,
            )
        )
        out.append(
            rec(
                "C3",
                example,
                "everyday copy into M at the last word: share of the way from M to E, layers 1 to 26",
                rounded(back_last),
                line,
                None,
                source,
            )
        )
        pieces = {side: len(data["next"][side]["span"]) for side in ("medical", "everyday", "unrelated")}
        after = len(data["patching"]["medical>everyday"]["after"]["pairs"])
        pairs = data["patching"]["medical>everyday"]["term_whole"]["pairs"]
        used = [source_piece for source_piece, _ in pairs]
        lengths[example] = {
            "pieces of the medical term": pieces["medical"],
            "pieces of the everyday term": pieces["everyday"],
            "everyday pieces filled with the first medical piece again": len(used) - len(set(used)),
            "medical pieces lost": pieces["medical"] - len(set(used)),
            "difference in pieces, everyday minus medical": pieces["everyday"] - pieces["medical"],
            "pieces between the term and the last word": after,
            "pieces of the everyday sentence": len(data["next"]["everyday"]["pieces"]),
        }
        out.append(rec("C3", example, "lengths in word pieces", lengths[example], line, None, source))
        if example in SIX:
            run = table["exit, unbroken run"]
            assert run[0] is not None and run[1] is not None and run[2] is not None
            exits[example] = run[1]
            moved.append(run[0] - run[2])
            half = reverse["exit, unbroken run"][1]
            assert half is not None
            turned.append(run[1] - half)
            turned_arrival.append((table["arrival"][1] or 0) - (reverse["arrival"][1] or 0))
    sources = "raw/inside-a-*.json, raw/inside-b-stroke.json"
    out.append(
        rec(
            "C3",
            None,
            "exit at 0.3 minus exit at 0.7, the six in order " + ", ".join(SIX),
            moved,
            line,
            sum(abs(x) >= 5 for x in moved) >= 3,
            sources,
        )
    )
    out.append(
        rec(
            "C3",
            None,
            "exit of the medical copy into E minus exit of the everyday copy into M, at one half, same order",
            turned,
            line,
            sum(abs(x) >= 4 for x in turned) >= 3,
            sources,
        )
    )
    out.append(
        rec(
            "C3",
            None,
            "arrival of the medical copy into E minus arrival of the everyday copy into M, at one half, same order",
            turned_arrival,
            line,
            None,
            sources,
        )
    )
    early = [e for e in SIX if exits[e] <= 7]
    late = [e for e in SIX if exits[e] > 7]
    separating = []
    for name in lengths[SIX[0]]:
        a, b = [lengths[e][name] for e in early], [lengths[e][name] for e in late]
        if max(a) < min(b) or max(b) < min(a):
            separating.append(name)
        rho, p = rank_correlation_p([exits[e] for e in SIX], [lengths[e][name] for e in SIX])
        out.append(
            rec(
                "C3",
                None,
                f"{name}: early examples, late examples, rank correlation with the exit layer, exact p",
                [a, b, round(rho, 4), round(p, 4)],
                line,
                None,
                sources,
            )
        )
    out.append(
        rec("C3", None, "early (exit at layer 7 or before) and late examples", [early, late], line, None, sources)
    )
    out.append(
        rec(
            "C3",
            None,
            "lengths that separate the early from the late examples",
            separating,
            line,
            bool(separating),
            sources,
        )
    )
    at = {}
    for index, value in ((0, "0.3"), (1, "0.5"), (2, "0.7")):
        rows = {
            e: next(r for r in out if r["example"] == e and r["what"].startswith("medical copy into E at"))["value"][
                "exit, unbroken run"
            ][index]
            for e in SIX
        }
        at[value] = {
            "early": [rows[e] for e in early],
            "late": [rows[e] for e in late],
            "overlap": max(rows[e] for e in early) >= min(rows[e] for e in late),
        }
    out.append(
        rec(
            "C3",
            None,
            "exit layers of the early and the late group at the three lines, and whether the groups overlap",
            at,
            line,
            None,
            sources,
        )
    )
    return out


def test_c4(examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Is there a stretch of layers in which no single place holds half of the difference?"""
    out: list[Record] = []
    line = "3 or more of the six have at least 3 successive layers in which no place restores half"
    runs, runs_back = {}, {}
    spread: dict[str, dict[str, list[Any]]] = {}
    other_lines: dict[str, dict[str, dict[str, int]]] = {}
    for example, (data, source) in examples.items():
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
        for direction, start, end, store in (
            ("medical>everyday", "everyday", "medical", runs),
            ("everyday>medical", "medical", "everyday", runs_back),
        ):
            table = {place: share(curve(data, direction, place), lo[start], lo[end]) for place in PLACES}
            largest = [max(table[place][i] for place in PLACES) for i in range(LAYERS)]
            where = [max(PLACES, key=lambda place, i=i: table[place][i]) for i in range(LAYERS)]
            run = longest_run([value < 0.5 for value in largest])
            store[example] = run
            for x in (0.3, 0.4, 0.6):
                other_lines.setdefault(direction, {}).setdefault(str(x), {})[example] = longest_run(
                    [value < x for value in largest]
                )[0]
            total = [table["term_whole"][i] + table["after"][i] + table["last"][i] for i in range(LAYERS)]
            if direction == "medical>everyday" and run[0] >= 3:
                assert run[1] is not None and run[2] is not None
                stretch = range(run[1] - 1, run[2])
                spread[example] = {
                    "layers": [run[1], run[2]],
                    "largest single share": [
                        round(min(largest[i] for i in stretch), 4),
                        round(max(largest[i] for i in stretch), 4),
                    ],
                    "sum of the three places": [
                        round(min(total[i] for i in stretch), 4),
                        round(max(total[i] for i in stretch), 4),
                    ],
                }
            out.append(
                rec(
                    "C4",
                    example,
                    f"{direction}: largest share over the four places, layers 1 to 26",
                    rounded(largest),
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C4",
                    example,
                    f"{direction}: place with the largest share, layers 1 to 26",
                    where,
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C4",
                    example,
                    f"{direction}: layers in which no place restores half",
                    [i for i, v in enumerate(largest, 1) if v < 0.5],
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C4",
                    example,
                    f"{direction}: longest run of such layers (length, first, last)",
                    list(run),
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C4",
                    example,
                    f"{direction}: sum of the shares of whole term, words after it and last word, layers 1 to 26",
                    rounded(total),
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C4",
                    example,
                    f"{direction}: share at the words after the term, layers 1 to 26",
                    rounded(table["after"]),
                    line,
                    None,
                    source,
                )
            )
    sources = "raw/inside-a-*.json, raw/inside-b-stroke.json"
    count = sum(runs[e][0] >= 3 for e in SIX)
    out.append(
        rec(
            "C4",
            None,
            "number of the six with at least 3 successive layers without a place at one half (medical into everyday), and the longest runs",
            [count, {e: runs[e] for e in SIX}],
            line,
            count >= 3,
            sources,
        )
    )
    for direction, by_line in other_lines.items():
        for x, lengths in by_line.items():
            six = {e: lengths[e] for e in SIX}
            out.append(
                rec(
                    "C4",
                    None,
                    f"{direction}: line at {x} in place of one half: number of the six with at least 3 successive layers below it, and the longest runs",
                    [sum(v >= 3 for v in six.values()), six],
                    line,
                    None,
                    sources,
                )
            )
    out.append(
        rec(
            "C4",
            None,
            "inside these runs (medical into everyday): smallest and largest value of the largest single share, and of the sum of the shares at the whole term, the words after it and the last word",
            spread,
            line,
            None,
            sources,
        )
    )
    out.append(
        rec(
            "C4",
            None,
            "the same for everyday into medical",
            [sum(runs_back[e][0] >= 3 for e in SIX), {e: runs_back[e] for e in SIX}],
            line,
            None,
            sources,
        )
    )
    return out


def test_c10(examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """How large is the largest movement in the contrasts when it is not divided by the gap?"""
    out: list[Record] = []
    line = "largest movement below 1.0 in the contrast that patching fails"
    for example in [*CONTRASTS, *SIX, *OTHERS]:
        data, source = examples[example]
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
        seen = verdict(data, lo)
        moves: dict[str, list[Any]] = {}
        for direction in ("medical>everyday", "everyday>medical", "unrelated>everyday", "sentence>everyday"):
            base = lo["medical"] if direction == "everyday>medical" else lo["everyday"]
            best = max(
                (
                    (abs(value - base), value - base, place, layer)
                    for place in PLACES
                    for layer, value in enumerate(curve(data, direction, place), 1)
                ),
                key=lambda x: x[0],
            )
            moves[direction] = [round(best[1], 4), best[2], best[3]]
        if example in CONTRASTS:
            fails = seen["verdict"] == "supports"
            out.append(
                rec(
                    "C10",
                    example,
                    "G, and verdict by the rule for changes (a contrast fails when the verdict is supports)",
                    [round(lo["medical"] - lo["everyday"], 4), seen],
                    line,
                    None,
                    source,
                )
            )
            hurts = abs(moves["medical>everyday"][0]) < 1.0 if fails else None
            out.append(
                rec(
                    "C10",
                    example,
                    "largest movement of LO by a copy of the medical term's sentence into E (movement, place, layer)",
                    moves["medical>everyday"],
                    line,
                    hurts,
                    source,
                    "any copy is read as any place and layer of the copy that the rule scores" if fails else False,
                )
            )
        out.append(
            rec(
                "C10",
                example,
                "largest movement of LO by direction (movement, place, layer)",
                moves,
                line,
                None,
                source,
            )
        )
        out.append(
            rec(
                "C10",
                example,
                "leading word after every medical copy into E, all places and layers",
                sorted({w for place in PLACES for w in leading(data, "medical>everyday", place)}),
                line,
                None,
                source,
            )
        )
    return out


def rec(
    test: str,
    example: str | None,
    what: str,
    value: Any,
    threshold: str,
    hurts: bool | None,
    source: str,
    changed: str | bool = False,
) -> Record:
    """Build one record of results.json."""
    return {
        "test": test,
        "example": example,
        "what": what,
        "value": value,
        "threshold": threshold,
        "hurts": hurts,
        "changed": changed,
        "source": source,
    }


def save(folder: Path, records: list[Record], tests: set[str]) -> None:
    """Replace the records of ``tests`` in results.json and keep the others."""
    path = folder / "results.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    kept = [record for record in old if record["test"] not in tests]
    merged = sorted([*kept, *records], key=lambda record: int(record["test"][1:]))
    path.write_text(
        "[\n" + ",\n".join(json.dumps(record, ensure_ascii=False) for record in merged) + "\n]\n", encoding="utf-8"
    )


def main() -> None:
    """Read the data, run the five tests and save the records."""
    blind, folder = Path(sys.argv[1]), Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    examples = {example: load(blind, example) for example in EXAMPLES}
    for example, (data, _) in examples.items():
        check_raw(data, example)
    records = [record for test in (test_c1, test_c2, test_c3, test_c4, test_c10) for record in test(examples)]
    save(folder, records, TESTS)
    for record in records:
        if record["example"] is None or record["hurts"] is not None:
            print(
                record["test"],
                record["example"],
                "|",
                record["what"],
                "|",
                record["value"],
                "| hurts:",
                record["hurts"],
            )


if __name__ == "__main__":
    main()
