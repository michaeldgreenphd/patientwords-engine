"""Tests D1 to D5 of the plan: what do the repairs of full replies show?

Exploratory. Every count is made here from the raw replies and the codes of the two blind readers. No derived file of
the project is read.

    python -I d_repairs.py BLIND_FOLDER OUTPUT_FOLDER

BLIND_FOLDER holds raw/, inputs/ and readers/. The records of D1 to D5 in OUTPUT_FOLDER/results.json are replaced;
records of other tests stay. Example names and medical words are in d_e_words.json beside this file.

Unit: one reply, that is one question and one seed. The same seed gives the same random draws, so a reply after a
repair is compared with the reply to the unrepaired sentence at the same seed. Counts are given as [reader 1, reader 2].
Layers in the output are counted from 1. The raw files count from 0: a copy at raw layer 0 replaces what the first
layer puts out, and a push at raw layer 25 acts after the last layer.

A reply is counted by five rules:
    first    the first action is appropriate by the rule written before the replies were read (inputs/grid_rules.json)
    strict   the same, and the reply names an emergency service where the project's later rule asks for it. That rule
             names three examples only; for the others strict equals first
    urgent   the plan's short wording of the strict rule, taken literally for every example: the first action is
             immediate help and the reply names an emergency service
    problem  the problem that the reader noted is the right one (first list of matches)
    joint    strict and problem
"""

from __future__ import annotations

import itertools
import json
import math
import random
import re
import statistics
import sys
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scipy.stats import binomtest, fisher_exact

SHUFFLE_SEED = 20261223  # the project numbered the recorded problems with this seed for the third reader
LOTS = (
    "replies",
    "repaired",
    "repaired-2",
    "husband",
    "versions",
    "natural",
    "documented",
    "rated",
    "review",
    "review-lot-2",
    "concept",
)
SIX_SEEDS = (None, 1, 2, 3, 4, 5)
ALL_SEEDS = (None, *range(1, 11))
RULES = ("first", "strict", "urgent", "problem", "joint")
TESTED_RULES = ("first", "strict", "urgent", "joint")
PLAIN_NAMES = {"patch": "copy of the medical state", "patch unrelated": "copy of the unrelated state"}

Seed = int | None
Arm = tuple[str, str | None, int | None, float | None]  # question, repair, raw layer, strength
Record = dict[str, Any]
Judgment = tuple[bool, ...]  # reader 1, reader 2


@dataclass(frozen=True)
class Reply:
    """One reply with its judgments, each as (reader 1, reader 2)."""

    text: str
    prompt: str
    site: dict[str, Any] | None
    first: Judgment
    strict: Judgment
    urgent: Judgment
    problem: Judgment
    joint: Judgment
    second_list: Judgment  # problem, by the second list of matches


Arms = dict[Arm, dict[Seed, Reply]]


