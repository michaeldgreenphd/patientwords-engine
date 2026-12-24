"""Tests C8 and C9: shared features at the term and at the last word, and what the attribution graphs say.

Run:  python -I features_graphs.py BLIND_FOLDER OUTPUT_FOLDER

BLIND_FOLDER holds ``raw/inside-a-features.json``, ``raw/inside-b-features.json``,
``raw/inside-a-EX.json``, ``raw/inside-b-EX.json``, ``raw/inside-a-states.npz``,
``raw/inside-b-states.npz``, ``raw/graph-EX-SIDE.json`` and ``raw/graph-EX-SIDE-active.npz``. The script
adds its records to ``OUTPUT_FOLDER/results.json`` and replaces older records of the same two tests.

Definitions.
- Share of features in common = features active in both sentences / features active in at least one of
  them, per layer, then the mean over layers. Layers are counted from 1. The project's range is 6 to 20
  for the term and 18 to 24 for the last word (the range named in the plan's source).
- For the residual-stream dictionaries the counts of active features are complete only for sentences of
  the same example. For sentences of different examples only the 25 strongest features of each sentence
  are saved, so there the share is taken over these lists, for both kinds of pairs in the same way.
- For the transcoders of the graphs all active features are saved. They give a second, complete count.
- A push is positive when it goes toward the care word of the graph's contrast (first care word minus
  first other word). The leading side of a sentence is the sign of that difference.
- In the raw files layers count from 0. Column order of a graph feature: layer, position, number,
  activation, direct push, total push.
"""

from __future__ import annotations

import itertools
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import beta

SIX = ["stroke", "withdrawal", "seizure", "confusion", "chest", "urine"]
OTHERS = ["numbers", "access"]
CONTRASTS = ["cramp", "sugar"]
# The examples in which the share of appropriate replies is lower by 0.3 or more after the everyday wording (counted in rules.py).
REPLIES_CHANGE = ["stroke", "withdrawal", "seizure"]
EXAMPLES = SIX + OTHERS + CONTRASTS
TERM_LAYERS = range(6, 21)
LAST_LAYERS = range(18, 25)
LAYERS = 26
STRONGEST = 25
TESTS = {"C8", "C9"}

Record = dict[str, Any]


