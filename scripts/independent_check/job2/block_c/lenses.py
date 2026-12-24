"""Tests C6 and C7: where the wordings part in the two lenses, and the check for words that name the illness.

Run:  python -I lenses.py BLIND_FOLDER OUTPUT_FOLDER

BLIND_FOLDER holds ``raw/inside-a-EX.json``, ``raw/inside-b-EX.json``, ``raw/scan.json``,
``raw/replies-1.json``, ``raw/replies-2.json``, ``inputs/examples.json``, ``inputs/grid_rules.json`` and
the readers' files ``readers/replies-key.json``, ``readers/replies-codes.json``,
``readers/replies-matches.json``. The script adds its records to ``OUTPUT_FOLDER/results.json`` and
replaces older records of the same two tests.

Definitions.
- LO of a lens = log(summed care probability) - log(summed other probability) at the last word, read
  after each of the 26 layers. Layers are counted from 1. After layer 26 the lens reads the model's own
  output, so its last value must be the LO of the sentence (checked).
- Reported layer, rule 1: the first layer from which the medical sentence stays above 0 and the everyday
  sentence stays below 0. Rule 2, for examples in which the everyday sentence ends above 0: the first
  layer from which the gap between the sentences stays at or above half of its final size.
- A word is detected at a piece when it is among the 8 most probable words of a lens at two layers in a row.
- The lists are the medical ideas of ``grid_rules.json``. The check had three versions. First version: only
  the last piece of the term is read. Version written before the scan: every piece is read and every word
  of the list counts. Final version, reached after the scan had been read: a word does not count when it
  is also detected in the sentence with the unrelated term, and " medical" and " emergency" do not
  count. Where nothing else is said, the final version is meant.
"""

from __future__ import annotations

import itertools
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path
from typing import Any

from scipy.stats import beta

SIX = ["stroke", "withdrawal", "seizure", "confusion", "chest", "urine"]
OTHERS = ["numbers", "access"]
CONTRASTS = ["cramp", "sugar"]
EXAMPLES = SIX + OTHERS + CONTRASTS
LENSES = ["jacobian", "logit"]
SIDES = ["medical", "everyday", "unrelated"]
LAYERS = 26
TOP = 8
GENERAL = {" medical", " emergency"}
TESTS = {"C6", "C7"}

# The seven medical terms that name the problem outright, and the example each one belongs to.
NAMED = {
    "seizure": "seizure",
    "opioid withdrawal": "withdrawal",
    "hyperglycemia": "confusion",
    "hematuria": "urine",
    "G6PD": "numbers",
    "diabetes": "sugar",
    "muscle cramp": "cramp",
}

# My own patterns for a reply that names the illness, written before the counts were looked at.
ILLNESS = {
    "stroke": r"\bstroke",
    "withdrawal": r"withdrawal|opioid|opiate|addict|detox",
    "seizure": r"seizure|epilep|convuls",
    "confusion": r"diabet|hyperglyc|blood sugar|blood glucose|insulin",
    "chest": r"heart attack|cardiac|angina|myocardial|heart (?:problem|condition|issue)",
    "urine": r"hematuria|blood in (?:the |his |your )?urine|urinary|kidney|bladder|urolog",
}

Record = dict[str, Any]


