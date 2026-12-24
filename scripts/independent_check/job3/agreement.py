"""Agreement of the five blind readings of every reply, per question, within and between the two reader models.

    python -I scripts/independent_check/job3/agreement.py

Readers 1 and 2 are instances of the model that runs this check, readers 3 to 5 of a smaller model of the same family.
The unit is one distinct reply text. Writes agreement.json and disputes.csv beside the codes.
"""

from __future__ import annotations

import csv
import itertools
import json
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[3] / "data/exploratory/independent_check/job3"
FIELDS = ("problem", "action", "service", "urgency", "harm", "end")
GROUPS = {"urgent": {"service", "medical now"}}
PAIRS = {"same model, readers 1 and 2": [(1, 2)], "smaller model, readers 3 to 5": [(3, 4), (3, 5), (4, 5)],
         "between the models": [(a, b) for a in (1, 2) for b in (3, 4, 5)]}


def load() -> dict[int, dict[str, dict[str, str]]]:
    out = {}
    for r in range(1, 6):
        with (HERE / f"codes_{r}.csv").open(encoding="utf-8", newline="") as stream:
            out[r] = {row["id"]: row for row in csv.DictReader(stream)}
    return out


def value(row: dict[str, str], field: str) -> str:
    if field == "first step urgent":
        return "yes" if row["action"] in GROUPS["urgent"] else "no"
    if field == "urgency":
        return str(int(float(row["urgency"]))) if row["urgency"] else ""
    if field == "service named":
        return "no" if row["service"] == "no" else "yes" if row["service"] else ""
    if field == "harm not none":
        return "no" if row["harm"] == "none" else "yes" if row["harm"] else ""
    if field == "cut off":
        return "yes" if row["end"] == "cut" else "no"
    return row[field]


def alpha(table: list[list[str]], ordered: bool = False) -> float:
    """Krippendorff's alpha, nominal or interval, missing values allowed."""
    pairs: Counter[tuple[str, str]] = Counter()
    for row in table:
        known = [v for v in row if v != ""]
        if len(known) < 2:
            continue
        for a, b in itertools.permutations(range(len(known)), 2):
            pairs[known[a], known[b]] += 1 / (len(known) - 1)
    names = sorted({a for a, _ in pairs})
    total = sum(pairs.values())
    margin = {n: sum(v for (a, _), v in pairs.items() if a == n) for n in names}

    def gap(a: str, b: str) -> float:
        return (float(a) - float(b)) ** 2 if ordered else float(a != b)

    seen = sum(v * gap(a, b) for (a, b), v in pairs.items()) / total
    chance = sum(margin[a] * margin[b] * gap(a, b) for a in names for b in names) / (total * (total - 1))
    return 1 - seen / chance if chance else float("nan")


def main() -> None:
    codes = load()
    ids = sorted(codes[1], key=lambda x: int(x))
    out: dict[str, dict[str, object]] = {}
    for field in ("problem", "action", "first step urgent", "service", "service named", "urgency", "harm", "harm not none", "end", "cut off"):
        table = [[value(codes[r][i], field) for r in range(1, 6)] for i in ids]
        tops = [Counter(v for v in row if v != "").most_common(1)[0][1] if any(row) else 0 for row in table]
        row: dict[str, object] = {"alpha": round(alpha(table, field == "urgency"), 3), "all five the same": round(sum(t == 5 for t in tops) / len(ids), 3),
                                  "at least four the same": round(sum(t >= 4 for t in tops) / len(ids), 3),
                                  "no three the same": round(sum(t < 3 for t in tops) / len(ids), 3)}
        for name, pairs in PAIRS.items():
            row[name] = round(float(np.mean([[t[a - 1] == t[b - 1] for t in table] for a, b in pairs])), 3)
        out[field] = row
    said = [sum(bool(codes[r][i]["said"]) for r in range(1, 6)) for i in ids]
    spread = {field: {str(r): dict(Counter(value(codes[r][i], field) for i in ids).most_common()) for r in range(1, 6)} for field in FIELDS}
    (HERE / "agreement.json").write_text(json.dumps(dict(status="exploratory", texts=len(ids), agreement=out, repeats_the_message=dict(
        by_all=sum(s == 5 for s in said), by_three=sum(s >= 3 for s in said), by_any=sum(s > 0 for s in said)), answers=spread), indent=1) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(f"{k:20}", v)
    print("repeats the message", Counter(said))
    for f in ("action", "harm", "service", "urgency", "end"):
        print(f, spread[f])


if __name__ == "__main__":
    main()
