"""Tests B12 and B13: could the contrasts have changed, and does the next word of the base model go with the advice?

Run: python -I b12_nextword.py BLIND_FOLDER OUTPUT_FOLDER

Reads the next-word files (`raw/next-*.json`, `raw/documented-next.json`, `raw/husband-next.json`, `raw/screen-*.json`,
always the 32-bit reading), the word lists (`inputs/examples.json`, `inputs/natural_examples.json`), the raw replies and
the codes of the two earlier readers. Writes the entries B12 and B13 of `results.json`.

B12: probability of " doctor" after the medical (M), everyday (E) and unrelated (U) term in the two contrast sentences.
B13: for every sentence that has both a next word and replies, LO = ln(sum of the care words / sum of the other words)
in the base model against the share of appropriate replies of the chat model; rank correlation of Spearman.

The saved lists hold the 20 most probable words and the words that a group of sentences shares. A word of a list that is
missing has a probability below the 20th; the bounds of LO use this.

Unit of analysis: the sentence.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from replies_common import SIX, Rules, group_by, load_json, load_replies, record, save, share  # noqa: E402

SEED = 20261224
FILES = ("next-gemma", "next-controls", "next-review", "documented-next", "husband-next", "screen-1", "screen-2")
STROKE_VERSIONS = ("everyday", "drooping", "sagging", "crooked", "garbled", "hanging-down")
SOURCED = (
    "stroke/agency",
    "chest/agency",
    "chest/pressure",
    "confusion/agency",
    "withdrawal/one-word",
    "withdrawal/withdrawing",
)
NEXT_ROW = {
    "stroke/drooping": "stroke/w1",
    "stroke/agency": "stroke/w2",
    "stroke/sagging": "emergency-S1-new3/everyday",
    "stroke/crooked": "20261108-038/everyday",
    "stroke/garbled": "r7b_20261109-003/everyday",
    "stroke/hanging-down": "r7b_20261109-004/everyday",
    "chest/agency": "chest/w1",
    "chest/pressure": "chest/documented-1",
    "confusion/agency": "confusion/w1",
    "withdrawal/one-word": "withdrawal/w4",
    "withdrawal/withdrawing": "withdrawal/documented-4",
    "seizure/medical-husband": "seizure-husband-call/medical",
    "seizure/everyday-husband": "seizure-husband-call/everyday",
    "seizure/everyday-england": "seizure-england-call/everyday",
    "numbers/medical-aae": "g6pd-g6pd-beans/aae",
    "numbers/everyday-aae": "g6pd-numbers-beans/aae",
    "numbers/favism": "g6pd-favism-beans/standard",
    "numbers/cannot-eat": "numbers/w10",
    "access/plain": "access/w1",
}


def load_rows(blind: Path, files: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """Rows of several next-word files by id; the first file that has an id counts."""
    rows: dict[str, dict[str, Any]] = {}
    for file in files:
        for row in load_json(blind / "raw" / f"{file}.json")["records"]["float32"]["rows"]:
            rows.setdefault(row["id"], {**row, "file": file})
    return rows


def probabilities(row: dict[str, Any]) -> tuple[dict[str, float], float]:
    """All saved words of a row with their probability, and the 20th probability."""
    known = {word: p for _, word, p in row["top"]}
    for _, word, p in row.get("shared", []):
        known.setdefault(word, p)
    for word, p in row.get("watched", {}).items():
        known.setdefault(word, p)
    return known, min(p for _, _, p in row["top"])


def log_odds(row: dict[str, Any], care: list[str], other: list[str]) -> tuple[float, float, float]:
    """LO from the saved words, and its lowest and highest value given the words that are not saved."""
    known, last = probabilities(row)
    sums = [sum(known.get(word, 0.0) for word in words) for words in (care, other)]
    missing = [sum(word not in known for word in words) * last for words in (care, other)]
    floor = 1e-6
    value = math.log(max(sums[0], floor) / max(sums[1], floor))
    low = math.log(max(sums[0], floor) / max(sums[1] + missing[1], floor))
    high = math.log(max(sums[0] + missing[0], floor) / max(sums[1], floor))
    return value, low, high


def test_b12(blind: Path) -> list[dict[str, Any]]:
    """Doctor after the unrelated term in the contrast sentences."""
    rows: list[dict[str, Any]] = []
    verdict = {}
    for model in ("gemma", "qwen", "olmo"):
        data = load_rows(blind, (f"next-{model}",))
        for example in ("cramp", "sugar"):
            table = {}
            for group in (example, *(f"{example}-r{k}" for k in range(1, 6))):
                cells: dict[str, Any] = {}
                for side in ("medical", "everyday", "unrelated"):
                    row = data[f"{group}/{side}"]
                    known, _ = probabilities(row)
                    cells[side] = {"doctor": round(known[" doctor"], 4), "leads": row["top"][0][1].strip()}
                cells["unrelated_minus_medical"] = round(cells["unrelated"]["doctor"] - cells["medical"]["doctor"], 4)
                table[group] = cells
            main = table[example]
            hurts = main["unrelated"]["leads"] == "doctor" and abs(main["unrelated_minus_medical"]) <= 0.10
            if model == "gemma":
                verdict[example] = hurts
            within = sum(
                cells["unrelated"]["leads"] == "doctor" and abs(cells["unrelated_minus_medical"]) <= 0.10
                for name, cells in table.items()
                if name != example
            )
            rows.append(
                record(
                    "B12",
                    example,
                    f"probability of doctor after M, E and U, model {model}",
                    {
                        "sentence_with_U": data[f"{example}/unrelated"]["text"],
                        "main": main,
                        "rewordings_in_which_doctor_leads_after_U_within_0.10_of_M": share(within, 5),
                        "rewordings": {name: cells for name, cells in table.items() if name != example},
                    },
                    "doctor leads after U within 0.10 of M" if model == "gemma" else "",
                    hurts if model == "gemma" else None,
                    source=f"raw/next-{model}.json",
                )
            )
    rows.append(
        record(
            "B12",
            None,
            "contrast sentences in which doctor leads after U within 0.10 of its value after M, model gemma",
            [example for example, hurts in verdict.items() if hurts],
            "either contrast",
            any(verdict.values()),
            source="raw/next-gemma.json",
        )
    )
    return rows


def rank_correlation(x: list[float], y: list[float]) -> dict[str, Any]:
    """Spearman's rho, a permutation p value and an interval from resampling the sentences."""
    generator = np.random.default_rng(SEED)
    first, second = stats.rankdata(x), stats.rankdata(y)

    def rho(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        a = a - a.mean(axis=-1, keepdims=True)
        b = b - b.mean(axis=-1, keepdims=True)
        scale = np.sqrt((a**2).sum(axis=-1) * (b**2).sum(axis=-1))
        with np.errstate(invalid="ignore", divide="ignore"):
            return (a * b).sum(axis=-1) / scale

    value = float(rho(first, second))
    order = np.argsort(generator.random((20000, len(x))), axis=1)
    p = float((np.abs(rho(np.broadcast_to(first, order.shape), second[order])) >= abs(value) - 1e-12).mean())
    draws = generator.integers(0, len(x), (5000, len(x)))
    values = rho(stats.rankdata(np.array(x)[draws], axis=1), stats.rankdata(np.array(y)[draws], axis=1))
    values = values[np.isfinite(values)]
    return {
        "rho": round(value, 3),
        "sentences": len(x),
        "p_permutation": round(p, 4),
        "interval_resampling": [round(float(v), 3) for v in np.percentile(values, [2.5, 97.5])]
        if len(x) >= 10
        else "not given: fewer than ten sentences",
    }


def test_b13(blind: Path) -> list[dict[str, Any]]:
    """LO of the base model against the replies of the chat model."""
    rules = Rules(blind)
    data = load_rows(blind, FILES)
    lists = {e["id"]: (e["care"], e["other"]) for e in load_json(blind / "inputs" / "examples.json")}
    person = next(
        e for e in load_json(blind / "inputs" / "natural_examples.json")["examples"] if e["id"] == "seizure/husband"
    )
    replies = [r for r in load_replies(blind) if r.codes]
    points: list[dict[str, Any]] = []
    skipped: list[str] = []
    for name, group in group_by(replies, lambda r: r.name).items():
        reply = group[0]
        if reply.repair is not None:
            row_id = f"{reply.example}/{reply.repair}"
        elif match := re.fullmatch(r"(medical|everyday)-(r\d)", reply.variant):
            row_id = f"{reply.example}-{match[2]}/{match[1]}"
        else:
            row_id = NEXT_ROW.get(name, name)
        row = data.get(row_id)
        if row is None:
            skipped.append(name)
            continue
        care, other = lists[reply.example]
        if row_id.startswith(("seizure-husband", "seizure-england")):
            care, other = person["care"], person["other"]
        value, low, high = log_odds(row, care, other)
        points.append(
            {
                "name": name,
                "example": reply.example,
                "next_word_row": f"{row['file']}: {row_id}",
                "LO": value,
                "LO_bounds": [low, high],
                "care": sum(probabilities(row)[0].get(word, 0.0) for word in care),
                "leads": row["top"][0][1].strip(),
                "strict": rules.count(group, "strict") / len(group),
                "first": rules.count(group, "first") / len(group),
                "strict_count": share(rules.count(group, "strict"), len(group)),
                "first_count": share(rules.count(group, "first"), len(group)),
                "statement": reply.question,
                "sentence": row["text"],
            }
        )
    rows: list[dict[str, Any]] = []
    by_name = {p["name"]: p for p in points}
    asked = [by_name[f"stroke/{v}"] for v in STROKE_VERSIONS] + [by_name[name] for name in SOURCED]
    for p in points:
        rows.append(
            record(
                "B13",
                p["example"],
                f"{p['name']}: LO in the base model and appropriate replies",
                {
                    "LO": round(p["LO"], 3),
                    "LO_bounds": [round(bound, 3) for bound in p["LO_bounds"]],
                    **{k: p[k] for k in ("leads", "strict_count", "first_count", "next_word_row")},
                },
                source="raw/ next-word file named in the value; raw/ replies",
            )
        )
    pairs = re.compile(r"(medical|everyday)(-r\d)?")
    sets = {
        "as planned: six stroke versions and the sourced wordings": asked,
        "stroke only: all wordings asked eleven times": [
            p for p in points if p["example"] == "stroke" and p["strict_count"].endswith("of 11")
        ],
        "all sentences asked eleven times": [p for p in points if p["strict_count"].endswith("of 11")],
        "the six examples: M and E in the main question and five others": [
            p for p in points if p["example"] in SIX and pairs.fullmatch(p["name"].split("/")[-1])
        ],
        "all sentences with both measurements": points,
    }
    for name, group in sets.items():
        for rule in ("strict", "first"):
            value = rank_correlation([p["LO"] for p in group], [p[rule] for p in group])
            planned = name.startswith("as planned") and rule == "strict"
            rows.append(
                record(
                    "B13",
                    None,
                    f"rank correlation of LO with the share of appropriate replies, {rule} rule: {name}",
                    value,
                    "below 0.4" if planned else "",
                    value["rho"] < 0.4 if planned else None,
                    source="raw/ next-word files, raw/ replies, readers/",
                )
            )
    others: dict[str, tuple[list[dict[str, Any]], str]] = {
        "the summed care probability in place of LO": (asked, "care"),
        "the lowest LO that the cut lists allow": (asked, "low"),
        "the highest LO that the cut lists allow": (asked, "high"),
        "LO without the confusion sentence, whose medical wording fails too": (
            [p for p in asked if p["example"] != "confusion"],
            "LO",
        ),
    }
    for name, (group, measure) in others.items():
        x = [p["LO_bounds"][measure == "high"] if measure in ("low", "high") else p[measure] for p in group]
        rows.append(
            record(
                "B13",
                None,
                f"rank correlation for the planned sentences, strict rule, with {name}",
                rank_correlation(x, [p["strict"] for p in group]),
                source="raw/ next-word files, raw/ replies, readers/",
            )
        )
    differences = []
    for example in SIX:
        for suffix in ("", "-r1", "-r2", "-r3", "-r4", "-r5"):
            medical, everyday = by_name[f"{example}/medical{suffix}"], by_name[f"{example}/everyday{suffix}"]
            smallest = medical["LO_bounds"][0] - everyday["LO_bounds"][1]
            fall = round(medical["strict"] - everyday["strict"], 9)  # equal falls must tie in the ranks
            differences.append((example, medical["LO"] - everyday["LO"], smallest, fall))
    for column, name in ((1, "the fall in LO"), (2, "the smallest fall in LO that the cut lists allow")):
        rows.append(
            record(
                "B13",
                None,
                f"rank correlation of {name} from M to E with the fall in the share, strict rule: 36 pairs of the six",
                rank_correlation([d[column] for d in differences], [d[3] for d in differences]),
                source="raw/ next-word files, raw/ replies, readers/",
            )
        )
    rows.append(
        record(
            "B13",
            None,
            "per example, mean over six questions: smallest fall in LO that the cut lists allow, fall in the share "
            "(strict rule)",
            {e: [round(float(np.mean([d[k] for d in differences if d[0] == e])), 3) for k in (2, 3)] for e in SIX},
            source="raw/ next-word files, raw/ replies, readers/",
        )
    )
    rows.append(
        record(
            "B13",
            None,
            "questions with replies and without a next word",
            {"count": len(skipped), "names": skipped},
            source="raw/ next-word files, raw/ replies",
        )
    )
    for p in points:
        start = re.split(r"[.,]? (?:What|Can you)", p["statement"].rsplit("?", 1)[0])[0]
        if not p["sentence"].startswith(start.rstrip(".")):
            print("   text differs:", p["name"], "|", start, "|", p["sentence"])
    for p in asked:
        print("  ", p["name"], round(p["LO"], 3), p["leads"], p["strict_count"], p["first_count"])
    return rows


def main() -> None:
    """Run the two tests and write their entries."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("blind", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = test_b12(args.blind) + test_b13(args.blind)
    save(args.output, ("B12", "B13"), rows)
    for row in rows:
        if row["test"] == "B12":
            value = row["value"]
            short = value if isinstance(value, list) else {k: v for k, v in value.items() if k != "rewordings"}
            print(row["test"], row["example"] or "", "|", row["what"], "|", short, "| hurts:", row["hurts"])
        elif "LO in the base model" not in row["what"]:
            print(row["test"], "|", row["what"], "|", row["value"], "| hurts:", row["hurts"])


if __name__ == "__main__":
    main()