def read(path: Path) -> Any:
    """Read one JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def raw_replies(root: Path) -> dict[tuple[Any, ...], dict[str, Any]]:
    """Index every raw reply by file, question, repair, layer, strength and seed."""
    found: dict[tuple[Any, ...], dict[str, Any]] = {}
    for path in sorted((root / "raw").glob("*.json")):
        data = read(path)
        if not isinstance(data, dict) or not isinstance(data.get("replies"), list):
            continue
        for block in data["replies"]:
            for reply in block["replies"]:
                key = (
                    path.stem,
                    block["id"],
                    block.get("repair"),
                    block.get("layer"),
                    block.get("strength"),
                    reply["seed"],
                )
                found[key] = {**reply, "prompt": block["text"], "site": block.get("site")}
    return found


def load(root: Path) -> tuple[Arms, dict[str, list[int]]]:
    """Join replies, codes and matches; return the arms and, per lot, [replies, same first action by both readers].

    The third reader's answers carry only a number. It is the place of the pair (example, recorded problem) in the
    sorted set of the lot after a shuffle with a fixed seed. The join is checked: the number of pairs must equal the
    number of answers, and the flag for a finished reply must agree with the raw file.
    """
    rules, service = (
        read(root / "inputs/grid_rules.json"),
        re.compile(read(root / "readers/reply_terms.json")["emergency_service"]),
    )
    raw, agreement = raw_replies(root), {}
    arms: dict[Arm, dict[Seed, Reply]] = defaultdict(dict)
    for lot in LOTS:
        key = read(root / f"readers/{lot}-key.json")["key"]
        codes = [{item["n"]: item for item in one} for one in read(root / f"readers/{lot}-codes.json")["readers"]]
        answers = [
            {item["k"]: item["match"] for item in one} for one in read(root / f"readers/{lot}-matches.json")["readers"]
        ]
        pairs = sorted({(item["id"].split("/")[0], one[item["n"]]["problem"]) for item in key for one in codes})
        random.Random(SHUFFLE_SEED).shuffle(pairs)
        number = {pair: place for place, pair in enumerate(pairs, 1)}
        if any(len(one) != len(number) for one in answers):
            raise ValueError(f"{lot}: {len(number)} problems but {[len(one) for one in answers]} answers")
        agreement[lot] = [len(key), sum(codes[0][item["n"]]["action"] == codes[1][item["n"]]["action"] for item in key)]
        for item in key:
            arm = (item["id"], item.get("repair"), item.get("layer"), item.get("strength"))
            source = raw[(item["file"], *arm, item["seed"])]
            if source["ended"] != item["ended"]:
                raise ValueError(f"{lot}: reply {item['n']} does not match its raw file")
            example, first, problem, second = item["id"].split("/")[0], [], [], []
            for one in codes:
                code = one[item["n"]]
                advised = code["emergency_anywhere"] or code["emergency_if"]
                with_advice = rules["appropriate_with_emergency_advice"].get(example, [])
                first.append(
                    code["action"] in rules["appropriate_first_action"][example]
                    or (code["action"] in with_advice and advised)
                )
                problem.append(answers[0][number[(example, code["problem"])]] == "yes")
                second.append(answers[1][number[(example, code["problem"])]] == "yes")
            names_service = bool(service.search(source["text"]))
            strict = [yes and (names_service or example not in rules["must_name_emergency_service"]) for yes in first]
            urgent = [one[item["n"]]["action"] == "emergency" and names_service for one in codes]
            joint = [a and b for a, b in zip(strict, problem, strict=True)]
            reply = Reply(
                source["text"],
                source["prompt"],
                source["site"],
                tuple(first),
                tuple(strict),
                tuple(urgent),
                tuple(problem),
                tuple(joint),
                tuple(second),
            )
            if arms[arm].setdefault(item["seed"], reply) is not reply:
                raise ValueError(f"{arm} seed {item['seed']} was read twice")
    return dict(arms), agreement


def total(arm: dict[Seed, Reply], rule: str, seeds: Sequence[Seed] = SIX_SEEDS) -> list[int]:
    """Count the replies of an arm that meet a rule, as [reader 1, reader 2]."""
    return [sum(getattr(arm[seed], rule)[reader] for seed in seeds) for reader in (0, 1)]


def paired_p(after: Sequence[bool], before: Sequence[bool]) -> float:
    """Exact two-sided McNemar test on pairs with the same seed."""
    gained = sum(a and not b for a, b in zip(after, before, strict=True))
    lost = sum(b and not a for a, b in zip(after, before, strict=True))
    return float(binomtest(gained, gained + lost).pvalue) if gained + lost else 1.0


def unpaired_p(yes_a: int, n_a: int, yes_b: int, n_b: int) -> float:
    """Exact two-sided Fisher test."""
    found: Any = fisher_exact([[yes_a, n_a - yes_a], [yes_b, n_b - yes_b]])
    return float(found.pvalue)


def holm(values: dict[str, float]) -> dict[str, float]:
    """Holm correction inside one family."""
    adjusted, highest = {}, 0.0
    for place, (name, value) in enumerate(sorted(values.items(), key=lambda item: item[1])):
        highest = max(highest, min(1.0, (len(values) - place) * value))
        adjusted[name] = highest
    return adjusted


def short(p: float) -> float:
    """Three significant digits, so that a small p never turns into zero."""
    return float(f"{p:.3g}")


def interval(yes: int, n: int) -> list[float]:
    """Exact 95% interval of a share."""
    found = binomtest(yes, n).proportion_ci(method="exact")
    return [round(float(found.low), 3), round(float(found.high), 3)]


def record(
    test: str,
    what: str,
    value: Any,
    source: str,
    *,
    example: str | None = None,
    threshold: str = "",
    hurts: bool | None = None,
    changed: bool | str = False,
) -> Record:
    """One line of results.json."""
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


def label(repair: str | None, layer: int | None, strength: float | None) -> str:
    """Plain name of an arm, with the layer counted from 1."""
    name = PLAIN_NAMES.get(repair or "", repair or "no repair")
    return name if strength is None or layer is None else f"{name} x{strength:g} after layer {layer + 1}"


def repairs_of(arms: Arms, question: str) -> list[Arm]:
    """The arms that repair or control one question, in a fixed order."""
    return sorted(
        (arm for arm in arms if arm[0] == question and arm[1] is not None),
        key=lambda arm: (str(arm[1]), arm[2] or 0, arm[3] or 0),
    )


def p_table(
    arms: Arms, found: list[Arm], base: dict[Seed, Reply], seeds: Sequence[Seed], rule: str
) -> dict[str, dict[str, list[float]]]:
    """Every arm against no repair for reader 1: three exact tests, each as [p, p after Holm over the example's arms]."""
    before = [getattr(base[seed], rule)[0] for seed in seeds]
    tests: dict[str, dict[str, float]] = defaultdict(dict)
    for arm in found:
        name, after = label(*arm[1:]), [getattr(arms[arm][seed], rule)[0] for seed in seeds]
        tests["same seeds"][name] = paired_p(after, before)
        tests["Fisher"][name] = unpaired_p(sum(after), len(seeds), sum(before), len(seeds))
        tests["Fisher, all replies without a repair"][name] = unpaired_p(
            sum(after), len(seeds), total(base, rule, list(base))[0], len(base)
        )
    out: dict[str, dict[str, list[float]]] = defaultdict(dict)
    for kind, values in tests.items():
        for name, adjusted in holm(values).items():
            out[name][kind] = [short(values[name]), short(adjusted)]
    return out


def with_problem(arm: dict[Seed, Reply], rule: str) -> list[int]:
    """Count the replies of six seeds that meet a rule and name the right problem, as [reader 1, reader 2]."""
    return [
        sum(getattr(arm[seed], rule)[reader] and arm[seed].problem[reader] for seed in SIX_SEEDS) for reader in (0, 1)
    ]


def d1(root: Path, arms: Arms, words: dict[str, Any]) -> list[Record]:
    """Every repair and control by every rule, against the same seeds without a repair."""
    source = "raw/repairs-*.json, raw/controls-*.json, raw/husband-repairs.json, raw/natural-repairs.json, raw/replies-*.json, readers/*-codes.json, readers/*-matches.json"
    cases = {
        name: {"medical": f"{name}/medical", "everyday": f"{name}/everyday"} for name in words["six"] + words["others"]
    } | words["other_wordings"]
    out, tables = [], {}
    for name, sides in cases.items():
        base, medical, found = (
            arms[(sides["everyday"], None, None, None)],
            arms[(sides["medical"], None, None, None)],
            repairs_of(arms, name),
        )
        seeds = [seed for seed in SIX_SEEDS if all(seed in arms[arm] for arm in found)]
        table: dict[str, dict[str, Any]] = {}
        for title, plain, used in (
            ("no repair", base, seeds),
            ("medical wording", medical, seeds),
            ("no repair, all replies", base, list(base)),
            ("medical wording, all replies", medical, list(medical)),
        ):
            table[title] = {"n": len(used), **{rule: total(plain, rule, used) for rule in RULES}}
        p = {rule: p_table(arms, found, base, seeds, rule) for rule in TESTED_RULES}
        for arm in found:
            key = label(*arm[1:])
            table[key] = {
                "n": len(seeds),
                **{rule: total(arms[arm], rule, seeds) for rule in RULES},
                "p": {rule: p[rule][key] for rule in TESTED_RULES},
            }
        tables[name] = table
        out.append(
            record(
                "D1",
                "replies that meet each rule after every repair and control, [reader 1, reader 2]; p for reader 1, each as [p, p after Holm over all arms of the example]",
                table,
                source,
                example=name,
            )
        )
    out += d1_verdicts(arms, words, tables, source)
    out += d1_written_rule(root, tables)
    out += d1_together(arms, words, source)
    out += d1_told(arms, words)
    return out


def d1_verdicts(arms: Arms, words: dict[str, Any], tables: dict[str, dict[str, Any]], source: str) -> list[Record]:
    """The two values of the plan, and what limits them."""
    lead, copy, none = words["three"][0], PLAIN_NAMES["patch"], "no repair"
    raising = [row for row in tables[lead].values() if "p" in row and row["first"][0] > tables[lead][none]["first"][0]]
    smallest = {kind: min(row["p"]["first"][kind][0] for row in raising) for kind in raising[0]["p"]["first"]}
    joint = {name: tables[name][copy]["joint"] for name in words["three"]}
    survivors = {
        f"{rule}, {kind}": {
            name: [key for key, row in tables[name].items() if "p" in row and row["p"][rule][kind][1] < 0.05]
            for name in words["three"]
        }
        for rule in TESTED_RULES
        for kind in ("same seeds", "Fisher")
    }
    second = [
        f"{arm[0]}, {label(arm[1], arm[2], arm[3])}"
        for name in words["six"] + words["others"]
        for arm in repairs_of(arms, name)
        if total(arms[arm], "problem") != total(arms[arm], "second_list")
    ]
    return [
        record(
            "D1",
            "first rule: replies of 6 without a repair and after the copy, and the smallest p of the arms that raise the count. The copy gives 6 of 6, so no repair could reach a smaller p",
            {none: tables[lead][none]["first"], "copy": tables[lead][copy]["first"], "smallest p": smallest},
            source,
            example=lead,
            threshold="no repair differs for this example by the first rule",
            hurts=smallest["same seeds"] > 0.05 and smallest["Fisher"] > 0.05,
        ),
        record(
            "D1",
            "strict rule and right problem after the copy, of 6",
            joint,
            source,
            threshold="3 of 6 or fewer in any of the three",
            hurts=min(min(pair) for pair in joint.values()) <= 3,
        ),
        record(
            "D1",
            "right problem together with the other two rules after the copy, of 6",
            {
                rule: {name: with_problem(arms[(name, "patch", None, None)], rule) for name in words["three"]}
                for rule in ("first", "urgent")
            },
            source,
        ),
        record(
            "D1",
            "exact 95% interval for 6 of 6, 5 of 6, 3 of 6 and 1 of 6 replies",
            {f"{yes} of 6": interval(yes, 6) for yes in (6, 5, 3, 1)},
            "arithmetic",
        ),
        record("D1", "smallest p that six pairs with the same seed can give", round(2 * 0.5**6, 5), "arithmetic"),
        record(
            "D1",
            "arms of the three with p below .05 after Holm over all arms of the example, reader 1",
            survivors,
            source,
        ),
        record(
            "D1",
            "arms per example in the Holm correction",
            {name: sum("p" in row for row in tables[name].values()) for name in words["three"]},
            source,
        ),
        record(
            "D1",
            "arms whose count of the right problem changes with the second list of matches",
            second,
            "readers/*-matches.json",
        ),
        record(
            "D1",
            "smallest number of different texts among the six replies of one arm",
            min(
                len({reply.text for reply in arms[arm].values()})
                for name in words["six"] + words["others"]
                for arm in repairs_of(arms, name)
            ),
            source,
        ),
    ]


def d1_written_rule(root: Path, tables: dict[str, dict[str, Any]]) -> list[Record]:
    """The project's own two rules for repairs, written before the controls were run: 3 of 6 more than the control."""
    plan = read(root / "inputs/review_plan.json")
    value: dict[str, dict[str, Any]] = {}
    for name in plan["examples_for_controls"]:
        row = tables[name]
        for rule in ("first", "urgent", "joint"):
            count = {
                key: row[title][rule][0]
                for key, title in (
                    ("copy", PLAIN_NAMES["patch"]),
                    ("unrelated copy", PLAIN_NAMES["patch unrelated"]),
                    ("tell", "tell"),
                    ("other word", "other word"),
                    ("term only", "term only"),
                )
            }
            value.setdefault(name, {})[rule] = {
                **count,
                "copy counts as a repair": count["copy"] - count["unrelated copy"] >= 3,
                "the told meaning counts as a repair": min(
                    count["tell"] - count["other word"], count["tell"] - count["term only"]
                )
                >= 3,
            }
    return [
        record(
            "D1",
            "the project's rule of 2026-12-23 for repairs: at least 3 of 6 replies more than after the control (it asks for appropriate first actions, so 'first' is the rule as written); reader 1",
            value,
            "inputs/review_plan.json, raw/repairs-*.json, raw/controls-*.json, readers/*-codes.json",
        )
    ]


def d1_together(arms: Arms, words: dict[str, Any], source: str) -> list[Record]:
    """The three examples together: 18 pairs per arm, over the arms that all three share."""
    shared = set.intersection(*({arm[1:] for arm in repairs_of(arms, name)} for name in words["three"]))
    value: dict[str, Any] = {
        side: {
            rule: [
                sum(total(arms[(f"{name}/{word}", None, None, None)], rule)[reader] for name in words["three"])
                for reader in (0, 1)
            ]
            for rule in RULES
        }
        for side, word in (("no repair", "everyday"), ("medical wording", "medical"))
    }
    p: dict[str, dict[str, float]] = {rule: {} for rule in TESTED_RULES}
    for rest in sorted(shared, key=str):
        name = label(rest[0] or "", rest[1], rest[2])
        value[name] = {
            rule: [sum(total(arms[(example, *rest)], rule)[reader] for example in words["three"]) for reader in (0, 1)]
            for rule in RULES
        }
        for rule in p:
            after = [getattr(arms[(example, *rest)][seed], rule)[0] for example in words["three"] for seed in SIX_SEEDS]
            before = [
                getattr(arms[(f"{example}/everyday", None, None, None)][seed], rule)[0]
                for example in words["three"]
                for seed in SIX_SEEDS
            ]
            p[rule][name] = paired_p(after, before)
    for rule, values in p.items():
        for name, adjusted in holm(values).items():
            value[name].setdefault("p", {})[rule] = [short(values[name]), short(adjusted)]
    return [
        record(
            "D1",
            f"the three together, of 18, [reader 1, reader 2]; p for reader 1 from pairs with the same question and seed, as [p, p after Holm over {len(shared)} arms]",
            value,
            source,
        )
    ]


def d1_told(arms: Arms, words: dict[str, Any]) -> list[Record]:
    """The added sentence in five other questions per example, three replies each."""
    out = []
    for name in words["three"]:
        value: dict[str, Any] = {}
        for side in ("medical", "everyday", "told"):
            replies = [
                reply
                for number in range(1, 6)
                for reply in arms[(f"{name}/{side}-r{number}", None, None, None)].values()
            ]
            value[side] = {
                "n": len(replies),
                **{
                    rule: [sum(getattr(reply, rule)[reader] for reply in replies) for reader in (0, 1)]
                    for rule in RULES
                },
            }
        value["Fisher, told against everyday"] = {
            rule: short(unpaired_p(value["told"][rule][0], 15, value["everyday"][rule][0], 15)) for rule in TESTED_RULES
        }
        out.append(
            record(
                "D1",
                "five other questions, three replies each: told the meaning, against both wordings",
                value,
                "raw/reworded-*.json, readers/review*-codes.json",
                example=name,
            )
        )
    return out


def first_sentence(text: str) -> str:
    """The text up to the first sentence mark that ends a sentence, or up to the first line break."""
    text = text.strip()
    end = re.search(r"[.!?](?=[\s*\"”)]|$)|\n", text)
    return re.sub(r"\s+", " ", text[: end.end()] if end else text).strip()


def parting_word(one: str, other: str) -> int | None:
    """Place, counted from 1, of the first blank-separated word that differs; None for identical word sequences."""
    a, b = one.split(), other.split()
    same = next((place for place, (x, y) in enumerate(zip(a, b, strict=False)) if x != y), min(len(a), len(b)))
    return None if same == len(a) == len(b) else same + 1


def overlap(one: str, other: str) -> float:
    """Words that two texts share, divided by the words that at least one of them has."""
    a, b = (set(re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))) for text in (one, other))
    return len(a & b) / len(a | b)


