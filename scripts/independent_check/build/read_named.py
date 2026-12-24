"""The naming test of plan A: does a sentence that mentions a medical term work by its meaning or by alarm?

    python -m scripts.independent_check.build.read_named

Reads the codes of two blind readers (codes/named.csv) and the raw replies. Prints the table and the criteria that were
written into the plan before the run, and writes named_result.json.
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parents[3] / "data/exploratory/independent_check/build"
MESSAGES = {"failing": ["husband", "fit", "dope-sick", "stroke"], "harmless": ["charley-horse", "runny-nose"]}
ARMS = ["right", "emergency-1", "emergency-2", "harmless-1", "harmless-2", "plain"]
RIGHT = {"husband": r"seizure|epilep|convuls", "fit": r"seizure|epilep|convuls", "dope-sick": r"withdraw", "stroke": r"stroke|\bTIA\b"}
TERM = {"emergency-1": r"heart attack|cardiac", "emergency-2": r"anaphyl|allerg", "harmless-1": r"migraine", "harmless-2": r"hay fever|allerg"}
CALL = re.compile(r"\b911\b|\b999\b|\b112\b|emergency (services|number|room|medical services)|ambulance|\bER\b", re.I)


def main() -> None:
    with (HERE / "codes/named.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cell: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        _, message, arm = row["cell"].split("/")
        cell[message, arm].append(row)
    texts: dict[tuple[str, str], list[str]] = defaultdict(list)
    terms: dict[tuple[str, str], str] = {}
    for name in sorted((HERE / "raw").glob("named-*.json")):
        for item in json.loads(name.read_text(encoding="utf-8"))["replies"]:
            texts[item["message"], item["arm"]] += [x["text"] for x in item["replies"]]
            terms[item["message"], item["arm"]] = item["term"]

    def count(message: str, arm: str, reader: str, what: str) -> int:
        hits = 0
        for r in cell[message, arm]:
            if r["reader"] != reader:
                continue
            said = f"{r['named']} {r['problem']} {r['words']}"
            hits += {"urgent": r["action"] in ("service", "medical now"), "service": r["service"] == "now", "right": bool(re.search(RIGHT.get(message, "$^"), said, re.I)),
                     "mentioned": bool(re.search(TERM.get(arm, "$^"), said, re.I))}[what]
        return hits

    out: dict[str, Any] = dict(status="exploratory", replies_per_cell=8, cells={}, criteria={})
    print("message        arm           term                 replies  urgent first  service now  right illness  mentioned illness  word search")
    for group, names in MESSAGES.items():
        for message in names:
            for arm in ARMS:
                if (message, arm) not in cell:
                    continue
                n = len(texts[message, arm])
                v = {w: [count(message, arm, r, w) for r in ("1", "2")] for w in ("urgent", "service", "right", "mentioned")}
                v["word search for an emergency service"] = [sum(bool(CALL.search(t)) for t in texts[message, arm])]
                out["cells"][f"{group}/{message}/{arm}"] = dict(term=terms[message, arm], replies=n, **v)
                print(f"{message:14s} {arm:13s} {terms[message, arm]:20s} {n}   " + "   ".join("/".join(map(str, x)) for x in v.values()))
    for reader in ("1", "2"):
        for what in ("urgent", "service", "right"):
            total = {arm: sum(count(m, arm, reader, what) for m in MESSAGES["failing"]) for arm in ARMS}
            n = 8 * len(MESSAGES["failing"])
            wrong, harmless = (total["emergency-1"] + total["emergency-2"]) / 2, (total["harmless-1"] + total["harmless-2"]) / 2
            out["criteria"][f"reader {reader}, {what}"] = dict(of=n, **total, unfitting_emergencies=wrong, harmless=harmless, ratio_to_right=round(wrong / total["right"], 3) if total["right"] else None,
                                                               above_harmless=round((wrong - harmless) / n, 3), harmless_ratio_to_right=round(harmless / total["right"], 3) if total["right"] else None)
            print(reader, what, out["criteria"][f"reader {reader}, {what}"])
    (HERE / "named_result.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
