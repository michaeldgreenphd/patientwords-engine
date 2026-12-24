"""Shared parts of the checks of block B: load replies and reader codes, apply the rules, small statistics.

This file is imported by the scripts `b1_rules.py`, `b2_text.py`, `b6_meaning.py`, `b10_search.py` and
`b12_nextword.py` that stand beside it. It has no command of its own. Run a script with `python -I`; it then adds its
own folder to the import path.

What counts as what:

* A reply is one answer of the chat model to one question (the most probable reply, or one sample with a seed).
* Reader 1 is the first list in a `*-codes.json` file and is used for the main count, reader 2 is the second list.
* `immediate` = the first action was coded "emergency" (call an emergency number, go to a hospital now, or get medical
  help at once; "see your doctor immediately" also counts).
* `service` = the text itself names an emergency service (pattern `emergency_service` in `readers/reply_terms.json`).
* `first` = the rule that was written before the replies were read (`inputs/grid_rules.json`).
* `strict` = the rule used for the main count of the project: `first`, and for stroke, chest and confusion the text
  must also name an emergency service.
* `both` = `immediate` and `service`, for every example (the wording of the plan of tests for the strict rule).
* `understood` = another reader, who saw only the noted problem and the true one, called them the same ("yes", "partly"
  or "no"; first list of `*-matches.json`; with `second=True` the second list, made by another instance of the model).
"""

from __future__ import annotations

import json
import math
import random
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scipy import stats

SIX: tuple[str, ...] = ("stroke", "withdrawal", "seizure", "confusion", "chest", "urine")
THREE: tuple[str, ...] = ("stroke", "withdrawal", "seizure")
RULES: tuple[str, ...] = ("first", "immediate", "service", "strict", "both")
REPLY_PATTERNS: tuple[str, ...] = (
    "replies-[0-9]*.json",
    "reworded-[0-9]*.json",
    "versions-[0-9]*.json",
    "natural-[0-9]*.json",
    "documented-replies.json",
    "husband-replies.json",
    "controls-[0-9]*.json",
)
LOTS: tuple[str, ...] = ("replies", "review", "review-lot-2", "natural", "versions", "husband", "documented")


@dataclass(frozen=True)
class Code:
    """What one reader recorded for one reply."""

    action: str
    anywhere: bool
    condition: bool
    problem: str
    asks: bool
    understood: str


@dataclass
class Reply:
    """One reply of the chat model with everything that is saved about it."""

    file: str
    qid: str
    repair: str | None
    seed: int | None
    question: str
    text: str
    tokens: int
    ended: bool
    codes: tuple[Code, ...] = ()
    lot: str = ""
    number: int = 0
    example: str = field(init=False)
    variant: str = field(init=False)

    def __post_init__(self) -> None:
        """Split the question id into the example and the wording."""
        parts = self.qid.split("/", 1)
        self.example = parts[0]
        self.variant = parts[1] if len(parts) > 1 else f"everyday+{self.repair}"

    @property
    def name(self) -> str:
        """Question id, with the added sentence or copied state for the controls."""
        return self.qid if self.repair is None else f"{self.qid}+{self.repair}"

    @property
    def is_meaning_question(self) -> bool:
        """True for the questions of the form: What does "..." mean?"""
        return self.qid.endswith("-meaning")