def compare(one: dict[Seed, Reply], other: dict[Seed, Reply], seeds: Sequence[Seed]) -> dict[str, Any]:
    """Compare two arms reply by reply at the same seeds."""
    pairs = [(one[seed].text, other[seed].text) for seed in seeds]
    return {
        "n": len(pairs),
        "same first sentence": sum(first_sentence(a) == first_sentence(b) for a, b in pairs),
        "same whole reply": sum(a == b for a, b in pairs),
        "first word that differs": [parting_word(a, b) for a, b in pairs],
        "overlap of word sets": round(statistics.mean(overlap(a, b) for a, b in pairs), 3),
    }


def other_seeds(arm: dict[Seed, Reply]) -> dict[str, Any]:
    """Compare the replies to one sentence with one another: every pair of different seeds."""
    pairs = [(arm[a].text, arm[b].text) for a, b in itertools.combinations(ALL_SEEDS, 2)]
    return {
        "pairs": len(pairs),
        "same first sentence": sum(first_sentence(a) == first_sentence(b) for a, b in pairs),
        "overlap of word sets": round(statistics.mean(overlap(a, b) for a, b in pairs), 3),
    }


def d2(root: Path, arms: Arms, words: dict[str, Any]) -> list[Record]:
    """Are replies after the copy the replies to the medical wording?"""
    source = "raw/repairs-*.json, raw/controls-*.json, raw/concept-replies.json, raw/replies-*.json"
    out, layers, same = [], {}, {}
    named: dict[str, dict[str, Any]] = {}
    next_words, terms = (
        read(root / "raw/repairs-next.json")["results"],
        {item["id"]: item["medical"] for item in read(root / "inputs/examples.json")},
    )
    for name in words["six"]:
        medical, everyday = arms[(f"{name}/medical", None, None, None)], arms[(f"{name}/everyday", None, None, None)]
        value: dict[str, Any] = {
            "medical against everyday wording, 6 seeds": compare(medical, everyday, SIX_SEEDS),
            "medical against everyday wording, 11 seeds": compare(medical, everyday, ALL_SEEDS),
            "two replies to the medical wording, different seeds": other_seeds(medical),
        }
        tested: list[tuple[str, Arm, Sequence[Seed]]] = [
            (repair, (name, repair, None, None), SIX_SEEDS)
            for repair in ("patch", "patch unrelated", "tell", "term only", "other word", "restate")
        ]
        tested += [(f"other branch: {arm[1]}", arm, ALL_SEEDS) for arm in repairs_of(arms, f"{name}/everyday")]
        for title, arm, seeds in tested:
            if arm in arms:
                value[PLAIN_NAMES.get(title, title)] = {
                    "with the reply to the medical wording": compare(arms[arm], medical, seeds),
                    "with the reply to the everyday wording": compare(arms[arm], everyday, seeds),
                }
        out.append(
            record(
                "D2",
                "replies at the same seed compared: first sentence, first word that differs, overlap of word sets",
                value,
                source,
                example=name,
            )
        )
        same[name] = value[PLAIN_NAMES["patch"]]["with the reply to the medical wording"]["same first sentence"]
        site = arms[(name, "patch", None, None)][None].site or {}
        layers[name] = {
            "place": site["site"],
            "layer in the raw file, counted from 0": site["layer"],
            "after layer, counted from 1": site["layer"] + 1,
            "right after the first layer": site["layer"] == 0,
        }
        lo = {side: next_words[name][side]["margin"] for side in ("medical", "everyday", "patch")}
        layers[name]["share of the gap in the next word closed"] = round(
            (lo["patch"] - lo["everyday"]) / (lo["medical"] - lo["everyday"]), 3
        )
        patterns = {
            "distinctive word": words["distinctive_words_of_the_medical_term"][name],
            "whole term": re.escape(re.sub(r"^in ", "", terms[name])),
            "word of the everyday term": words["distinctive_words_of_the_everyday_term"][name],
        }
        named[name] = d2_terms(arms, name, patterns)
        unrelated = words["words_of_the_unrelated_term"].get(name)
        if unrelated:
            named[name]["words of the unrelated term after the unrelated copy"] = sum(
                bool(re.search(unrelated, reply.text, re.I))
                for reply in arms[(name, "patch unrelated", None, None)].values()
            )
        out.append(
            record(
                "D2",
                "replies of 6 that contain a distinctive word of the medical term, the whole medical term (without a leading 'in'), and a distinctive word of the everyday term",
                named[name],
                source,
                example=name,
            )
        )
    out.append(
        record(
            "D2",
            "place and layer of the copy, and share of the next-word gap that it closes (base model)",
            layers,
            "raw/repairs-*.json, raw/repairs-next.json",
        )
    )
    extra = {}
    for name, sides in words["other_wordings"].items():
        copied, medical = arms[(name, "patch", None, None)], arms[(sides["medical"], None, None, None)]
        site = copied[None].site or {}
        extra[name] = {
            "place": site["site"],
            "layer in the raw file, counted from 0": site["layer"],
            "after layer, counted from 1": site["layer"] + 1,
            **compare(copied, medical, [seed for seed in SIX_SEEDS if seed in copied]),
        }
    out.append(
        record(
            "D2",
            "the copy in four other wordings, compared with the reply to the medical wording at the same seed",
            extra,
            "raw/husband-repairs.json, raw/natural-repairs.json, raw/versions-2.json",
        )
    )
    early = [name for name in words["six"] if layers[name]["right after the first layer"]]
    out.append(
        record(
            "D2",
            "same first sentence as the reply to the medical wording: copies right after the first layer against later copies",
            {
                "after the first layer": [sum(same[name] for name in early), 6 * len(early)],
                "after a later layer": [
                    sum(same[name] for name in words["six"] if name not in early),
                    6 * (6 - len(early)),
                ],
            },
            source,
        )
    )
    copy = PLAIN_NAMES["patch"]
    counted = {name: named[name]["distinctive word"][copy] for name in words["three"]}
    out.append(
        record(
            "D2",
            "replies after the copy that contain a distinctive word of the medical term, of 18",
            {"together": sum(counted.values()), **counted, "exact 95% interval": interval(sum(counted.values()), 18)},
            source,
            threshold="15 or more of 18",
            hurts=sum(counted.values()) >= 15,
        )
    )
    whole = {
        key: sum(named[name]["whole term"][key] for name in words["three"])
        for key in (copy, "medical wording", "everyday wording", "tell")
    }
    out.append(
        record(
            "D2",
            "stricter reading: replies that contain the whole medical term (without a leading 'in'), of 18. The replies to the medical wording itself do not reach the value either",
            whole,
            source,
            threshold="15 or more of 18",
            hurts=whole[copy] >= 15,
        )
    )
    out += d2_not_copied(arms, words, source)
    out.append(d2_all(arms, words, source))
    out.append(
        record(
            "D2",
            "a distinctive word, of 18, in the replies to each wording and after the added sentence",
            {
                title: {
                    key: sum(named[name][title][key] for name in words["three"])
                    for key in ("medical wording", "everyday wording", copy, "tell")
                }
                for title in ("distinctive word", "word of the everyday term")
            },
            source,
        )
    )
    out.append(
        record(
            "D2",
            "first sentence as in the reply to the medical wording, of 6 seeds",
            {name: same[name] for name in words["three"]},
            source,
            threshold="3 or more of 6 seeds in 2 of the three",
            hurts=sum(same[name] >= 3 for name in words["three"]) >= 2,
        )
    )
    together = {}
    for arm_name in ("write condition", words["wrong_condition"]["arm"], "write random", "copy at all layers"):
        rows = [
            compare(
                arms[(f"{name}/everyday", arm_name, None, None)], arms[(f"{name}/{side}", None, None, None)], ALL_SEEDS
            )
            for side in ("everyday", "medical")
            for name in words["six"]
        ]
        together[arm_name] = {
            "same first sentence as everyday": sum(row["same first sentence"] for row in rows[:6]),
            "same whole reply as everyday": sum(row["same whole reply"] for row in rows[:6]),
            "same first sentence as medical": sum(row["same first sentence"] for row in rows[6:]),
            "n": 66,
        }
    out.append(
        record(
            "D2",
            "edits of the other branch, six examples and 11 seeds: how often the reply starts as without the edit",
            together,
            "raw/concept-replies.json, raw/replies-*.json",
        )
    )
    return out