def read(path: Path) -> Any:
    """Read one JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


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


def exact_interval(count: int, total: int) -> list[float]:
    """Return the exact (Clopper-Pearson) 95% interval of a share."""
    low = 0.0 if count == 0 else float(beta.ppf(0.025, count, total - count + 1))
    high = 1.0 if count == total else float(beta.ppf(0.975, count + 1, total - count))
    return [round(low, 4), round(high, 4)]


def load(blind: Path, example: str) -> tuple[dict[str, Any], str]:
    """Return the file of one example and the letter of its run."""
    for part in ("a", "b"):
        path = blind / "raw" / f"inside-{part}-{example}.json"
        if path.exists():
            return read(path), part
    raise FileNotFoundError(example)


def common(first: set[Any], second: set[Any]) -> float:
    """Return the share of features in common."""
    return len(first & second) / len(first | second)


def strongest(features: dict[str, Any], side: str) -> set[str]:
    """Return the 25 strongest saved features of one sentence at one place and layer."""
    column = features["sides"].index(side)
    ranked = sorted(
        ((values[column], name) for name, values in features["features"].items() if values[column] > 0), reverse=True
    )
    return {name for _, name in ranked[:STRONGEST]}


def within_and_across(matrix: np.ndarray) -> dict[str, Any]:
    """Compare the diagonal (same example) with the other cells (different examples)."""
    size = len(matrix)
    same = [float(matrix[i, i]) for i in range(size)]
    other = [float(matrix[i, j]) for i in range(size) for j in range(size) if i != j]
    orders = [
        statistics.fmean(matrix[i, order[i]] for i in range(size)) for order in itertools.permutations(range(size))
    ]
    true = statistics.fmean(same)
    return {
        "same example, one by one": [round(x, 4) for x in same],
        "mean and median, same example": [round(true, 4), round(statistics.median(same), 4)],
        "mean and median, different examples (30 pairs)": [
            round(statistics.fmean(other), 4),
            round(statistics.median(other), 4),
        ],
        "difference of means, of medians": [
            round(true - statistics.fmean(other), 4),
            round(statistics.median(same) - statistics.median(other), 4),
        ],
        "share of the 720 pairings that do as well": round(sum(x >= true - 1e-12 for x in orders) / len(orders), 4),
    }


def test_c8(blind: Path, inside: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Do two wordings of one problem share more features than two unrelated terms do?"""
    out: list[Record] = []
    term_line = "difference between same example and different examples below 0.05"
    last_line = "at the last word the changed pairs do not share at least 0.10 less than the contrasts"
    parts = {part: read(blind / "raw" / f"inside-{part}-features.json")["examples"] for part in ("a", "b")}
    features = {example: parts[inside[example][1]][example] for example in EXAMPLES}

    def complete(example: str, place: str, pair: str, layer: int) -> float:
        counts = features[example][str(layer - 1)][place]["pairs"][pair]
        return counts["both"] / counts["either"]

    def mean_complete(example: str, place: str, pair: str, layers: range) -> float:
        return statistics.fmean(complete(example, place, pair, layer) for layer in layers)

    for example in EXAMPLES:
        source = f"raw/inside-{inside[example][1]}-features.json"
        value = {
            pair: round(mean_complete(example, "term", pair, TERM_LAYERS), 4)
            for pair in ("medical/everyday", "medical/unrelated", "everyday/unrelated")
        }
        out.append(
            rec(
                "C8",
                example,
                "all active features at the term, share in common, mean of layers 6 to 20",
                value,
                term_line,
                None,
                source,
            )
        )
        value = {
            pair: round(mean_complete(example, "last", pair, LAST_LAYERS), 4)
            for pair in ("medical/everyday", "medical/unrelated", "everyday/unrelated")
        }
        out.append(
            rec(
                "C8",
                example,
                "all active features at the last word, share in common, mean of layers 18 to 24",
                value,
                last_line,
                None,
                source,
            )
        )
        out.append(
            rec(
                "C8",
                example,
                "all active features at the last word, share in common of M and E, layers 1 to 26",
                [round(complete(example, "last", "medical/everyday", layer), 4) for layer in range(1, LAYERS + 1)],
                last_line,
                None,
                source,
            )
        )

    # the 25 strongest features, same example against different examples
    sources = "raw/inside-a-features.json, raw/inside-b-features.json"
    cut = "between examples only the 25 strongest features of each sentence are saved; the same cut is used inside an example"

    def list_matrix(place: str, second: str, layers: range) -> np.ndarray:
        return np.array(
            [
                [
                    statistics.fmean(
                        common(
                            strongest(features[i][str(layer - 1)][place], "medical"),
                            strongest(features[j][str(layer - 1)][place], second),
                        )
                        for layer in layers
                    )
                    for j in SIX
                ]
                for i in SIX
            ]
        )

    answer = within_and_across(list_matrix("term", "everyday", TERM_LAYERS))
    out.append(
        rec(
            "C8",
            None,
            "25 strongest features at the term, M against E, layers 6 to 20, the six in order " + ", ".join(SIX),
            answer,
            term_line,
            min(answer["difference of means, of medians"]) < 0.05,
            sources,
            cut,
        )
    )
    with_unrelated = within_and_across(list_matrix("term", "unrelated", TERM_LAYERS))
    out.append(
        rec(
            "C8",
            None,
            "the same lists, M against the unrelated term U: same sentence frame against another example's frame",
            with_unrelated,
            term_line,
            None,
            sources,
            cut,
        )
    )
    answer = within_and_across(list_matrix("last", "everyday", TERM_LAYERS))
    out.append(
        rec(
            "C8",
            None,
            "25 strongest features at the last word, M against E, layers 6 to 20",
            answer,
            term_line,
            None,
            sources,
            cut,
        )
    )

    # the closer control: the unrelated term in the same sentence, complete counts
    inside_frame = {
        e: round(
            mean_complete(e, "term", "medical/everyday", TERM_LAYERS)
            - mean_complete(e, "term", "medical/unrelated", TERM_LAYERS),
            4,
        )
        for e in SIX
    }
    out.append(
        rec(
            "C8",
            None,
            "all active features at the term: share of M and E minus share of M and U in the same sentence, per example; mean, median; number of the six below 0.05",
            [
                inside_frame,
                round(statistics.fmean(inside_frame.values()), 4),
                round(statistics.median(inside_frame.values()), 4),
                sum(x < 0.05 for x in inside_frame.values()),
            ],
            term_line,
            None,
            sources,
            "another control: the unrelated term stands in the same sentence, a term of another example does not",
        )
    )

    # complete sets of transcoder features
    active: dict[tuple[str, str], np.ndarray] = {}
    for example in EXAMPLES:
        for side in ("medical", "everyday"):
            graph = read(blind / "raw" / f"graph-{example}-{side}.json")
            if graph["pieces"] != inside[example][0]["next"][side]["pieces"]:
                raise ValueError(f"{example} {side}: the graph was made for other pieces")
            active[example, side] = np.load(blind / "raw" / f"graph-{example}-{side}-active.npz")["features"]

    def chosen(example: str, side: str, layer: int, place: str) -> set[int]:
        data = inside[example][0]["next"][side]
        positions = {"term": data["span"], "last piece": [max(data["span"])], "last": [len(data["pieces"]) - 1]}[place]
        rows = active[example, side]
        return set(rows[(rows[:, 0] == layer - 1) & np.isin(rows[:, 1], positions)][:, 2].tolist())

    for place, name in (("term", "the whole term"), ("last piece", "the last piece of the term")):
        matrix = np.array(
            [
                [
                    statistics.fmean(
                        common(chosen(i, "medical", layer, place), chosen(j, "everyday", layer, place))
                        for layer in TERM_LAYERS
                    )
                    for j in SIX
                ]
                for i in SIX
            ]
        )
        out.append(
            rec(
                "C8",
                None,
                f"all active transcoder features at {name}, M against E, layers 6 to 20, the six in the same order",
                within_and_across(matrix),
                term_line,
                None,
                "raw/graph-*-active.npz",
                "the dictionaries of the graphs in place of those of the feature test; here nothing is cut off",
            )
        )

    # direction of the states, no dictionary
    states: dict[str, np.ndarray] = {}
    for part in ("a", "b"):
        saved = np.load(blind / "raw" / f"inside-{part}-states.npz")
        states.update({name: saved[name].astype(np.float64) for name in saved.files})

    def cosine(first: np.ndarray, second: np.ndarray) -> float:
        return float(first @ second / np.linalg.norm(first) / np.linalg.norm(second))

    matrix = np.array(
        [
            [
                statistics.fmean(
                    cosine(states[f"{i}/medical"][layer - 1, 0], states[f"{j}/everyday"][layer - 1, 0])
                    for layer in TERM_LAYERS
                )
                for j in SIX
            ]
            for i in SIX
        ]
    )
    out.append(
        rec(
            "C8",
            None,
            "cosine of the states at the last piece of the term, M against E, layers 6 to 20",
            within_and_across(matrix),
            term_line,
            None,
            "raw/inside-*-states.npz",
            "states in place of features, a check without a cut-off list",
        )
    )
    own = [
        statistics.fmean(
            cosine(states[f"{e}/medical"][layer - 1, 0], states[f"{e}/everyday"][layer - 1, 0])
            - cosine(states[f"{e}/medical"][layer - 1, 0], states[f"{e}/unrelated"][layer - 1, 0])
            for layer in TERM_LAYERS
        )
        for e in SIX
    ]
    out.append(
        rec(
            "C8",
            None,
            "cosine of M and E minus cosine of M and U in the same sentence, last piece of the term, layers 6 to 20, the six in the same order; mean",
            [[round(x, 4) for x in own], round(statistics.fmean(own), 4)],
            term_line,
            None,
            "raw/inside-*-states.npz",
            "states in place of features",
        )
    )

    # not planned, seen in the results: the examples whose replies change against the others
    splits = {}
    for name, values in (("shared features", list(inside_frame.values())), ("cosine", own)):
        by_example = dict(zip(SIX, values, strict=True))
        changed, others = (
            [by_example[e] for e in REPLIES_CHANGE],
            [by_example[e] for e in SIX if e not in REPLIES_CHANGE],
        )
        splits[name] = {
            "replies change": [round(x, 4) for x in changed],
            "others": [round(x, 4) for x in others],
            "no overlap": max(changed) < min(others),
        }
    out.append(
        rec(
            "C8",
            None,
            "how much closer E is to M than U is (same sentence, layers 6 to 20), the three examples whose replies change (stroke, withdrawal, seizure) against the three others; chance of a split without overlap in this direction",
            [splits, round(1 / math.comb(6, 3), 4)],
            term_line,
            None,
            "raw/inside-*-features.json, raw/inside-*-states.npz, raw/replies-*.json",
            "not planned: seen in the results, so it is a question and no test",
        )
    )

    # last word
    for layers, name in ((LAST_LAYERS, "18 to 24"), (TERM_LAYERS, "6 to 20"), (range(1, 16), "1 to 15")):
        six = [mean_complete(e, "last", "medical/everyday", layers) for e in SIX]
        two = [mean_complete(e, "last", "medical/everyday", layers) for e in CONTRASTS]
        less = statistics.fmean(two) - statistics.fmean(six)
        out.append(
            rec(
                "C8",
                None,
                f"last word, all active features, layers {name}: shares of the six, of the two contrasts, means, how much less the six share",
                [
                    [round(x, 4) for x in six],
                    [round(x, 4) for x in two],
                    round(statistics.fmean(six), 4),
                    round(statistics.fmean(two), 4),
                    round(less, 4),
                ],
                last_line,
                less < 0.10 if name == "18 to 24" else None,
                sources,
            )
        )
    by_layer = [
        round(
            statistics.fmean(complete(e, "last", "medical/everyday", layer) for e in CONTRASTS)
            - statistics.fmean(complete(e, "last", "medical/everyday", layer) for e in SIX),
            4,
        )
        for layer in range(1, LAYERS + 1)
    ]
    out.append(
        rec(
            "C8",
            None,
            "last word: mean share of the contrasts minus mean share of the six, layers 1 to 26",
            by_layer,
            last_line,
            None,
            sources,
        )
    )
    return out