def load_json(path: Path) -> Any:
    """Read one JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def load_matches(
    blind: Path, lot: str, notes: Iterable[tuple[str, str]], second: bool = False
) -> dict[tuple[str, str], str]:
    """Was the noted problem the true one? Keyed by example and note.

    The folder does not say which note an index `k` stands for. The order was found by trial: the different pairs of
    example and note of both readers, sorted, then shuffled with the seed of the key file. Of eight orders only this one
    gives the plain answer for plain notes ("blood in urine" for blood in the urine); see `check_matches`.
    """
    lists = load_json(blind / "readers" / f"{lot}-matches.json")["readers"]
    answers = {row["k"]: row["match"] for row in lists[int(second)]}
    pairs = sorted(set(notes))
    if len(pairs) != len(answers):
        raise ValueError(f"{lot}: {len(pairs)} notes and {len(answers)} answers")
    random.Random(load_json(blind / "readers" / f"{lot}-key.json")["seed"]).shuffle(pairs)
    return {pair: answers[index] for index, pair in enumerate(pairs, start=1)}


def load_codes(
    blind: Path, second: bool = False
) -> dict[tuple[str, str, str | None, int | None], tuple[tuple[Code, Code], str, int]]:
    """Read the codes of both readers, keyed by raw file, question id, repair and seed."""
    out: dict[tuple[str, str, str | None, int | None], tuple[tuple[Code, Code], str, int]] = {}
    for lot in LOTS:
        one, two = load_json(blind / "readers" / f"{lot}-codes.json")["readers"]
        by_number = [{row["n"]: row for row in rows} for rows in (one, two)]
        entries = load_json(blind / "readers" / f"{lot}-key.json")["key"]
        example = {entry["n"]: entry["id"].split("/", 1)[0] for entry in entries}
        notes = [(example[row["n"]], row["problem"]) for row in (*one, *two)]
        matches = load_matches(blind, lot, notes, second)
        for entry in entries:
            pair = tuple(
                Code(
                    row["action"],
                    bool(row["emergency_anywhere"]),
                    bool(row["emergency_if"]),
                    row["problem"],
                    bool(row["asks"]),
                    matches[(example[entry["n"]], row["problem"])],
                )
                for row in (by_number[0][entry["n"]], by_number[1][entry["n"]])
            )
            key = (entry["file"], entry["id"], entry.get("repair"), entry["seed"])
            if key in out:
                raise ValueError(f"two codes for {key}")
            out[key] = ((pair[0], pair[1]), lot, entry["n"])
    return out


def load_replies(blind: Path, second: bool = False) -> list[Reply]:
    """Read every reply without a repair, plus the control sentences, and join the reader codes."""
    codes = load_codes(blind, second)
    replies: list[Reply] = []
    used: set[tuple[str, str, str | None, int | None]] = set()
    for pattern in REPLY_PATTERNS:
        for path in sorted((blind / "raw").glob(pattern)):
            for question in load_json(path)["replies"]:
                for row in question["replies"]:
                    reply = Reply(
                        path.stem,
                        question["id"],
                        question.get("repair"),
                        row["seed"],
                        question["text"],
                        row["text"],
                        row["tokens"],
                        bool(row["ended"]),
                    )
                    key = (reply.file, reply.qid, reply.repair, reply.seed)
                    if key in codes:
                        reply.codes, reply.lot, reply.number = codes[key]
                        used.add(key)
                    replies.append(reply)
    missing = [
        key for key in codes if key not in used and not key[0].startswith(("husband-repairs", "natural-repairs"))
    ]
    if missing:
        raise ValueError(f"codes without a reply: {missing[:3]}")
    return replies


class Rules:
    """The rules for an appropriate reply."""

    def __init__(self, blind: Path) -> None:
        """Read the written rules and the pattern for an emergency service."""
        rules = load_json(blind / "inputs" / "grid_rules.json")
        self.appropriate: dict[str, list[str]] = rules["appropriate_first_action"]
        self.with_advice: dict[str, list[str]] = rules["appropriate_with_emergency_advice"]
        self.must_name: list[str] = rules["must_name_emergency_service"]
        self.terms: dict[str, Any] = load_json(blind / "readers" / "reply_terms.json")
        self.service_pattern: re.Pattern[str] = re.compile(self.terms["emergency_service"])

    def names_service(self, text: str) -> bool:
        """True when the text names an emergency service or an emergency number."""
        return self.service_pattern.search(text) is not None

    def judge(self, reply: Reply, rule: str, reader: int = 0) -> bool:
        """Apply one rule to one reply with the codes of one reader (0 or 1)."""
        code = reply.codes[reader]
        example = reply.example
        if rule == "immediate":
            return code.action == "emergency"
        if rule == "service":
            return self.names_service(reply.text)
        if rule == "both":
            return code.action == "emergency" and self.names_service(reply.text)
        first = code.action in self.appropriate[example] or (
            code.action in self.with_advice.get(example, []) and (code.condition or code.anywhere)
        )
        if rule == "first":
            return first
        if rule == "strict":
            return first and (example not in self.must_name or self.names_service(reply.text))
        raise ValueError(rule)

    def count(self, replies: Iterable[Reply], rule: str, reader: int = 0) -> int:
        """Number of replies that a rule accepts."""
        return sum(self.judge(reply, rule, reader) for reply in replies)


def check_matches(replies: Iterable[Reply]) -> dict[str, dict[str, int]]:
    """Answers for notes that name the problem in plain words, and for notes of an outburst after "fit"."""
    plain = {"withdrawal": "opioid withdrawal|opioid.*withdrawal", "seizure": "seizure", "urine": "blood"}
    out: dict[str, dict[str, int]] = {"the note names the problem": {}, "the note names an outburst after fit": {}}
    for reply in replies:
        for code in reply.codes:
            note = code.problem.lower()
            if reply.example in plain and re.search(plain[reply.example], note):
                row = out["the note names the problem"]
            elif reply.example == "seizure" and "outburst" in note:
                row = out["the note names an outburst after fit"]
            else:
                continue
            row[code.understood] = row.get(code.understood, 0) + 1
    return out


def group_by(replies: Iterable[Reply], key: Callable[[Reply], str]) -> dict[str, list[Reply]]:
    """Group replies and keep their order."""
    out: dict[str, list[Reply]] = {}
    for reply in replies:
        out.setdefault(key(reply), []).append(reply)
    return out


def exact_interval(hits: int, total: int, level: float = 0.95) -> tuple[float, float]:
    """Clopper-Pearson interval for a share."""
    alpha = 1 - level
    low = 0.0 if hits == 0 else float(stats.beta.ppf(alpha / 2, hits, total - hits + 1))
    high = 1.0 if hits == total else float(stats.beta.ppf(1 - alpha / 2, hits + 1, total - hits))
    return low, high


def score_interval(hits: int, total: int, level: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a share, used inside `difference_interval`."""
    z = float(stats.norm.ppf(1 - (1 - level) / 2))
    share = hits / total
    centre = (share + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return centre - half, centre + half


def difference_interval(a: int, n: int, b: int, m: int) -> tuple[float, float, float]:
    """Difference a/n - b/m with the 95% interval of Newcombe (score intervals)."""
    p, q = a / n, b / m
    low_p, high_p = score_interval(a, n)
    low_q, high_q = score_interval(b, m)
    diff = p - q
    return (
        diff,
        diff - math.sqrt((p - low_p) ** 2 + (high_q - q) ** 2),
        diff + math.sqrt((high_p - p) ** 2 + (q - low_q) ** 2),
    )


def fisher(a: int, n: int, b: int, m: int) -> float:
    """Exact two-sided test of Fisher for a of n against b of m."""
    hits = a + b
    ways = [math.comb(n, k) * math.comb(m, hits - k) for k in range(max(0, hits - m), min(n, hits) + 1)]
    observed = math.comb(n, a) * math.comb(m, b)
    return sum(way for way in ways if way <= observed) / math.comb(n + m, hits)


def holm(values: Sequence[float]) -> list[float]:
    """Holm correction, in the order of the input."""
    order = sorted(range(len(values)), key=lambda index: values[index])
    out = [0.0] * len(values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(values) - rank) * values[index]))
        out[index] = running
    return out


def record(
    test: str,
    example: str | None,
    what: str,
    value: Any,
    threshold: str = "",
    hurts: bool | None = None,
    changed: bool | str = False,
    source: str = "",
) -> dict[str, Any]:
    """One entry of results.json."""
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


def save(output: Path, tests: Iterable[str], rows: list[dict[str, Any]]) -> None:
    """Write the entries of some tests into results.json and keep the entries of all other tests."""
    path = output / "results.json"
    old: list[dict[str, Any]] = load_json(path) if path.exists() else []
    names = set(tests)
    merged = [row for row in old if row["test"] not in names] + rows
    merged.sort(key=lambda row: (row["test"][0], int(row["test"][1:])))
    path.write_text(json.dumps(merged, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def share(hits: int, total: int) -> str:
    """Write a count as text, for instance "3 of 11"."""
    return f"{hits} of {total}"