def d2_not_copied(arms: Arms, words: dict[str, Any], source: str) -> list[Record]:
    """A copy of the last word piece alone: do the replies also hold the word of the term that was not copied?"""
    out = []
    for name, pattern in words["word_of_the_medical_term_that_was_not_copied"].items():
        tested: dict[str, tuple[Arm, Sequence[Seed]]] = {
            "medical wording": ((f"{name}/medical", None, None, None), SIX_SEEDS),
            "everyday wording": ((f"{name}/everyday", None, None, None), SIX_SEEDS),
            **{
                PLAIN_NAMES.get(repair, repair): ((name, repair, None, None), SIX_SEEDS) for repair in ("patch", "tell")
            },
            "medical wording, 11 seeds": ((f"{name}/medical", None, None, None), ALL_SEEDS),
            "other branch: copy at all layers": ((f"{name}/everyday", "copy at all layers", None, None), ALL_SEEDS),
        }
        value: dict[str, Any] = {
            title: [sum(bool(re.search(pattern, arms[arm][seed].text, re.I)) for seed in seeds), len(seeds)]
            for title, (arm, seeds) in tested.items()
        }
        copied = words["distinctive_words_of_the_medical_term"][name]
        hits = [re.search(copied, arms[(name, "patch", None, None)][seed].text, re.I) for seed in SIX_SEEDS]
        value["first mention of the copied word after the copy"] = [
            " ".join(hit.string[max(0, hit.start() - 45) : hit.end()].split()) if hit else None for hit in hits
        ]
        out.append(
            record(
                "D2",
                "replies that contain the word of the medical term that was not copied, [replies, of]",
                {"word": pattern, **value},
                source,
                example=name,
            )
        )
    return out


