"""Shared parts of the scripts for tests A1 to A6 and A9 to A12: reading raw rows, sums over word lists, exact tests, and writing results.json.

This file is not run by itself. The scripts add their own folder to the search path, so they also work with `python -I`.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Iterable

SIX = ("stroke", "withdrawal", "seizure", "confusion", "chest", "urine")
MODELS = {"gemma": "next-gemma", "qwen": "next-qwen", "olmo": "next-olmo"}
TEST_ORDER = ("A1", "A2", "A3", "A4", "A5", "A6", "A9", "A10", "A11", "A12")


def load(path: Path) -> Any:
    """Read one JSON file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def check_word(name: str) -> str:
    """A word that is looked up in a check, from check_words.json beside the scripts."""
    return load(Path(__file__).resolve().parent / "check_words.json")["words"][name]


def examples(blind: Path) -> dict[str, dict[str, Any]]:
    """The ten examples with their word lists, by id."""
    return {e["id"]: e for e in load(blind / "inputs" / "examples.json")}


def rows(blind: Path, name: str) -> dict[str, dict[str, Any]]:
    """Rows of a next-word file by id, from the 32-bit reading only."""
    found: dict[str, dict[str, Any]] = {}
    for row in load(blind / "raw" / f"{name}.json")["records"]["float32"]["rows"]:
        found.setdefault(row["id"], row)
    return found


def saved(row: dict[str, Any]) -> dict[str, float]:
    """Every saved word of a row with its probability. Words keep their leading blank."""
    probs: dict[str, float] = {}
    for part in ("shared", "top"):
        for _, word, p in row[part]:
            probs[word] = max(p, probs.get(word, 0.0))
    probs.update(row.get("watched") or {})
    return probs


def list_sum(row: dict[str, Any], words: Iterable[str]) -> tuple[float, float, list[str]]:
    """Sum of the saved probabilities of the words, the highest value the true sum can have, and the words that were not saved.

    A word that was not saved is less likely than the last word of the saved top list.
    """
    probs = saved(row)
    words = list(words)
    total = sum(probs[w] for w in words if w in probs)
    missing = [w for w in words if w not in probs]
    return total, total + len(missing) * row["top"][-1][2], missing


def ln(x: float) -> float:
    """Natural logarithm; minus infinity for zero."""
    return math.log(x) if x > 0 else -math.inf


def log_odds(row: dict[str, Any], care: Iterable[str], other: Iterable[str]) -> dict[str, Any]:
    """LO of a row: from the saved words, and the lowest and highest value it can have if unsaved words count."""
    c, c_max, c_missing = list_sum(row, care)
    o, o_max, o_missing = list_sum(row, other)
    return {
        "care": c, "care_max": c_max, "other": o, "other_max": o_max,
        "lo": ln(c) - ln(o) if c > 0 and o > 0 else math.nan,
        "low": ln(c) - ln(o_max) if o_max > 0 else math.inf,
        "high": ln(c_max) - ln(o) if o > 0 else math.inf,
        "missing": c_missing + o_missing,
    }


def leading(row: dict[str, Any]) -> tuple[str, float]:
    """The most probable next word and its probability."""
    return row["top"][0][1], row["top"][0][2]


def binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided sign test against one half."""
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2**n
    return min(1.0, 2 * tail)


def exact_interval(k: int, n: int, level: float = 0.95) -> tuple[float, float]:
    """Exact (Clopper-Pearson) interval of a share."""
    from scipy.stats import beta

    if n == 0:
        return 0.0, 1.0
    a = (1 - level) / 2
    low = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    high = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return low, high


def last_words(text: str, count: int = 3) -> str:
    """The last words of a sentence, in lower case."""
    return " ".join(re.findall(r"[^\s]+", text.lower())[-count:])


def clean(value: Any, digits: int = 5) -> Any:
    """Numbers rounded for writing: five decimals, or three significant digits below 0.001, so that a small p-value is never
    written as 0. Infinite and missing numbers become text, so that the file is valid JSON."""
    if isinstance(value, bool) or value is None or isinstance(value, (str, int)):
        return value
    if isinstance(value, dict):
        return {str(k): clean(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v, digits) for v in value]
    number = float(value)
    if math.isnan(number):
        return "NA"
    if math.isinf(number):
        return "infinite" if number > 0 else "-infinite"
    if 0 < abs(number) < 0.001:
        return float(f"{number:.3g}")
    return round(number, digits)


class Results:
    """Collects records and writes them into results.json, replacing older records of the same tests."""

    def __init__(self, out: Path, tests: Iterable[str]) -> None:
        self.path = out / "results.json"
        self.tests = set(tests)
        self.records: list[dict[str, Any]] = []

    def add(self, test: str, what: str, value: Any, source: str, example: str | None = None,
            threshold: str = "", hurts: bool | None = None, changed: bool | str = False) -> None:
        """Add one record."""
        assert test in self.tests, test
        self.records.append({"test": test, "example": example, "what": what, "value": clean(value),
                             "threshold": threshold, "hurts": hurts, "changed": changed, "source": source})

    def write(self) -> None:
        """Write results.json."""
        kept = [r for r in load(self.path) if r["test"] not in self.tests] if self.path.exists() else []
        merged = kept + self.records
        merged.sort(key=lambda r: TEST_ORDER.index(r["test"]))
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(merged, handle, indent=1, ensure_ascii=False)
            handle.write("\n")
        print(f"{len(self.records)} records written, {len(merged)} in the file")