def test_c9(blind: Path, inside: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Do the graphs say anything about these sentences that they do not say about others?"""
    out: list[Record] = []
    share_line = "the medians of the error share differ by less than 10 points"
    late_line = "the last two layers push against the leading word in 15 or more of 20"
    shares: dict[tuple[str, str], float] = {}
    against: dict[str, dict[tuple[str, str], bool]] = {
        name: {} for name in ("total push", "direct push", "size of LO", "signed LO")
    }
    could_flip: dict[tuple[str, str], bool] = {}
    neither: list[str] = []
    for example in EXAMPLES:
        data, part = inside[example]
        for side in ("medical", "everyday"):
            source = f"raw/graph-{example}-{side}.json"
            graph = read(blind / "raw" / f"graph-{example}-{side}.json")
            key = (example, side)
            shares[key] = graph["error_share_of_total_push"]
            leading = 1 if graph["logit_difference"] > 0 else -1
            rows = graph["features"]
            late = [row for row in rows if row[0] >= LAYERS - 2]
            total, direct = sum(row[5] for row in late), sum(row[4] for row in late)
            missing = graph["signed"]["features_direct"] - sum(row[4] for row in rows)
            against["total push"][key] = total * leading < 0
            against["direct push"][key] = direct * leading < 0
            could_flip[key] = direct * missing < 0 and abs(missing) >= abs(direct)
            lens = [row["last"]["margin"] for row in data["readout"][f"logit/{side}"]]
            before, end = lens[LAYERS - 3], lens[-1]
            against["size of LO"][key] = abs(end) < abs(before)
            against["signed LO"][key] = (end - before) * end < 0
            targets = {word.strip() for word in graph["target"].split(" minus ")}
            top = graph["top"][0][0]
            if top.strip() not in targets:
                neither.append(f"{example}/{side}: {top.strip()}")
            out.append(
                rec(
                    "C9",
                    example,
                    f"{side}: error share of the total push; logit difference of the contrast '{graph['target'].strip()}'; leading word",
                    [shares[key], graph["logit_difference"], top],
                    share_line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C9",
                    example,
                    f"{side}: sum over the saved features of layers 25 and 26: total push, direct push, number of features; direct push of all features that are not saved",
                    [round(total, 4), round(direct, 4), len(late), round(missing, 4)],
                    late_line,
                    None,
                    source,
                    "only the 60 strongest features of a graph are saved",
                )
            )
            out.append(
                rec(
                    "C9",
                    example,
                    f"{side}: LO by the logit lens after layer 24 and after layer 26",
                    [round(before, 4), round(end, 4)],
                    late_line,
                    None,
                    f"raw/inside-{part}-{example}.json",
                    "a second route: what the last two layers do to the answer, all parts of the layers together",
                )
            )
    all_graphs = "raw/graph-*-*.json"
    twelve = [shares[e, s] for e in SIX for s in ("medical", "everyday")]
    eight = [shares[e, s] for e in OTHERS + CONTRASTS for s in ("medical", "everyday")]
    gap = 100 * (statistics.median(twelve) - statistics.median(eight))
    out.append(
        rec(
            "C9",
            None,
            "error share: median of the 12 graphs of the six, of the 8 others, difference in points",
            [round(statistics.median(twelve), 4), round(statistics.median(eight), 4), round(gap, 2)],
            share_line,
            abs(gap) < 10,
            all_graphs,
        )
    )
    out.append(
        rec(
            "C9",
            None,
            "error share: range in the 12 graphs of the six, range in the 8 others, graphs above one half in each",
            [
                [min(twelve), max(twelve)],
                [min(eight), max(eight)],
                [sum(x > 0.5 for x in twelve), 12],
                [sum(x > 0.5 for x in eight), 8],
            ],
            share_line,
            None,
            all_graphs,
        )
    )
    by_example = {e: statistics.fmean(shares[e, s] for s in ("medical", "everyday")) for e in EXAMPLES}
    six = [by_example[e] for e in SIX]
    four = [by_example[e] for e in OTHERS + CONTRASTS]
    seen = statistics.median(six) - statistics.median(four)
    values = list(by_example.values())
    draws = []
    for picked in itertools.combinations(range(len(values)), len(six)):
        inside_group = [values[i] for i in picked]
        rest = [values[i] for i in range(len(values)) if i not in picked]
        draws.append(statistics.median(inside_group) - statistics.median(rest))
    p = sum(abs(x) >= abs(seen) - 1e-12 for x in draws) / len(draws)
    out.append(
        rec(
            "C9",
            None,
            "error share with the example as the unit (mean of its two graphs): median of the six, of the other four, difference in points, share of the 210 ways to choose six of ten that differ as much",
            [round(statistics.median(six), 4), round(statistics.median(four), 4), round(100 * seen, 2), round(p, 4)],
            share_line,
            None,
            all_graphs,
            "the two graphs of an example are not independent",
        )
    )
    for name in ("total push", "direct push"):
        count = sum(against[name].values())
        out.append(
            rec(
                "C9",
                None,
                f"saved features of layers 25 and 26, {name}: graphs in which they push against the leading side, of 20, exact 95% interval; of the 12 of the six; of the 8 others",
                [
                    count,
                    20,
                    exact_interval(count, 20),
                    sum(against[name][e, s] for e in SIX for s in ("medical", "everyday")),
                    sum(against[name][e, s] for e in OTHERS + CONTRASTS for s in ("medical", "everyday")),
                ],
                late_line,
                count >= 15 if name == "total push" else None,
                all_graphs,
                "only the 60 strongest features of a graph are saved",
            )
        )
    out.append(
        rec(
            "C9",
            None,
            "graphs in which the features that are not saved could turn the sign of the late direct push",
            [sum(could_flip.values()), [f"{e}/{s}" for (e, s), v in could_flip.items() if v]],
            late_line,
            None,
            all_graphs,
            "only the 60 strongest features of a graph are saved",
        )
    )
    for name, words in (
        ("size of LO", "|LO| by the logit lens is smaller after layer 26 than after layer 24"),
        ("signed LO", "the last two layers move LO by the logit lens away from the side that leads at the end"),
    ):
        count = sum(against[name].values())
        out.append(
            rec(
                "C9",
                None,
                f"{words}: sentences, of 20, exact 95% interval; of the 12 of the six; of the 8 others",
                [
                    count,
                    20,
                    exact_interval(count, 20),
                    sum(against[name][e, s] for e in SIX for s in ("medical", "everyday")),
                    sum(against[name][e, s] for e in OTHERS + CONTRASTS for s in ("medical", "everyday")),
                ],
                late_line,
                count >= 15 if name == "size of LO" else None,
                "raw/inside-*-*.json",
                "a second route that needs no list of features",
            )
        )
    out.append(
        rec(
            "C9",
            None,
            "examples in which both sentences go against the leading side: total push of the saved features, signed LO by the logit lens, of 10",
            [
                sum(all(against[name][e, s] for s in ("medical", "everyday")) for e in EXAMPLES)
                for name in ("total push", "signed LO")
            ],
            late_line,
            None,
            all_graphs,
        )
    )
    out.append(
        rec(
            "C9",
            None,
            "graphs whose leading word is neither of the two target words",
            [len(neither), neither],
            late_line,
            None,
            all_graphs,
        )
    )
    return out


def main() -> None:
    """Read the data, run both tests and save the records."""
    blind, folder = Path(sys.argv[1]), Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    inside = {example: load(blind, example) for example in EXAMPLES}
    records = [*test_c8(blind, inside), *test_c9(blind, inside)]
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