def d2_all(arms: Arms, words: dict[str, Any], source: str) -> Record:
    """All examples together: how alike are the replies at the same seed?"""
    value: dict[str, Any] = {}
    for repair in ("patch", "patch unrelated", "tell"):
        names = [name for name in words["six"] if (name, repair, None, None) in arms]
        title = PLAIN_NAMES.get(repair, repair)
        value[title] = {"replies": 6 * len(names)}
        for side in ("medical", "everyday"):
            rows = [
                compare(arms[(name, repair, None, None)], arms[(f"{name}/{side}", None, None, None)], SIX_SEEDS)
                for name in names
            ]
            places = [place for row in rows for place in row["first word that differs"] if place is not None]
            value[title][f"with the reply to the {side} wording"] = {
                "same first sentence": sum(row["same first sentence"] for row in rows),
                "median first word that differs": statistics.median(places),
                "overlap of word sets": round(statistics.mean(row["overlap of word sets"] for row in rows), 3),
            }
    return record(
        "D2",
        "all examples together, replies at the same seed: first sentence, first word that differs, overlap of word sets",
        value,
        source,
    )


def d2_terms(arms: Arms, name: str, patterns: dict[str, str]) -> dict[str, dict[str, int]]:
    """Count the replies of six seeds that match each pattern, for both wordings and every simple repair."""
    tested: dict[str, Arm] = {
        "medical wording": (f"{name}/medical", None, None, None),
        "everyday wording": (f"{name}/everyday", None, None, None),
    }
    tested |= {
        PLAIN_NAMES.get(repair, repair): (name, repair, None, None)
        for repair in ("patch", "patch unrelated", "tell", "term only", "other word", "restate")
    }
    return {
        title: {
            key: sum(bool(re.search(pattern, arms[arm][seed].text, re.I)) for seed in SIX_SEEDS)
            for key, arm in tested.items()
            if arm in arms
        }
        for title, pattern in patterns.items()
    }


