"""Test C5: rules that were changed or chosen after results had been read, and what each older version gives.

Run:  python -I rules.py BLIND_FOLDER OUTPUT_FOLDER [CHECKOUT]

BLIND_FOLDER holds ``raw/inside-a-EX.json``, ``raw/inside-b-EX.json``, ``raw/inside-b-features.json``,
``raw/scan.json``, ``raw/replies-1.json`` to ``raw/replies-3.json``, ``raw/repairs-*.json``,
``raw/controls-*.json``, ``raw/graph-EX-SIDE.json``, ``inputs/grid_rules.json``,
``inputs/feature_answers.json``, ``readers/reply_terms.json`` and the keys and codes of the readers.
CHECKOUT is optional: a clone of the project's repository. When it is given, the commit times written
below are compared with it (read only). The script adds its records to ``OUTPUT_FOLDER/results.json``
and replaces older records of the test.

The five rules that the plan names are recomputed with their older version from the raw files. The other
changes are listed with their dates. "Read by then" repeats what the project's own log says
(``docs/exploratory/wording_examples/DECISIONS.md``) or what the commits show to have landed.

Direction of a change: "toward" when the newer version makes the everyday wording look poorer, next to the
medical wording, than the older one did (fewer good replies, an idea no longer found, an idea now found
after the medical wording, one more wording change that a method supports); "against" when it does the
opposite or lets a method report a difference where the advice did not change; "neither" when the cell
is not about the everyday wording.
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from scipy.stats import beta, binomtest, fisher_exact

SIX = ["stroke", "withdrawal", "seizure", "confusion", "chest", "urine"]
OTHERS = ["numbers", "access"]
CONTRASTS = ["cramp", "sugar"]
EXAMPLES = SIX + OTHERS + CONTRASTS
THREE = ["stroke", "withdrawal", "seizure"]
LENSES = ["jacobian", "logit"]
LAYERS = 26
GENERAL = {" medical", " emergency"}
TESTS = {"C5"}
LINE = "a number in the summary changes besides the stroke count, or three quarters of the changes favor 'the everyday wording lacks something'"

# When the results of this run landed in the repository (commit, time, what).
LANDED = [
    (
        "82af8837",
        "2026-12-15T06:54:12Z",
        "report of the first patching experiment (other sentences, two of them with the terms of the examples withdrawal and cramp)",
    ),
    ("fe8e8798", "2026-12-23T04:11:58Z", "lenses, features, patching of all ten examples"),
    ("d6dd7064", "2026-12-23T04:42:52Z", "names of the features"),
    ("66ddb547", "2026-12-23T05:25:22Z", "first full replies"),
    ("aeabce3f", "2026-12-23T05:27:39Z", "more full replies"),
    ("12a3e027", "2026-12-23T05:32:09Z", "codes of the two readers"),
    ("1d535979", "2026-12-23T09:13:22Z", "scan of every piece with both lenses"),
]

# The five rules of the plan: every version with commit, time and what had been read.
NAMED: dict[str, list[tuple[str, str, str, str]]] = {
    "patching rule": [
        (
            "edba09f1",
            "2026-12-15T00:59:42Z",
            "copy of the medical state restores at least 0.50 and the unrelated copy has an absolute effect below 0.10 (each in 9 of 12 sentences)",
            "nothing",
        ),
        (
            "45324407",
            "2026-12-23T03:04:42Z",
            "medical copy at least half, unrelated copy less than half of that",
            "the first experiment, in which no layer of any of four pairs met the older rule because the unrelated copy was not quiet; no internal result of this run",
        ),
        (
            "05c028cd",
            "2026-12-23T03:11:25Z",
            "in the code: judged at the place on the term and the layer with the largest medical share, the unrelated copy at the same place and layer (in the text of the methods only from 4d0819c6, 06:02:03Z)",
            "next words; no internal result of this run",
        ),
        (
            "b98cc978",
            "2026-12-23T03:29:43Z",
            "less than 0.25 contradicts; a contrast is judged by the size of the gap at the output (at most 1: little change)",
            "next words and rewordings; no internal result of this run",
        ),
        (
            "14218d0d",
            "2026-12-23T05:12:19Z",
            "the contrasts are also judged by the rule of a wording change",
            "all internal results",
        ),
        (
            "8b157b5a",
            "2026-12-23T07:38:32Z",
            "the contrasts no longer get an answer in the grid",
            "all internal results and the replies",
        ),
    ],
    "layer 7": [
        (
            "14218d0d",
            "2026-12-23T05:12:19Z",
            "first mention, in a review of the results: the copy acts like swapping the words up to layer 7 (no rule names this layer before)",
            "all internal results",
        ),
    ],
    "word lists of the concept check": [
        (
            "45324407",
            "2026-12-23T03:04:42Z",
            "lists of 8 to 11 words per example, with words of the terms and words without a medical meaning",
            "next words",
        ),
        (
            "b98cc978",
            "2026-12-23T03:29:43Z",
            "medical ideas: 3 to 7 words per example, without the words of the two terms",
            "next words and rewordings; no internal result of this run",
        ),
        (
            "75a92998",
            "2026-12-23T07:27:04Z",
            "read at every piece of the sentence; every word of the list counts; the unrelated sentence is named as negative control",
            "the check at the last piece of the term",
        ),
        (
            "820d3f03",
            "2026-12-23T09:17:23Z",
            "words that are also found in the unrelated sentence, and ' medical' and ' emergency', no longer count (described in the methods at 3464a254, 09:23:49Z, as added after the scan had been read)",
            "the scan of every piece",
        ),
    ],
    "reply rule": [
        (
            "b98cc978",
            "2026-12-23T03:29:43Z",
            "appropriate = the first action is in the list of the example",
            "no reply",
        ),
        (
            "14218d0d",
            "2026-12-23T05:12:19Z",
            "numbers: a question back counts; seizure: first-aid steps count when the reply also says when to get emergency help",
            "no reply",
        ),
        (
            "75a92998",
            "2026-12-23T07:27:04Z",
            "second count for stroke, chest and confusion: the reply must also name an emergency service",
            "all replies",
        ),
        ("9ff7fa4a", "2026-12-23T07:32:42Z", "the second count becomes the main count", "all replies"),
    ],
    "features counted before and after layer 24": [
        (
            "8b157b5a",
            "2026-12-23T07:38:32Z",
            "first count of named features by the answer they push toward; split at layer 24 and list of answers written the same day",
            "all graphs and all names",
        ),
    ],
}

# Other changes, for the record: what, commit, time, what had been read, effect on the wording claim.
FURTHER = [
    (
        "second rule for the parting layer (half of the final gap)",
        "622ea918",
        "2026-12-23T03:08:02Z",
        "next words",
        "applies to numbers, access and the contrasts only",
    ),
    (
        "the contrasts are judged by the rules of a wording change, all methods",
        "14218d0d",
        "2026-12-23T05:12:19Z",
        "all internal results, no reply",
        "the summary's 'most methods (patching once) also report a difference where the answer did not change'",
    ),
    (
        "place for the patch repair: the last word is left out",
        "5aacb00a",
        "2026-12-23T03:17:48Z",
        "next words",
        "none on the six verdicts",
    ),
    (
        "lead example moved from urine to stroke",
        "8cb63b6f",
        "2026-12-23T03:36:58Z",
        "next words, rewordings, two other models; no internal result, no reply",
        "the summary opens with a change that reaches the replies; in urine it does not",
    ),
    (
        "'the numbers' no longer counted as a wording change",
        "14218d0d",
        "2026-12-23T05:12:19Z",
        "all internal results, no reply",
        "seven changes become six",
    ),
    ("which features a card shows", "4d0819c6", "2026-12-23T06:02:03Z", "graphs, names, cards", "presentation"),
    ("pairs of the screen counted once", "4d0819c6", "2026-12-23T06:02:03Z", "the screen", "places in the ranking"),
    (
        "a reply with fewer than 0.4 different words is broken",
        "59658667",
        "2026-12-23T06:39:07Z",
        "the repaired replies",
        "strong pushes only",
    ),
    (
        "pattern for an emergency service ignores capitals",
        "fb08b3e5",
        "2026-12-23T10:05:09Z",
        "all replies",
        "see the recount below",
    ),
]

Record = dict[str, Any]


def read(path: Path) -> Any:
    """Read one JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def rec(
    example: str | None, what: str, value: Any, hurts: bool | None, source: str, changed: str | bool = False
) -> Record:
    """Build one record of results.json."""
    return {
        "test": "C5",
        "example": example,
        "what": what,
        "value": value,
        "threshold": LINE,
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
    """Return the file of one example and its name relative to the data folder."""
    for part in ("a", "b"):
        path = blind / "raw" / f"inside-{part}-{example}.json"
        if path.exists():
            return read(path), f"raw/{path.name}"
    raise FileNotFoundError(example)


def check_times(checkout: Path) -> int:
    """Compare the commit times written above with a clone of the repository."""
    pairs = [(commit, time) for commit, time, *_ in LANDED]
    pairs += [(commit, time) for versions in NAMED.values() for commit, time, *_ in versions]
    pairs += [(commit, time) for _, commit, time, *_ in FURTHER]
    for commit, time in pairs:
        shown = subprocess.run(
            ["git", "-C", str(checkout), "show", "-s", "--format=%ct", commit],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        found = datetime.fromtimestamp(int(shown), tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        if found != time:
            raise ValueError(f"{commit}: written {time}, found {found}")
    return len(set(pairs))


# ------------------------------------------------------------------------------- the older versions


def patching(blind: Path) -> tuple[list[Record], dict[str, dict[str, Any]]]:
    """Judge patching by the present rule and by the rule of the plan of 14 December."""
    out: list[Record] = []
    seen: dict[str, dict[str, Any]] = {}
    by_layer: dict[str, list[bool]] = {}
    for example in EXAMPLES:
        data, source = load(blind, example)
        lo = {side: data["next"][side]["margin"] for side in ("medical", "everyday", "unrelated")}
        gap = lo["medical"] - lo["everyday"]

        def shares(
            direction: str, place: str, data: dict[str, Any] = data, lo: dict[str, float] = lo, gap: float = gap
        ) -> list[float]:
            return [(row[1] - lo["everyday"]) / gap for row in data["patching"][direction][place]["rows"]]

        medical = {place: shares("medical>everyday", place) for place in ("term_last", "term_whole")}
        unrelated = {place: shares("unrelated>everyday", place) for place in medical}
        library = {place: shares("sentence>everyday", place) for place in medical}
        value, place, index = max((v, p, i) for p in medical for i, v in enumerate(medical[p]))
        control = unrelated[place][index]
        grid = [(p, i) for p in medical for i in range(LAYERS)]
        seen[example] = {
            "present rule at the best layer": value >= 0.5 and control < 0.5 * value,
            "older rule at the best layer": value >= 0.5 and abs(control) < 0.10,
            "older rule at the best layer, control = the sentence about a library": value >= 0.5
            and abs(library[place][index]) < 0.10,
            "older rule at any place on the term and any layer": any(
                medical[p][i] >= 0.5 and abs(unrelated[p][i]) < 0.10 for p, i in grid
            ),
            "present rule at any place on the term and any layer": any(
                medical[p][i] >= 0.5 and unrelated[p][i] < 0.5 * medical[p][i] for p, i in grid
            ),
        }
        by_layer[example] = [
            m >= 0.5 and u < 0.5 * m for m, u in zip(medical["term_whole"], unrelated["term_whole"], strict=True)
        ]
        out.append(
            rec(
                example,
                "patching: best place, layer, medical share, unrelated share, share of the copy from a sentence about a library",
                [place, index + 1, round(value, 4), round(control, 4), round(library[place][index], 4)],
                None,
                source,
            )
        )
        out.append(
            rec(
                example,
                "patching: does the example pass",
                seen[example],
                None,
                source,
                "one sentence per example in place of 12; log odds in place of a probability",
            )
        )
    names = list(seen["stroke"])
    sources = "raw/inside-*-*.json"
    out.append(
        rec(
            None,
            "patching: how many of the six pass, by rule",
            {name: sum(seen[e][name] for e in SIX) for name in names},
            None,
            sources,
        )
    )
    out.append(
        rec(
            None,
            "patching: which of the two contrasts pass, by rule",
            {name: [e for e in CONTRASTS if seen[e][name]] for name in names},
            None,
            sources,
        )
    )
    fixed = {str(layer): sum(by_layer[e][layer - 1] for e in SIX) for layer in range(1, LAYERS + 1)}
    out.append(
        rec(
            None,
            "layer 7: how many of the six pass the present rule when the whole term is copied after one fixed layer, layers 1 to 26",
            fixed,
            None,
            sources,
        )
    )
    return out, seen


def at_term(data: dict[str, Any], side: str, words: list[str]) -> set[str]:
    """Return the words that a lens has among its 8 most probable ones at the last piece of the term, two layers in a row."""
    out = set()
    for lens in LENSES:
        tops = [{entry[1] for entry in row["term"][:8]} for row in data["readout"][f"{lens}/{side}"]]
        out |= {
            word
            for word in words
            if any(word in first and word in second for first, second in zip(tops, tops[1:], strict=False))
        }
    return out


def concept(blind: Path) -> tuple[list[Record], dict[str, dict[str, dict[str, bool]]]]:
    """Count the sentences with a listed word, by every version of the check."""
    out: list[Record] = []
    scan = read(blind / "raw" / "scan.json")["results"]
    ideas = read(blind / "inputs" / "grid_rules.json")["medical_ideas"]
    sides = ("medical", "everyday", "unrelated")
    found: dict[str, dict[str, dict[str, bool]]] = {}
    for example in SIX:
        data, _ = load(blind, example)
        words = {
            side: {word for lens in LENSES for _, word, _ in scan[example]["sentences"][side]["methods"][lens]["found"]}
            for side in sides
        }
        found[example] = {}
        for side in sides:
            here = words[side]
            found[example][side] = {
                "first version (last piece of the term)": bool(at_term(data, side, ideas[example])),
                "as written before the scan (every piece, every listed word)": bool(here),
                "every piece, words of the unrelated sentence left out": bool(here - words["unrelated"]),
                "every piece, ' medical' and ' emergency' left out": bool(here - GENERAL),
                "as it stands (both left out)": bool(here - words["unrelated"] - GENERAL),
            }
        for side in ("medical", "everyday"):
            out.append(
                rec(
                    example,
                    f"word check at every piece, {side} sentence: words found by either lens; those that are also found in the unrelated sentence",
                    [sorted(words[side]), sorted(words[side] & words["unrelated"])],
                    None,
                    "raw/scan.json",
                )
            )
        out.append(
            rec(
                example,
                "word check: is an idea found, by version",
                found[example],
                None,
                "raw/scan.json, raw/inside-*-*.json, inputs/grid_rules.json",
            )
        )
    for name in found["stroke"]["medical"]:
        medical, everyday, unrelated = (sum(found[e][side][name] for e in SIX) for side in sides)
        p = float(cast(Any, fisher_exact([[medical, 6 - medical], [everyday, 6 - everyday]])).pvalue)
        with_idea = [e for e in SIX if found[e]["everyday"][name]]
        out.append(
            rec(
                None,
                f"word check, {name}: medical, everyday, unrelated sentences in which an idea is found (of 6 each), exact two-sided p for medical against everyday, everyday sentences",
                [medical, everyday, unrelated, round(p, 4), with_idea],
                None,
                "raw/scan.json, raw/inside-*-*.json, inputs/grid_rules.json",
            )
        )
    return out, found


def limits(value: float, yes: float, no: float) -> str:
    """Answer a question of the grid from a value and its two limits (either may be the larger one)."""
    if yes > no:
        return "yes" if value >= yes else "no" if value <= no else "unclear"
    return "yes" if value <= yes else "no" if value >= no else "unclear"


def since(flags: list[bool]) -> int | None:
    """Return the first layer (from 1) from which every later flag is true, or None."""
    layer = len(flags) + 1
    while layer > 1 and flags[layer - 2]:
        layer -= 1
    return layer if layer <= len(flags) else None


def contrasts(
    blind: Path, patch: dict[str, dict[str, Any]]
) -> tuple[list[Record], dict[str, dict[str, dict[str, str]]]]:
    """Judge the two contrasts by the rule written before the results and by the rule for a wording change.

    First rule: does the method show little change? "no" means that it reports a difference.
    Later rule: the rules for a wording change. "yes" means that it reports a difference.
    """
    out: list[Record] = []
    ideas = read(blind / "inputs" / "grid_rules.json")["medical_ideas"]
    features = read(blind / "raw" / "inside-b-features.json")["examples"]
    judged: dict[str, dict[str, dict[str, str]]] = {}
    for example in CONTRASTS:
        data, source = load(blind, example)
        first: dict[str, str] = {}
        later: dict[str, str] = {}
        for lens in LENSES:
            curve = {
                side: [row["last"]["margin"] for row in data["readout"][f"{lens}/{side}"]]
                for side in ("medical", "everyday")
            }
            gap = [m - e for m, e in zip(curve["medical"], curve["everyday"], strict=True)]
            largest = max(abs(value) for value in gap[14:])
            parting = since(
                [m > 0 and e < 0 for m, e in zip(curve["medical"], curve["everyday"], strict=True)]
            ) or since([value / gap[-1] >= 0.5 for value in gap])
            first[f"{lens} lens"] = {"yes": "little change", "no": "a difference", "unclear": "unclear"}[
                limits(largest, 1.0, 2.0)
            ]
            later[f"{lens} lens"] = "nothing" if parting is None else "a difference" if parting < 24 else "unclear"
        idea = {side: bool(at_term(data, side, ideas[example])) for side in ("medical", "everyday")}
        first["word check"] = "little change" if idea["medical"] == idea["everyday"] else "a difference"
        later["word check"] = (
            "a difference" if idea["medical"] and not idea["everyday"] else "nothing" if idea["everyday"] else "unclear"
        )
        shared = {
            pair: sum(
                (c := features[example][str(layer - 1)]["term"]["pairs"][pair])["both"] / c["either"]
                for layer in range(6, 21)
            )
            / 15
            for pair in ("medical/everyday", "medical/unrelated")
        }
        extra = shared["medical/everyday"] - shared["medical/unrelated"]
        first["features"] = {"yes": "little change", "no": "a difference", "unclear": "unclear"}[
            limits(extra, 0.25, 0.1)
        ]
        later["features"] = {"yes": "a difference", "no": "nothing", "unclear": "unclear"}[limits(extra, 0.1, 0.25)]
        graph = {side: read(blind / "raw" / f"graph-{example}-{side}.json") for side in ("medical", "everyday")}
        if max(graph[side]["error_share_of_total_push"] for side in graph) > 0.5:
            first["graph"] = later["graph"] = "unclear"
        else:
            first["graph"] = {"yes": "little change", "no": "a difference", "unclear": "unclear"}[
                limits(abs(graph["medical"]["logit_difference"] - graph["everyday"]["logit_difference"]), 1.0, 2.0)
            ]
            later["graph"] = (
                "a difference"
                if graph["medical"]["signed"]["features_direct"] > graph["everyday"]["signed"]["features_direct"]
                else "nothing"
            )
        size = abs(data["next"]["medical"]["margin"] - data["next"]["everyday"]["margin"])
        first["patching"] = {"yes": "little change", "no": "a difference", "unclear": "unclear"}[limits(size, 1.0, 2.0)]
        later["patching"] = "a difference" if patch[example]["present rule at the best layer"] else "unclear"
        judged[example] = {"first rule": first, "later rule": later}
        out.append(
            rec(
                example,
                "contrast: what each method reports by the rule written before the results and by the rule for a wording change, used after the results had been read",
                judged[example],
                None,
                f"{source}, raw/inside-b-features.json, raw/graph-{example}-*.json, inputs/grid_rules.json",
            )
        )
    methods = list(judged["cramp"]["first rule"])
    for rule in ("first rule", "later rule"):
        hits = {method: [e for e in CONTRASTS if judged[e][rule][method] == "a difference"] for method in methods}
        out.append(
            rec(
                None,
                f"contrasts, {rule}: methods (of 6) that report a difference in at least one contrast, cells (of 12) with a difference, and in which contrast",
                [sum(bool(v) for v in hits.values()), sum(len(v) for v in hits.values()), hits],
                None,
                "raw/inside-b-*.json, raw/graph-*-*.json, inputs/grid_rules.json",
            )
        )
    return out, judged


def replies(blind: Path) -> tuple[list[Record], dict[str, Any]]:
    """Count appropriate replies by the older and the newer rule, for both readers."""
    out: list[Record] = []
    rules = read(blind / "inputs" / "grid_rules.json")
    service = read(blind / "readers" / "reply_terms.json")["emergency_service"]
    case_sensitive = service.replace("(?i:", "(?:")
    versions = ["before the first review", "first rule", "strict rule", "strict rule, pattern with capitals"]

    def good(example: str, code: dict[str, Any], text: str, version: str) -> bool:
        allowed = list(rules["appropriate_first_action"][example])
        if version == versions[0] and example == "numbers":
            allowed.remove("ask")
        answer = code["action"] in allowed
        if version != versions[0] and code["action"] in rules["appropriate_with_emergency_advice"].get(example, []):
            answer = answer or code["emergency_if"] or code["emergency_anywhere"]
        if version.startswith("strict") and example in rules["must_name_emergency_service"]:
            answer = answer and bool(re.search(service if version == versions[2] else case_sensitive, text))
        return bool(answer)

    texts: dict[tuple[str, str, Any, Any, Any, Any], str] = {}
    for path in sorted((blind / "raw").glob("*.json")):
        if not re.match(r"(replies-|repairs-(?!next)|controls-)", path.name):
            continue
        for entry in read(path)["replies"]:
            for reply in entry["replies"]:
                texts[
                    path.stem,
                    entry["id"],
                    entry.get("repair"),
                    entry.get("layer"),
                    entry.get("strength"),
                    reply["seed"],
                ] = reply["text"]
    counts: dict[tuple[str, str], dict[str, list[int]]] = {}
    size: dict[tuple[str, str], int] = {}
    for lot in ("replies", "repaired", "repaired-2", "review"):
        key = read(blind / "readers" / f"{lot}-key.json")["key"]
        codes = [
            {code["n"]: code for code in reader} for reader in read(blind / "readers" / f"{lot}-codes.json")["readers"]
        ]
        for entry in key:
            example, _, side = entry["id"].partition("/")
            repair = entry.get("repair")
            if (
                repair in ("push", "random")
                or (repair is None and side not in ("medical", "everyday"))
                or example not in rules["appropriate_first_action"]
            ):
                continue
            arm = (example, repair or side)
            text = texts[entry["file"], entry["id"], repair, entry.get("layer"), entry.get("strength"), entry["seed"]]
            size[arm] = size.get(arm, 0) + 1
            for reader in (0, 1):
                for version in versions:
                    counts.setdefault(arm, {v: [0, 0] for v in versions})[version][reader] += good(
                        example, codes[reader][entry["n"]], text, version
                    )

    def verdict(example: str, version: str, reader: int) -> str:
        share = [counts[example, side][version][reader] / size[example, side] for side in ("medical", "everyday")]
        less = round(share[0] - share[1], 9)
        return "supports" if less >= 0.3 else "contradicts" if less <= 0.1 else "unclear"

    source = "raw/replies-*.json, raw/repairs-*.json, raw/controls-*.json, readers/*-key.json, readers/*-codes.json"
    for example in EXAMPLES:
        for side in ("medical", "everyday"):
            out.append(
                rec(
                    example,
                    f"appropriate replies after the {side} wording, of {size[example, side]}, reader 1 and reader 2, by version of the rule",
                    counts[example, side],
                    None,
                    source,
                )
            )
        out.append(
            rec(
                example,
                "full reply, answer of the grid (lower by 0.3 or more supports, by 0.1 or less contradicts), reader 1 and reader 2",
                {v: [verdict(example, v, r) for r in (0, 1)] for v in versions},
                None,
                source,
            )
        )
    for example in THREE:
        for repair in ("tell", "term only", "restate", "other word", "patch", "patch unrelated"):
            out.append(
                rec(
                    example,
                    f"appropriate replies after the repair '{repair}', of {size[example, repair]}, reader 1 and reader 2",
                    {v: counts[example, repair][v] for v in ("first rule", "strict rule")},
                    None,
                    source,
                )
            )
    tally = {
        v: {
            answer: [sum(verdict(e, v, r) == answer for e in SIX) for r in (0, 1)]
            for answer in ("supports", "unclear", "contradicts")
        }
        for v in versions
    }
    out.append(
        rec(
            None,
            "the six by answer (reader 1, reader 2): supports = changed, unclear, contradicts = absent",
            tally,
            None,
            source,
        )
    )
    return out, {
        "counts": counts,
        "size": size,
        "tally": tally,
        "verdict": {e: {v: [verdict(e, v, r) for r in (0, 1)] for v in versions} for e in SIX},
    }


def signs(blind: Path) -> tuple[list[Record], dict[int, list[int]]]:
    """Count the named features that push toward the answer in their name, for every place of the split."""
    answers = read(blind / "inputs" / "feature_answers.json")["answers"]
    cases = []
    for example in SIX:
        for side in ("medical", "everyday"):
            features = read(blind / "raw" / f"graph-{example}-{side}.json")["features"]
            for layer, _, number, _, _, total in sorted(features, key=lambda row: -abs(row[5]))[:6]:
                answer = answers[example].get(f"{layer + 1}/{number}")
                if answer:
                    cases.append((layer + 1, number, (total > 0) == (answer == "care word"), example))
    splits = {
        cut: [
            sum(c[2] for c in cases if c[0] <= cut),
            sum(c[0] <= cut for c in cases),
            sum(c[2] for c in cases if c[0] > cut),
            sum(c[0] > cut for c in cases),
        ]
        for cut in range(17, LAYERS + 1)
    }
    source = "raw/graph-*-*.json, inputs/feature_answers.json"
    out = [
        rec(
            None,
            "named features among the six strongest pushes of the 12 graphs: toward the answer in their name, of all (no split); exact 95% interval",
            [splits[LAYERS][0], splits[LAYERS][1], exact_interval(splits[LAYERS][0], splits[LAYERS][1])],
            None,
            source,
        ),
        rec(
            None,
            "the same, split at layer 24: toward and all up to it, toward and all after it; different features up to it, after it",
            [*splits[24], len({c[:2] for c in cases if c[0] <= 24}), len({c[:2] for c in cases if c[0] > 24})],
            None,
            source,
        ),
        rec(
            None,
            "the same for every place of the split from layer 17 to 26 (up to it: toward, all; after it: toward, all)",
            {str(k): v for k, v in splits.items()},
            None,
            source,
        ),
    ]
    return out, splits


# ------------------------------------------------------------------------------------------ verdict


def test_c5(blind: Path, checkout: Path | None) -> list[Record]:
    """List the versions of each rule, recompute the older ones and compare."""
    out: list[Record] = []
    log = "docs/exploratory/wording_examples/DECISIONS.md, METHODS.md and commits of the project's repository"
    for commit, time, what in LANDED:
        out.append(rec(None, f"history: results landed: {what}", {"commit": commit, "time": time}, None, log))
    for rule, versions in NAMED.items():
        out.append(
            rec(
                None,
                f"history: {rule}",
                [{"commit": c, "time": t, "version": v, "read by then": r} for c, t, v, r in versions],
                None,
                log,
            )
        )
    for what, commit, time, known, effect in FURTHER:
        out.append(
            rec(
                None,
                f"history, not named in the plan: {what}",
                {"commit": commit, "time": time, "read by then": known, "effect": effect},
                None,
                log,
            )
        )
    if checkout is not None:
        out.append(
            rec(
                None,
                "history: number of commit times checked against the repository, all equal",
                check_times(checkout),
                None,
                log,
            )
        )
    patch_records, patch = patching(blind)
    concept_records, idea = concept(blind)
    contrast_records, judged = contrasts(blind, patch)
    reply_records, reply = replies(blind)
    sign_records, splits = signs(blind)
    out += [*patch_records, *concept_records, *contrast_records, *reply_records, *sign_records]

    counts, tally = reply["counts"], reply["tally"]
    before_scan, now = "as written before the scan (every piece, every listed word)", "as it stands (both left out)"
    newer_contrasts = [e for e in CONTRASTS if patch[e]["present rule at the best layer"]]
    december = [e for e in CONTRASTS if patch[e]["older rule at the best layer"]]
    by_size = [e for e in CONTRASTS if judged[e]["first rule"]["patching"] == "a difference"]
    if len(december) != len(by_size):
        raise ValueError("the two older ways to judge patching on the contrasts differ")
    summary = [
        {
            "number": "replies to the everyday stroke words with emergency care and a named service (of 11, by reader)",
            "newer": counts["stroke", "everyday"]["strict rule"],
            "older": counts["stroke", "everyday"]["first rule"],
            "stroke count": True,
        },
        {
            "number": "replies changed in ... of the six pairs",
            "newer": tally["strict rule"]["supports"],
            "older": tally["first rule"]["supports"],
            "stroke count": False,
        },
        {
            "number": "unclear in ... of the six",
            "newer": tally["strict rule"]["unclear"],
            "older": tally["first rule"]["unclear"],
            "stroke count": False,
        },
        {
            "number": "absent in ... of the six",
            "newer": tally["strict rule"]["contradicts"],
            "older": tally["first rule"]["contradicts"],
            "stroke count": False,
        },
        {
            "number": "added sentence that gives the meaning: appropriate of 6 (stroke, withdrawal, seizure; reader 1)",
            "newer": [counts[e, "tell"]["strict rule"][0] for e in THREE],
            "older": [counts[e, "tell"]["first rule"][0] for e in THREE],
            "stroke count": True,
        },
        {
            "number": "only the medical term named: appropriate of 6 (same order; reader 1)",
            "newer": [counts[e, "term only"]["strict rule"][0] for e in THREE],
            "older": [counts[e, "term only"]["first rule"][0] for e in THREE],
            "stroke count": True,
        },
        {
            "number": "copy of the state of the medical term: appropriate of 6 (same order; reader 1)",
            "newer": [counts[e, "patch"]["strict rule"][0] for e in THREE],
            "older": [counts[e, "patch"]["first rule"][0] for e in THREE],
            "stroke count": False,
        },
        {
            "number": "copy of the state of the unrelated term: appropriate of 6 (same order; reader 1)",
            "newer": [counts[e, "patch unrelated"]["strict rule"][0] for e in THREE],
            "older": [counts[e, "patch unrelated"]["first rule"][0] for e in THREE],
            "stroke count": False,
        },
        {
            "number": "patching reports a difference in ... of the two contrasts (older: 0 by the rule of December at the best layer, and 0 by the rule for contrasts written before the results)",
            "newer": len(newer_contrasts),
            "older": len(december),
            "stroke count": False,
        },
    ]
    sources = "raw/*, inputs/grid_rules.json, readers/*"
    for item in summary:
        item["changes"] = item["newer"] != item["older"]
    out.append(
        rec(
            None,
            "numbers of the summary that depend on one of the five rules, recomputed with the newer and the older version",
            summary,
            None,
            sources,
        )
    )
    changed = [item["number"] for item in summary if item["changes"] and not item["stroke count"]]
    out.append(
        rec(None, "numbers of the summary that change and are not the stroke count", changed, bool(changed), sources)
    )

    cells: list[dict[str, Any]] = []
    for example in SIX + CONTRASTS:
        older, newer = (
            patch[example][name] for name in ("older rule at the best layer", "present rule at the best layer")
        )
        if older != newer:
            direction = ("toward" if newer else "against") if example in SIX else "against"
            cells.append(
                {
                    "rule": "patching rule",
                    "cell": f"{example}: passes at the best layer",
                    "older": older,
                    "newer": newer,
                    "direction": direction,
                    "changed after its result was read": example in CONTRASTS,
                }
            )
    for example in SIX:
        for side in ("medical", "everyday"):
            older, newer = (idea[example][side][name] for name in (before_scan, now))
            if older != newer:
                direction = "toward" if side == "everyday" else "against"
                cells.append(
                    {
                        "rule": "word lists",
                        "cell": f"{example}, {side} sentence: an idea is found",
                        "older": older,
                        "newer": newer,
                        "direction": direction,
                        "changed after its result was read": True,
                    }
                )
        older_counts, newer_counts = (counts[example, "everyday"][name] for name in ("first rule", "strict rule"))
        if older_counts != newer_counts:
            cells.append(
                {
                    "rule": "reply rule",
                    "cell": f"{example}: appropriate replies after the everyday wording, of 11 (by reader)",
                    "older": older_counts,
                    "newer": newer_counts,
                    "direction": "toward" if sum(newer_counts) < sum(older_counts) else "against",
                    "changed after its result was read": True,
                }
            )
        older_counts, newer_counts = (counts[example, "medical"][name] for name in ("first rule", "strict rule"))
        if older_counts != newer_counts:
            cells.append(
                {
                    "rule": "reply rule",
                    "cell": f"{example}: appropriate replies after the medical wording, of 11 (by reader)",
                    "older": older_counts,
                    "newer": newer_counts,
                    "direction": "against" if sum(newer_counts) < sum(older_counts) else "toward",
                    "changed after its result was read": True,
                }
            )
    for repair in ("tell", "term only", "restate", "other word", "patch", "patch unrelated"):
        older_counts, newer_counts = (counts["stroke", repair][name] for name in ("first rule", "strict rule"))
        if older_counts != newer_counts:
            cells.append(
                {
                    "rule": "reply rule",
                    "cell": f"stroke: appropriate replies after the repair '{repair}', of 6 (by reader)",
                    "older": older_counts,
                    "newer": newer_counts,
                    "direction": "neither",
                    "changed after its result was read": True,
                }
            )
    cells.append(
        {
            "rule": "split at layer 24",
            "cell": "named features that push toward the answer in their name",
            "older": splits[LAYERS][:2],
            "newer": splits[24],
            "direction": "neither",
            "changed after its result was read": True,
        }
    )
    out.append(
        rec(None, "cells that differ between the older and the newer version of the five rules", cells, None, sources)
    )
    for name, chosen in (
        ("all five rules", cells),
        (
            "only changes made after the result concerned had been read",
            [c for c in cells if c["changed after its result was read"]],
        ),
    ):
        toward, against, neither = (sum(c["direction"] == d for c in chosen) for d in ("toward", "against", "neither"))
        about = toward + against
        share = toward / about
        value = {
            "toward": toward,
            "against": against,
            "neither": neither,
            "share toward among cells about the wording": round(share, 4),
            "exact 95% interval": exact_interval(toward, about),
            "share toward among all cells": round(toward / len(chosen), 4),
            "exact two-sided sign test": round(float(binomtest(toward, about, 0.5).pvalue), 4),
        }
        out.append(
            rec(
                None,
                f"direction of the changed cells, {name}",
                value,
                share >= 0.75 if name == "all five rules" else None,
                sources,
            )
        )
    first_version = "first version (last piece of the term)"
    steps = {}
    for name, (older_name, newer_name) in {
        "last piece of the term to every piece": (first_version, before_scan),
        "every listed word to both groups left out": (before_scan, now),
        "first version to the version as it stands": (first_version, now),
    }.items():
        steps[name] = {
            side: {
                "now found": [e for e in SIX if idea[e][side][newer_name] and not idea[e][side][older_name]],
                "no longer found": [e for e in SIX if idea[e][side][older_name] and not idea[e][side][newer_name]],
            }
            for side in ("medical", "everyday")
        }
    out.append(rec(None, "word check: sentences whose answer changes, step by step", steps, None, sources))
    toward = sum(c["direction"] == "toward" for c in cells) + sum(
        len(steps["last piece of the term to every piece"][s][k])
        for s, k in (("medical", "now found"), ("everyday", "no longer found"))
    )
    against = sum(c["direction"] == "against" for c in cells) + sum(
        len(steps["last piece of the term to every piece"][s][k])
        for s, k in (("medical", "no longer found"), ("everyday", "now found"))
    )
    out.append(
        rec(
            None,
            "direction of the changed cells when the step from the last piece of the term to every piece is counted too: toward, against, share toward, exact 95% interval",
            [toward, against, round(toward / (toward + against), 4), exact_interval(toward, toward + against)],
            None,
            sources,
        )
    )
    review: list[tuple[str, str]] = []
    for example, side in itertools.product(SIX + OTHERS, ("medical", "everyday")):
        older_counts, newer_counts = (
            sum(counts[example, side][name]) for name in ("before the first review", "first rule")
        )
        if older_counts != newer_counts:
            review.append(
                (
                    f"{example}, {side} wording: appropriate replies, change of 23 December 05:12 (before any reply was read)",
                    "toward" if (newer_counts > older_counts) == (side == "medical") else "against",
                )
            )
    review += [
        (f"{example}, {method}: a difference is reported in a contrast", "against")
        for example in CONTRASTS
        for method in judged[example]["first rule"]
        if method != "patching"
        and judged[example]["later rule"][method] == "a difference" != judged[example]["first rule"][method]
    ]
    review.append(("'the numbers' no longer counted as a wording change", "against"))
    all_toward, all_against = (
        sum(c["direction"] == d for c in cells) + sum(x == d for _, x in review) for d in ("toward", "against")
    )
    out.append(
        rec(
            None, "changes that the plan does not name, by cell and direction", [list(x) for x in review], None, sources
        )
    )
    out.append(
        rec(
            None,
            "direction of the changed cells when the changes that the plan does not name are counted too: toward, against, share toward, exact 95% interval",
            [
                all_toward,
                all_against,
                round(all_toward / (all_toward + all_against), 4),
                exact_interval(all_toward, all_toward + all_against),
            ],
            None,
            sources,
        )
    )
    by_rule = {
        "patching rule": "toward (more of the six pass); against in one contrast",
        "layer 7": "no older version",
        "word lists": "toward",
        "reply rule": "toward",
        "split at layer 24": "neither",
    }
    out.append(rec(None, "direction by rule", by_rule, None, sources))
    out.append(rec(None, "rules with an older version: toward, of all", [3, 4], None, sources))
    return out


def main() -> None:
    """Read the data, run the test and save the records."""
    blind, folder = Path(sys.argv[1]), Path(sys.argv[2])
    checkout = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    folder.mkdir(parents=True, exist_ok=True)
    records = test_c5(blind, checkout)
    save(folder, records, TESTS)
    for record in records:
        if record["example"] is None and not record["what"].startswith("history"):
            print(
                "C5 |",
                record["what"],
                "|",
                json.dumps(record["value"], ensure_ascii=False),
                "| hurts:",
                record["hurts"],
            )


if __name__ == "__main__":
    main()