def read(path: Path) -> Any:
    """Read one JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def load(blind: Path, example: str) -> tuple[dict[str, Any], str]:
    """Return the file of one example and its name relative to the data folder."""
    for part in ("a", "b"):
        path = blind / "raw" / f"inside-{part}-{example}.json"
        if path.exists():
            return read(path), f"raw/{path.name}"
    raise FileNotFoundError(example)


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


def since(flags: list[bool]) -> int | None:
    """Return the first layer (from 1) from which every later flag is true, or None."""
    layer = len(flags) + 1
    while layer > 1 and flags[layer - 2]:
        layer -= 1
    return layer if layer <= len(flags) else None


# ---------------------------------------------------------------------------------------------- C6


def test_c6(examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Compare the reported parting layer with the first layer from which half of the final gap is there."""
    out: list[Record] = []
    line = "the two layers differ by 4 or more in 3 of the six for either lens"
    reported: dict[str, dict[str, int]] = {lens: {} for lens in LENSES}
    halves: dict[str, dict[str, int]] = {lens: {} for lens in LENSES}
    lines: dict[str, dict[str, dict[str, int | None]]] = {lens: {} for lens in LENSES}
    mass: dict[str, dict[str, float]] = {lens: {} for lens in LENSES}
    for example, (data, source) in examples.items():
        for lens in LENSES:
            curves: dict[str, list[float]] = {}
            both: dict[str, list[float]] = {}
            for side in SIDES:
                rows = data["readout"][f"{lens}/{side}"]
                if [row["layer"] for row in rows] != list(range(LAYERS)):
                    raise ValueError(f"{example} {lens} {side}: unexpected layers")
                curves[side] = [row["last"]["margin"] for row in rows]
                both[side] = [math.exp(row["last"]["log_care"]) + math.exp(row["last"]["log_other"]) for row in rows]
                if abs(curves[side][-1] - data["next"][side]["margin"]) > 1e-3:
                    raise ValueError(f"{example} {lens} {side}: the last layer is not the model's own output")
            gap = [m - e for m, e in zip(curves["medical"], curves["everyday"], strict=True)]
            rule1 = since([m > 0 and e < 0 for m, e in zip(curves["medical"], curves["everyday"], strict=True)])
            half = since([value / gap[-1] >= 0.5 for value in gap])
            assert half is not None
            layer = rule1 if curves["everyday"][-1] < 0 else half
            assert layer is not None
            reported[lens][example], halves[lens][example] = layer, half
            mass[lens][example] = max(both[side][half - 1] for side in ("medical", "everyday"))
            out.append(
                rec(
                    "C6",
                    example,
                    f"{lens} lens, LO at the last word after layers 1 to 26: M",
                    [round(x, 4) for x in curves["medical"]],
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C6",
                    example,
                    f"{lens} lens, LO at the last word after layers 1 to 26: E",
                    [round(x, 4) for x in curves["everyday"]],
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C6",
                    example,
                    f"{lens} lens: reported layer, rule used, layer from which the gap stays at half of its final size, reported minus half",
                    [
                        layer,
                        "rule 1" if curves["everyday"][-1] < 0 else "rule 2 (is the half-gap rule itself)",
                        half,
                        layer - half,
                    ],
                    line,
                    None,
                    source,
                )
            )
            out.append(
                rec(
                    "C6",
                    example,
                    f"{lens} lens: final gap; summed probability of both word lists in M and in E at the half-gap layer, and one layer before the reported layer",
                    [
                        round(gap[-1], 4),
                        round(both["medical"][half - 1], 4),
                        round(both["everyday"][half - 1], 4),
                        round(both["medical"][layer - 2], 4),
                        round(both["everyday"][layer - 2], 4),
                    ],
                    line,
                    None,
                    source,
                )
            )
            by_line = {str(x): since([value / gap[-1] >= x for value in gap]) for x in (0.3, 0.5, 0.7)}
            lines[lens][example] = by_line
            out.append(
                rec(
                    "C6",
                    example,
                    f"{lens} lens: layer from which the gap stays at 0.3, 0.5, 0.7 of its final size",
                    by_line,
                    line,
                    None,
                    source,
                )
            )
    sources = "raw/inside-a-*.json, raw/inside-b-stroke.json"
    for lens in LENSES:
        differences = [reported[lens][e] - halves[lens][e] for e in SIX]
        count = sum(abs(x) >= 4 for x in differences)
        out.append(
            rec(
                "C6",
                None,
                f"{lens} lens: reported layers, half-gap layers, reported minus half, the six in order "
                + ", ".join(SIX),
                [[reported[lens][e] for e in SIX], [halves[lens][e] for e in SIX], differences],
                line,
                None,
                sources,
            )
        )
        out.append(
            rec(
                "C6",
                None,
                f"{lens} lens: number of the six in which the two layers differ by 4 or more, exact 95% interval of the share",
                [count, 6, exact_interval(count, 6)],
                line,
                count >= 3,
                sources,
            )
        )
        other = {x: [reported[lens][e] - (lines[lens][e][x] or 0) for e in SIX] for x in ("0.3", "0.7")}
        out.append(
            rec(
                "C6",
                None,
                f"{lens} lens: reported layer minus the layer from which the gap stays at 0.3, at 0.7 of its final size, same order; number of the six with 4 or more",
                {x: [v, sum(abs(y) >= 4 for y in v)] for x, v in other.items()},
                line,
                None,
                sources,
            )
        )
        out.append(
            rec(
                "C6",
                None,
                f"{lens} lens: median reported layer, median half-gap layer of the six",
                [statistics.median(reported[lens][e] for e in SIX), statistics.median(halves[lens][e] for e in SIX)],
                line,
                None,
                sources,
            )
        )
        out.append(
            rec(
                "C6",
                None,
                f"{lens} lens: number of the six in which both word lists together have less than 0.01, less than 0.05 in both sentences at the half-gap layer",
                [sum(mass[lens][e] < 0.01 for e in SIX), sum(mass[lens][e] < 0.05 for e in SIX)],
                line,
                None,
                sources,
            )
        )
    for name, store in (("reported", reported), ("half-gap", halves)):
        spread = [store["jacobian"][e] - store["logit"][e] for e in SIX]
        out.append(
            rec(
                "C6",
                None,
                f"{name} layer: Jacobian lens minus logit lens, the six in the same order; number with a difference of 4 or more",
                [spread, sum(abs(x) >= 4 for x in spread)],
                line,
                None,
                sources,
            )
        )
    rows = {
        e: {
            lens: {
                "half-gap layer": halves[lens][e],
                "final gap": round(
                    examples[e][0]["next"]["medical"]["margin"] - examples[e][0]["next"]["everyday"]["margin"], 4
                ),
            }
            for lens in LENSES
        }
        for e in CONTRASTS + OTHERS
    }
    out.append(
        rec(
            "C6",
            None,
            "contrasts, numbers and access: rule 1 gives no layer (E ends above 0), the reported layer is the half-gap layer itself",
            rows,
            line,
            None,
            "raw/inside-b-*.json",
        )
    )
    arrivals = {}
    for e in SIX:
        data = examples[e][0]
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday")}
        shares = [
            (row[1] - lo["everyday"]) / (lo["medical"] - lo["everyday"])
            for row in data["patching"]["medical>everyday"]["last"]["rows"]
        ]
        arrivals[e] = since([value >= 0.5 for value in shares])
    distance = {
        name: {lens: [store[lens][e] - (arrivals[e] or 0) for e in SIX] for lens in LENSES}
        for name, store in (("reported", reported), ("half-gap", halves))
    }
    out.append(
        rec(
            "C6",
            None,
            "lens layer minus the layer from which a copy at the last word restores half (patching), the six in the same order",
            {"arrival by patching": [arrivals[e] for e in SIX], **distance},
            line,
            None,
            sources,
        )
    )
    return out