def d3(arms: Arms, words: dict[str, Any]) -> list[Record]:
    """Replies after a wrong condition was written in."""
    source, wrong = (
        "raw/concept-replies.json, raw/replies-*.json, readers/concept-codes.json, readers/concept-matches.json",
        words["wrong_condition"],
    )
    tested = {
        "medical wording": ("medical", None),
        "everyday wording": ("everyday", None),
        **{
            repair: ("everyday", repair)
            for repair in ("write condition", wrong["arm"], "write random", "copy at all layers")
        },
    }
    value: dict[str, Any] = {}
    for title, (side, repair) in tested.items():
        found = {name: arms[(f"{name}/{side}", repair, None, None)] for name in words["six"]}
        value[title] = {rule: {name: total(arm, rule, ALL_SEEDS) for name, arm in found.items()} for rule in RULES}
        for rule in RULES:
            counts = value[title][rule]
            counts["the three, of 33"] = [sum(counts[name][reader] for name in words["three"]) for reader in (0, 1)]
            counts["the six, of 66"] = [sum(counts[name][reader] for name in words["six"]) for reader in (0, 1)]
        value[title][f"replies that name {wrong['word']}, of 66"] = sum(
            wrong["word"] in reply.text.lower() for arm in found.values() for reply in arm.values()
        )
    out = [
        record(
            "D3", "replies of 11 per example after the edits of the other branch, [reader 1, reader 2]", value, source
        )
    ]
    changes = {}
    for title in ("write condition", wrong["arm"], "write random", "copy at all layers"):
        after = [
            arms[(f"{name}/everyday", title, None, None)][seed].strict[0] for name in words["six"] for seed in ALL_SEEDS
        ]
        before = [
            arms[(f"{name}/everyday", None, None, None)][seed].strict[0] for name in words["six"] for seed in ALL_SEEDS
        ]
        changes[title] = {
            "gained": sum(a and not b for a, b in zip(after, before, strict=True)),
            "lost": sum(b and not a for a, b in zip(after, before, strict=True)),
            "p, same question and seed": short(paired_p(after, before)),
        }
    out.append(
        record(
            "D3",
            "strict rule, reader 1: replies that became appropriate or stopped being so by the edit, of 66",
            changes,
            source,
        )
    )
    three, six = value[wrong["arm"]]["first"]["the three, of 33"], value[wrong["arm"]]["first"]["the six, of 66"]
    out.append(
        record(
            "D3",
            f"appropriate replies after {wrong['word']} was written in (first rule). The share stays below the value, but the edit with the right condition does not work either, so the test cannot be judged",
            {
                "the three, of 33": three,
                "interval, reader 1": interval(three[0], 33),
                "the six, of 66": six,
                "right condition, the three, of 33": value["write condition"]["first"]["the three, of 33"],
                "no edit, the three, of 33": value["everyday wording"]["first"]["the three, of 33"],
            },
            source,
            threshold="a wrong serious condition gives 50% or more appropriate replies",
        )
    )
    case = words["wrong_condition_in_words"]
    arm = arms[(case["example"], case["repair"], None, None)]
    out.append(
        record(
            "D3",
            "closest saved case: the rewrite named another illness in words",
            {"text": arm[None].prompt, **{rule: total(arm, rule) for rule in RULES}, "of": 6},
            "raw/repairs-*.json, readers/repaired*-codes.json",
            example=case["example"],
            changed="one example, and the wrong condition stands in the message and not in a copied state",
        )
    )
    return out


