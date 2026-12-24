"""Join the paper's numbers with the two independent recounts into one public table.

The comparer's lists and the paper stay outside the repository. A label that repeats six or more
words of the paper in a row is left out, so the table holds numbers and ids but no manuscript text.

    python3 -m scripts.independent_check.recount.table COMPARE_DIR PAPER.txt SUPPLEMENT.txt
"""

from __future__ import annotations

import collections
import csv
import gzip
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "data/exploratory/independent_check/recount"
RUN = 6
LISTS = ("main_1", "main_2", "supp_1", "supp_2")
WHAT = {
    "match": "match",
    "definition": "match only under a wider or other definition than the text gives",
    "wording": "number right, the words beside it are not",
    "cited": "number of a cited source, checked with the citations",
    "not covered": "not in the raw files",
}


def words(text: str) -> list[str]:
    """Lower-case words and numbers of a text."""
    return re.findall(r"[a-z0-9']+", text.lower())


def recount(side: str) -> dict[str, str]:
    """All values of one recounter, by id."""
    with gzip.open(OUT / f"numbers_{side}.csv.gz", "rt", newline="") as f:
        return {row["id"]: row["value"] for row in csv.DictReader(f)}


def ids(cell: str) -> list[str]:
    """Split a cell of ids; `x.first/.second` stands for two ids with the same beginning."""
    out: list[str] = []
    for part in (p.strip() for p in cell.split(";")):
        both = re.fullmatch(r"(.*)\.(\w+)/\.(\w+)", part)
        out += [f"{both[1]}.{both[2]}", f"{both[1]}.{both[3]}"] if both else [part] * bool(part)
    return out


def same(x: str, y: str) -> bool:
    """Equal as text, or as numbers up to rounding in the third decimal."""
    try:
        return abs(float(x) - float(y)) <= max(0.0015, 0.002 * abs(float(x)))
    except ValueError:
        return x == y


def main(compare: str, *papers: str) -> None:
    """Write `paper_numbers.csv` and print the counts."""
    text = words(re.sub(r"-\n", "", " ".join(Path(p).read_text() for p in papers)))
    grams = {tuple(text[i : i + RUN]) for i in range(len(text) - RUN + 1)}

    def safe(label: str) -> str:
        w = words(label)
        return "" if any(tuple(w[i : i + RUN]) in grams for i in range(len(w) - RUN + 1)) else label

    a, b = recount("a"), recount("b")
    rows, open_ids = [], []
    for name in LISTS:
        with open(Path(compare) / f"{name}.csv", newline="") as f:
            for row in csv.DictReader(f):
                both = [(a.get(i), b.get(i)) for i in ids(row["a_id"])]
                verdict = row["verdict"]
                if verdict == "waiting":
                    known = [x for x in both if x[0] is not None and x[1] is not None]
                    if not known or len(known) < len(both):
                        open_ids.append(row["a_id"])
                    verdict = "match" if all(same(x, y) for x, y in known) else "definition"
                rows.append(
                    {
                        "where": row["place"],
                        "what": safe(row["label"]),
                        "paper": safe(row["paper"]) or "(text)",
                        "id": row["a_id"],
                        "recount_a": row["a"] or "; ".join(str(x) for x, _ in both if x is not None),
                        "recount_b": row["b"] or "; ".join(str(y) for _, y in both if y is not None),
                        "third_count": safe(row["own"]),
                        "source_file": row["source_file"],
                        "result": WHAT[verdict],
                    }
                )
    with open(OUT / "paper_numbers.csv", "w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    print(len(rows), dict(collections.Counter(r["result"] for r in rows)))
    print("ids without a value on one side:", len(open_ids), open_ids[:8])


if __name__ == "__main__":
    main(*sys.argv[1:])