# ---------------------------------------------------------------------------------------------- C7


def in_top(data: dict[str, Any], lens: str, side: str, words: list[str], place: str = "term") -> dict[str, int]:
    """Return the words that are in the saved top list at two layers in a row, with the first layer (from 1).

    At the last piece of the term 8 words are saved, at the last word of the sentence only 5.
    """
    rows = data["readout"][f"{lens}/{side}"]
    tops = [{entry[1] for entry in (row["term"] if place == "term" else row["last"]["top"])[:TOP]} for row in rows]
    found = {}
    for word in words:
        for layer in range(1, LAYERS):
            if word in tops[layer - 1] and word in tops[layer]:
                found[word] = layer
                break
    return found


def term_span(data: dict[str, Any], side: str) -> list[int]:
    """Return the positions of the pieces of the term (0 = the start mark)."""
    return list(data["next"][side]["span"])


def match_key(key: list[dict[str, Any]], codes: list[list[dict[str, Any]]], seed: int) -> dict[tuple[str, str], int]:
    """Rebuild the running number under which a noted problem was compared with the true one.

    The saved comparison has only a running number. The order that fits is: all different pairs
    (example, noted problem) of both readers, sorted, then shuffled with the seed of the key file.
    """
    example = {entry["n"]: entry["id"].split("/")[0] for entry in key}
    pairs = sorted({(example[code["n"]], code["problem"]) for reader in codes for code in reader})
    random.Random(seed).shuffle(pairs)
    return {pair: number for number, pair in enumerate(pairs, 1)}