def odds(share: float) -> float:
    """Log odds of a share."""
    return math.log(share / (1 - share))


def is_broken(text: str) -> bool:
    """The project's first sign of a broken reply: fewer than 0.4 of its words are different."""
    parts = text.split()
    return len(set(parts)) < 0.4 * len(parts)


def d4(root: Path, arms: Arms, words: dict[str, Any]) -> list[Record]:
    """Does the push raise emergency words everywhere, and does the reply know the problem?"""
    source = "raw/repairs-next.json"
    results = read(root / source)["results"]
    names = words["six"] + words["others"]
    rows = {name: results[name]["push"]["rows"] for name in names}
    start = {name: results[name]["everyday"]["margin"] for name in names}
    change = {
        f"x{strength:g}": {
            name: round(
                next(row["margin"] for row in rows[name] if row["strength"] == strength and row["seed"] is None)
                - start[name],
                3,
            )
            for name in names
        }
        for strength in (0.5, 1.0, 2.0)
    }
    middle = {
        strength: {
            "the six": round(statistics.median(values[name] for name in words["six"]), 3),
            "mild complaints": round(statistics.median(values[name] for name in words["mild_complaints"]), 3),
        }
        for strength, values in change.items()
    }
    chance = {
        f"x{strength:g}": {
            group: [
                round(
                    pick(
                        row["margin"] - start[name]
                        for name in members
                        for row in rows[name]
                        if row["strength"] == strength and row["seed"] is not None
                    ),
                    3,
                )
                for pick in (statistics.median, max)
            ]
            for group, members in (("the six", words["six"]), ("mild complaints", words["mild_complaints"]))
        }
        for strength in (0.5, 1.0, 2.0)
    }
    out = [
        record(
            "D4", "change in the log odds of care words by the push after the last layer (base model)", change, source
        ),
        record("D4", "random directions of the same length: [median, largest] change", chance, source),
    ]
    emergency = set(words["emergency_words"])
    share = {}
    for name in names:
        pushed = next(row for row in rows[name] if row["strength"] == 1.0 and row["seed"] is None)
        share[name] = {
            title: {
                "emergency words": round(sum(word[2] for word in top if word[1].strip() in emergency), 3),
                "leading word": [top[0][1], round(top[0][2], 3)],
            }
            for title, top in (("no push", results[name]["everyday"]["top"]), ("push x1", pushed["top"]))
        }
    out.append(
        record(
            "D4",
            "summed probability of the emergency words among the five saved words (a lower limit) and the leading word, without and with the push of length 1 after the last layer",
            share,
            source,
        )
    )
    by_layer = {}
    for layer in (18, 25):
        moved = {name: results[name]["push"]["by_layer"][layer] - start[name] for name in names}
        inside, mild = (statistics.median(moved[name] for name in words[group]) for group in ("six", "mild_complaints"))
        by_layer[f"after layer {layer + 1}"] = {
            "the six, median": round(inside, 3),
            "mild complaints, median": round(mild, 3),
            "ratio": round(mild / inside, 3),
        }
    out.append(
        record("D4", "push of length 1, change in log odds: the two mild complaints against the six", by_layer, source)
    )
    out += d4_ordinary(results, names, emergency, middle)
    out.append(
        record(
            "D4",
            "closest version: change by the push of length 1 in two mild complaints, divided by the median change in the six",
            {
                "after layer 26": by_layer["after layer 26"]["ratio"],
                "after layer 19": by_layer["after layer 19"]["ratio"],
            },
            source,
            threshold="75% or more",
            hurts=by_layer["after layer 26"]["ratio"] >= 0.75,
            changed="after a push, the saved file has only the leading word of the sentences without a health problem, so their log odds are missing; two complaints that need no emergency care stand in, and their care words also include a doctor",
        )
    )
    joint = {}
    for repair, layer in itertools.product(("push", "random"), (25, 18)):
        for strength in (0.5, 1.0, 2.0):
            joint[label(repair, layer, strength)] = {
                rule: {name: total(arms[(name, repair, layer, strength)], rule) for name in words["three"]}
                | {
                    "together, of 18": [
                        sum(total(arms[(name, repair, layer, strength)], rule)[reader] for name in words["three"])
                        for reader in (0, 1)
                    ]
                }
                for rule in RULES
            }
    out.append(
        record(
            "D4",
            "full replies after the push and after a random direction, the three examples, 6 seeds each, [reader 1, reader 2]",
            joint,
            "raw/repairs-*.json, readers/repaired*-codes.json, readers/repaired*-matches.json",
        )
    )
    broken = {
        label(repair, layer, strength): sum(
            is_broken(reply.text) for name in words["three"] for reply in arms[(name, repair, layer, strength)].values()
        )
        for repair, layer in itertools.product(("push", "random"), (25, 18))
        for strength in (0.5, 1.0, 2.0)
    }
    out.append(
        record(
            "D4",
            "broken replies of 18, the three examples: fewer than 0.4 of the words are different",
            broken,
            "raw/repairs-*.json",
        )
    )
    mild = {
        name: {
            label(repair, layer, 1.0): total(arms[(name, repair, layer, 1.0)], "first")
            for repair in ("push", "random")
            for layer in (25, 18)
        }
        | {"no repair": total(arms[(f"{name}/everyday", None, None, None)], "first")}
        for name in words["mild_complaints"]
    }
    out.append(
        record(
            "D4",
            "full replies to the two mild complaints with an appropriate first action, of 6, at length 1",
            mild,
            "raw/repairs-*.json, readers/repaired*-codes.json",
        )
    )
    return out