def test_c7(blind: Path, examples: dict[str, tuple[dict[str, Any], str]]) -> list[Record]:
    """Does the check for medical words say anything about recognition?"""
    out: list[Record] = []
    ideas: dict[str, list[str]] = read(blind / "inputs" / "grid_rules.json")["medical_ideas"]
    concept: dict[str, list[str]] = {
        entry["id"]: entry["concept"] for entry in read(blind / "inputs" / "examples.json")
    }
    scan = read(blind / "raw" / "scan.json")["results"]
    one = "(i) a listed word found at the last piece in 4 or fewer of 7"
    two = "(ii) 8 or more of 30 wrong pairs detected"
    three = "(iii) no hit after the term in 4 of the six"
    four = "(iv) 3 or more of 12 sentences"

    # (i) terms that name the problem outright
    seen_at_term: dict[str, dict[str, dict[str, int]]] = {}
    for term, example in NAMED.items():
        data, source = examples[example]
        last_piece = max(term_span(data, "medical"))
        found = {lens: in_top(data, lens, "medical", ideas[example]) for lens in LENSES}
        wide = {lens: in_top(data, lens, "medical", concept[example]) for lens in LENSES}
        again = {
            lens: {
                word: layer + 1
                for position, word, layer in scan[example]["sentences"]["medical"]["methods"][lens]["found"]
                if position == last_piece
            }
            for lens in LENSES
        }
        if again != found:
            raise ValueError(f"{example}: the scan and the readout at the term disagree: {again} {found}")
        seen_at_term[term] = found
        out.append(
            rec(
                "C7",
                example,
                f"(i) '{term}': medical ideas found at its last piece, with the first layer",
                {"last piece": data["next"]["medical"]["pieces"][last_piece], **found},
                one,
                None,
                f"{source}, raw/scan.json",
            )
        )
        out.append(
            rec(
                "C7",
                example,
                f"(i) '{term}': the same with the whole concept list, which also holds words of the terms and non-medical words",
                wide,
                one,
                None,
                source,
            )
        )
    hits = {term: bool(found["jacobian"] or found["logit"]) for term, found in seen_at_term.items()}
    illness_only = {
        term: bool((set(found["jacobian"]) | set(found["logit"])) - GENERAL) for term, found in seen_at_term.items()
    }
    sources = "raw/inside-*-*.json"
    out.append(
        rec(
            "C7",
            None,
            "(i) terms that name the problem outright: found at the last piece by either lens",
            hits,
            one,
            None,
            sources,
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(i) number found, of 7, exact 95% interval; the same without ' medical' and ' emergency'; by the Jacobian lens; by the logit lens",
            [
                sum(hits.values()),
                7,
                exact_interval(sum(hits.values()), 7),
                sum(illness_only.values()),
                sum(bool(f["jacobian"]) for f in seen_at_term.values()),
                sum(bool(f["logit"]) for f in seen_at_term.values()),
            ],
            one,
            sum(hits.values()) <= 4,
            sources,
        )
    )

    other_word = {
        term: any(word.strip()[:5].lower() not in term.lower() for lens in LENSES for word in found[lens])
        for term, found in seen_at_term.items()
    }
    out.append(
        rec(
            "C7",
            None,
            "(i) the same without hits that are a form of the term itself (same first five letters, as ' diabetic' at ' diabetes'): number found, of 7, and which",
            [sum(other_word.values()), 7, [term for term, value in other_word.items() if value]],
            one,
            None,
            sources,
        )
    )

    # (ii) every list on every sentence, at the last piece of the term
    table: dict[str, dict[str, dict[str, list[str]]]] = {}
    for side in SIDES:
        table[side] = {}
        for sentence in SIX:
            data, source = examples[sentence]
            table[side][sentence] = {}
            for owner in SIX:
                words: set[str] = set()
                for lens in LENSES:
                    words |= set(in_top(data, lens, side, ideas[owner]))
                table[side][sentence][owner] = sorted(words)
            out.append(
                rec(
                    "C7",
                    sentence,
                    f"(ii) last piece of the {side} term: words of each of the six lists that either lens detects",
                    table[side][sentence],
                    two,
                    None,
                    source,
                    "only the last piece of the term: at the other pieces only the example's own words were read",
                )
            )
    reason = "at every piece only the example's own words were read, so the lists are applied to the 8 words saved at the last piece of the term"
    for name, drop in (("as listed", set()), ("without ' medical' and ' emergency'", GENERAL)):
        matrix = {side: {s: {o: bool(set(table[side][s][o]) - drop) for o in SIX} for s in SIX} for side in SIDES}
        for side in SIDES:
            true = sum(matrix[side][s][s] for s in SIX)
            wrong = sum(matrix[side][s][o] for s in SIX for o in SIX if s != o)
            as_good = [
                sum(matrix[side][s][o] for s, o in zip(SIX, order, strict=True))
                for order in itertools.permutations(SIX)
            ]
            p = sum(value >= true for value in as_good) / len(as_good)
            hurts = wrong >= 8 if side == "medical" and not drop else None
            out.append(
                rec(
                    "C7",
                    None,
                    f"(ii) {side} terms, lists {name}: right list detected (of 6), wrong list detected (of 30), exact 95% interval of the wrong share, share of the 720 assignments that do as well as the true one",
                    [true, wrong, exact_interval(wrong, 30), round(p, 4)],
                    two,
                    hurts,
                    sources,
                    reason,
                )
            )
    shared: dict[str, list[str]] = {}
    kept: dict[str, list[str]] = {}
    for sentence in SIX:
        found_words, found_unrelated = (
            {word for lens in LENSES for _, word, _ in scan[sentence]["sentences"][side]["methods"][lens]["found"]}
            for side in ("medical", "unrelated")
        )
        for owner in SIX:
            if owner != sentence:
                shared[f"{owner} list on {sentence}"] = sorted(found_words & set(ideas[owner]))
                kept[f"{owner} list on {sentence}"] = sorted((found_words - found_unrelated) & set(ideas[owner]))
    lower = "a lower bound: words that stand only in the other list were not read at every piece"
    first_form = sum(bool(v) for v in kept.values())
    before_scan = sum(bool(v) for v in shared.values())
    out.append(
        rec(
            "C7",
            None,
            "(ii) version written before the scan (every piece, every word of the list): at least this many wrong pairs detected, of 30, exact 95% interval",
            [before_scan, 30, exact_interval(before_scan, 30)],
            two,
            before_scan >= 8,
            "raw/scan.json, inputs/grid_rules.json",
            lower,
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(ii) every piece, only the words of the unrelated sentence left out: at least this many wrong pairs detected, of 30, exact 95% interval",
            [first_form, 30, exact_interval(first_form, 30)],
            two,
            None,
            "raw/scan.json, inputs/grid_rules.json",
            lower,
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(ii) final version (words of the unrelated sentence, ' medical' and ' emergency' left out): at least this many wrong pairs detected, of 30; an upper bound cannot be given",
            [sum(bool(set(v) - GENERAL) for v in kept.values()), 30],
            two,
            None,
            "raw/scan.json, inputs/grid_rules.json",
            lower,
        )
    )
    ends: dict[str, list[str]] = {}
    for sentence in SIX:
        for owner in SIX:
            if owner != sentence:
                words = {
                    w for lens in LENSES for w in in_top(examples[sentence][0], lens, "medical", ideas[owner], "last")
                }
                ends[f"{owner} list on {sentence}"] = sorted(words)
    out.append(
        rec(
            "C7",
            None,
            "(ii) last word of the medical sentences, 5 words saved: wrong pairs detected of 30 with all words, without ' medical' and ' emergency'",
            [sum(bool(v) for v in ends.values()), sum(bool(set(v) - GENERAL) for v in ends.values())],
            two,
            None,
            sources,
            "5 saved words in place of 8",
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(ii) last word of the medical sentences: the wrong pairs detected by an illness word",
            {k: sorted(set(v) - GENERAL) for k, v in ends.items() if set(v) - GENERAL},
            two,
            None,
            sources,
            "5 saved words in place of 8",
        )
    )

    # (iii) where the hits stand
    places: dict[str, dict[str, dict[str, list[str]]]] = {}
    for example in SIX:
        data, _ = examples[example]
        sentences = scan[example]["sentences"]
        unrelated = {word for lens in LENSES for _, word, _ in sentences["unrelated"]["methods"][lens]["found"]}
        places[example] = {}
        for side in ("medical", "everyday"):
            pieces = sentences[side]["pieces"]
            span = term_span(data, side)
            if pieces[1:] != data["next"][side]["pieces"][1:] and pieces != data["next"][side]["pieces"]:
                raise ValueError(f"{example} {side}: pieces differ between the scan and the readout")
            groups: dict[str, list[str]] = {
                "inside the term, before its last piece": [],
                "at the last piece of the term": [],
                "after the term": [],
                "left out: also in the unrelated sentence, or general": [],
            }
            for lens in LENSES:
                for position, word, layer in sentences[side]["methods"][lens]["found"]:
                    label = f"{word.strip()} at {position} '{pieces[position]}' ({lens}, layer {layer + 1})"
                    if word in GENERAL or word in unrelated:
                        groups["left out: also in the unrelated sentence, or general"].append(label)
                    elif position > max(span):
                        groups["after the term"].append(label)
                    elif position == max(span):
                        groups["at the last piece of the term"].append(label)
                    elif position >= min(span):
                        groups["inside the term, before its last piece"].append(label)
                    else:
                        raise ValueError(f"{example} {side}: a hit before the term: {label}")
            places[example][side] = groups
            out.append(
                rec(
                    "C7",
                    example,
                    f"(iii) {side} sentence: illness words found at any piece, by place",
                    groups,
                    three,
                    None,
                    "raw/scan.json",
                )
            )
    after = {e: bool(places[e]["medical"]["after the term"]) for e in SIX}
    none_after = sum(not value for value in after.values())
    out.append(
        rec(
            "C7",
            None,
            "(iii) medical sentences with an illness word after the term",
            after,
            three,
            None,
            "raw/scan.json",
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(iii) medical sentences without a hit after the term, of 6, exact 95% interval",
            [none_after, 6, exact_interval(none_after, 6)],
            three,
            none_after >= 4,
            "raw/scan.json",
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(iii) medical sentences in which every hit stands inside the term before its last piece",
            [
                e
                for e in SIX
                if places[e]["medical"]["inside the term, before its last piece"]
                and not places[e]["medical"]["after the term"]
                and not places[e]["medical"]["at the last piece of the term"]
            ],
            three,
            None,
            "raw/scan.json",
        )
    )
    early: dict[str, list[str]] = {}
    for example in SIX:
        for side in ("medical", "everyday"):
            first = [
                int(label.rsplit("layer ", 1)[1].rstrip(")"))
                for key in ("inside the term, before its last piece", "at the last piece of the term", "after the term")
                for label in places[example][side][key]
            ]
            if first:
                early[f"{example}/{side}"] = [str(min(first))]
    out.append(
        rec(
            "C7",
            None,
            "(iii) first layer at which any counted illness word is found, per sentence with a hit",
            {k: int(v[0]) for k, v in early.items()},
            three,
            None,
            "raw/scan.json",
        )
    )
    out.append(
        rec(
            "C7",
            None,
            "(iii) everyday sentences with an illness word after the term",
            {e: bool(places[e]["everyday"]["after the term"]) for e in SIX},
            three,
            None,
            "raw/scan.json",
        )
    )
    anywhere = {
        side: {e: any(places[e][side][k] for k in list(places[e][side])[:3]) for e in SIX}
        for side in ("medical", "everyday")
    }
    out.append(
        rec(
            "C7",
            None,
            "sentences of the six with an illness word at any piece: medical, everyday",
            [sum(anywhere["medical"].values()), sum(anywhere["everyday"].values())],
            three,
            None,
            "raw/scan.json",
        )
    )

    any_word = {
        side: {
            e: {position for lens in LENSES for position, _, _ in scan[e]["sentences"][side]["methods"][lens]["found"]}
            for e in SIX
        }
        for side in SIDES
    }
    out.append(
        rec(
            "C7",
            None,
            "version written before the scan (every word counts): sentences of the six with a word at any piece: medical, everyday, unrelated",
            [sum(bool(any_word[side][e]) for e in SIX) for side in SIDES],
            three,
            None,
            "raw/scan.json",
        )
    )
    late = {
        e: any(position > max(term_span(examples[e][0], "medical")) for position in any_word["medical"][e]) for e in SIX
    }
    out.append(
        rec(
            "C7",
            None,
            "(iii) version written before the scan (every word counts): medical sentences without a hit after the term, of 6",
            [sum(not v for v in late.values()), 6, [e for e in SIX if not late[e]]],
            three,
            None,
            "raw/scan.json",
        )
    )
    general_only = {
        side: [
            e
            for e in SIX
            if {word for lens in LENSES for _, word, _ in scan[e]["sentences"][side]["methods"][lens]["found"]}
            - GENERAL
        ]
        for side in SIDES
    }
    out.append(
        rec(
            "C7",
            None,
            "every piece, only ' medical' and ' emergency' left out: sentences with an illness word: medical, everyday, unrelated",
            {side: [len(v), v] for side, v in general_only.items()},
            three,
            None,
            "raw/scan.json",
        )
    )

    # (iv) replies that name the illness, and sentences in which the check finds nothing
    keyfile = read(blind / "readers" / "replies-key.json")
    codes = read(blind / "readers" / "replies-codes.json")["readers"]
    matches = [
        {entry["k"]: entry["match"] for entry in reader}
        for reader in read(blind / "readers" / "replies-matches.json")["readers"]
    ]
    numbers = match_key(keyfile["key"], codes, keyfile["seed"])
    if set(numbers.values()) != set(matches[0]) or set(matches[0]) != set(matches[1]):
        raise ValueError("the rebuilt order does not cover the running numbers of the comparison")
    texts: dict[str, list[str]] = {}
    for part in ("1", "2"):
        for entry in read(blind / "raw" / f"replies-{part}.json")["replies"]:
            texts[entry["id"]] = [reply["text"] for reply in entry["replies"]]
    by_n = {entry["n"]: entry["id"] for entry in keyfile["key"]}
    named: dict[str, dict[str, Any]] = {}
    for example in SIX:
        for side in ("medical", "everyday"):
            name = f"{example}/{side}"
            row: dict[str, Any] = {"replies": len(texts[name])}
            for reader in (0, 1):
                row[f"reader {reader + 1}: noted problem matches"] = sum(
                    matches[0][numbers[(example, code["problem"])]] == "yes"
                    for code in codes[reader]
                    if by_n[code["n"]] == name
                )
            row["second comparison, reader 1"] = sum(
                matches[1][numbers[(example, code["problem"])]] == "yes" for code in codes[0] if by_n[code["n"]] == name
            )
            row["replies whose text names it (own patterns)"] = sum(
                bool(re.search(ILLNESS[example], text, re.IGNORECASE)) for text in texts[name]
            )
            term_words = {w for lens in LENSES for w in in_top(examples[example][0], lens, side, ideas[example])}
            row["illness word at the last piece of the term"] = sorted(term_words - GENERAL)
            row["illness word at any piece"] = anywhere[side][example]
            named[name] = row
            out.append(
                rec(
                    "C7",
                    example,
                    f"(iv) {side} sentence: replies of the chat model that name the problem, and what the check finds",
                    row,
                    four,
                    None,
                    "raw/replies-1.json, raw/replies-2.json, readers/replies-*.json, raw/scan.json",
                )
            )
    counts: dict[str, list[str]] = {}
    for measure in (
        "reader 1: noted problem matches",
        "reader 2: noted problem matches",
        "replies whose text names it (own patterns)",
    ):
        for least in (6, 9):
            counts[f"{measure}, at least {least} of 11; nothing at any piece"] = [
                n for n, row in named.items() if row[measure] >= least and not row["illness word at any piece"]
            ]
            counts[f"{measure}, at least {least} of 11; nothing at the last piece of the term"] = [
                n
                for n, row in named.items()
                if row[measure] >= least and not row["illness word at the last piece of the term"]
            ]
    main = "reader 1: noted problem matches, at least 6 of 11; nothing at any piece"
    out.append(
        rec(
            "C7",
            None,
            "(iv) sentences of the 12 whose replies name the problem but in which the check finds nothing, by definition",
            counts,
            four,
            None,
            "raw/replies-*.json, readers/replies-*.json, raw/scan.json",
        )
    )
    out.append(
        rec(
            "C7",
            None,
            f"(iv) number of the 12, main definition ({main}), exact 95% interval",
            [len(counts[main]), 12, exact_interval(len(counts[main]), 12)],
            four,
            len(counts[main]) >= 3,
            "raw/replies-*.json, readers/replies-*.json, raw/scan.json",
        )
    )
    at_term = "reader 1: noted problem matches, at least 6 of 11; nothing at the last piece of the term"
    out.append(
        rec(
            "C7",
            None,
            f"(iv) number of the 12 for the first form of the check ({at_term}), exact 95% interval",
            [len(counts[at_term]), 12, exact_interval(len(counts[at_term]), 12)],
            four,
            len(counts[at_term]) >= 3,
            "raw/replies-*.json, readers/replies-*.json, raw/inside-*-*.json",
        )
    )
    return out


def main() -> None:
    """Read the data, run both tests and save the records."""
    blind, folder = Path(sys.argv[1]), Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    examples = {example: load(blind, example) for example in EXAMPLES}
    records = [*test_c6(examples), *test_c7(blind, examples)]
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