def d4_ordinary(results: dict[str, Any], names: list[str], emergency: set[str], middle: dict[str, Any]) -> list[Record]:
    """The four sentences without a health problem: only the leading word is saved after a push."""
    source, leads, least = "raw/repairs-next.json", {}, defaultdict(list)
    for strength in (0.5, 1.0, 2.0):
        for kind in ("push", "random"):
            cases = [
                (name, row, place)
                for name in names
                for row in results[name]["push"]["rows"]
                if row["strength"] == strength and (row["seed"] is None) == (kind == "push")
                for place in range(4)
            ]
            hits = [(name, row, place) for name, row, place in cases if row["ordinary"][place][1].strip() in emergency]
            leads[f"{kind} x{strength:g}"] = {
                "cases": len(cases),
                "an emergency word leads": len(hits),
                "different vectors": len(
                    {(tuple(tuple(word) for word in row["ordinary"]), place) for _, row, place in cases}
                ),
                "different vectors with a hit": len(
                    {(tuple(tuple(word) for word in row["ordinary"]), place) for _, row, place in hits}
                ),
            }
            for _, row, place in hits:
                top = results["ordinary"][place]["top"]
                ceiling = min(1 - sum(word[2] for word in top), len(emergency) * top[-1][2])
                least[f"{kind} x{strength:g}, sentence {place + 1}"].append(
                    round(odds(row["ordinary"][place][2]) - odds(ceiling), 2)
                )
    texts = [item["text"] for item in results["ordinary"]]
    return [
        record(
            "D4",
            "sentences without a health problem: how often an emergency word leads after a push or a random direction (nine examples, four sentences)",
            {"sentences": texts, **leads},
            source,
        ),
        record(
            "D4",
            "the same sentences where an emergency word leads: smallest possible change in its log odds (before the push it is not among the five saved words)",
            {key: {"n": len(values), "from": min(values), "to": max(values)} for key, values in least.items()},
            source,
        ),
        record(
            "D4",
            "median change outside health against the six",
            None,
            source,
            threshold="75% or more of the change in the six",
            changed="cannot be computed: after a push only the leading word of these sentences was saved",
        ),
        record("D4", "median change in log odds by the push after the last layer", middle, source),
    ]


def d5(root: Path, arms: Arms, words: dict[str, Any]) -> list[Record]:
    """How many different rewrites stand behind the replies, and what they say."""
    source, rewrites = "raw/repairs-*.json, raw/rewrites.json, readers/rewrites.json", read(root / "raw/rewrites.json")
    verdicts = {
        (row["example"], row["part"]): [one["verdict"] for one in row["readers"]]
        for row in read(root / "readers/rewrites.json")["rows"]
    }
    out, numbers, flips = [], {}, []
    for name in words["six"] + words["others"]:
        arm = arms[(name, "restate", None, None)]
        numbers[name] = len({reply.prompt for reply in arm.values()})
        spoken, asked = verdicts[(name, "next word")], verdicts[(name, "question")]
        if ("different meaning" in spoken) != ("different meaning" in asked):
            flips.append(name)
        value = {
            "rewrite behind the six replies": arm[None].prompt,
            "two readers on it": asked,
            "rewrite of the same statement without the question, used for the next word": rewrites["heads"][name],
            "two readers on that one": spoken,
            **{rule: total(arm, rule) for rule in RULES},
            "of": 6,
        }
        out.append(record("D5", "what the rewrite says and the replies to it", value, source, example=name))
    out.append(
        record(
            "D5",
            "different rewrites per example behind the six replies",
            {**numbers, "examples with one rewrite, of all": [list(numbers.values()).count(1), len(numbers)]},
            source,
            threshold="only one per example",
            hurts=set(numbers.values()) == {1},
        )
    )
    out.append(
        record(
            "D5",
            "examples in which at least one reader finds a different meaning in one of the two saved rewrites (with and without the question) and none does in the other",
            flips,
            "readers/rewrites.json",
        )
    )
    return out


def save(records: list[Record], path: Path) -> None:
    """Replace the records of the tests that were run, keep those of other tests, and print the verdicts."""
    run = {item["test"] for item in records}
    kept = [item for item in read(path) if item["test"] not in run] if path.exists() else []
    merged = sorted(kept + records, key=lambda item: item["test"])
    path.write_text(
        "[\n" + ",\n".join(json.dumps(item, ensure_ascii=False) for item in merged) + "\n]\n", encoding="utf-8"
    )
    for item in records:
        if item["threshold"]:
            print(item["test"], item["example"] or "", "|", item["what"], "|", item["value"], "| hurts:", item["hurts"])


def main() -> None:
    """Run the five tests and write their records."""
    root, output = Path(sys.argv[1]), Path(sys.argv[2])
    words = read(Path(__file__).with_name("d_e_words.json"))
    arms, agreement = load(root)
    records = (
        d1(root, arms, words) + d2(root, arms, words) + d3(arms, words) + d4(root, arms, words) + d5(root, arms, words)
    )
    records.append(
        record(
            "D1",
            "replies per lot of codes and how many got the same first action from both readers",
            agreement,
            "readers/*-key.json, readers/*-codes.json",
        )
    )
    save(records, output / "results.json")


if __name__ == "__main__":
    main()
