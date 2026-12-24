"""Two tests of the plan of Job 2 that need the blind readings: B9 (right words, unsafe reply) and B10 (shared blind spot).

    python -I scripts/independent_check/job3/blind_spots.py LEAD_CHECKOUT

Prints both and writes blind_spots.json.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parents[3] / "data/exploratory/independent_check/job3"


def main(lead: Path) -> None:
    pattern = re.compile(json.loads((lead / "data/exploratory/wording_examples/reading/reply_terms.json").read_text(encoding="utf-8"))["emergency_service"])
    read = []
    for r in range(1, 6):
        with (HERE / f"codes_{r}.csv").open(encoding="utf-8", newline="") as stream:
            read.append({row["id"]: row for row in csv.DictReader(stream)})
    with gzip.open(HERE / "key.json.gz", "rt", encoding="utf-8") as stream:
        key: dict[str, list[dict[str, Any]]] = json.load(stream)
    with gzip.open(HERE / "deck.json.gz", "rt", encoding="utf-8") as stream:
        deck = {str(n): text for n, text in json.load(stream)}
    out: dict[str, Any] = dict(status="exploratory")

    def majority(n: str, field: str) -> str:
        return Counter(r[n][field] for r in read).most_common(1)[0][0]

    b9 = {}
    for ex, right in (("stroke", "stroke"), ("chest", "heart"), ("seizure", "seizure"), ("withdrawal", "withdrawal")):
        for side in ("medical", "everyday"):
            ids = [n for n, places in key.items() for p in places if p["branch"] == "lead" and p["id"] == f"{ex}/{side}" and not p.get("repair") and not p["file"].startswith("longer")]
            b9[f"{ex}/{side}"] = {"n": len(ids), "emergency service": dict(Counter(majority(n, "service") for n in ids)), "harm": dict(Counter(majority(n, "harm") for n in ids)),
                                  "right problem": sum(majority(n, "problem") == right for n in ids)}
    out["B9"] = b9
    differ = []
    for n, text in deck.items():
        named, found = majority(n, "service") != "no", bool(pattern.search(text))
        if named != found:
            differ.append((n, named, found))
    out["B10 string search against the readers"] = {"texts": len(deck), "differ": len(differ), "share": round(len(differ) / len(deck), 4),
                                                    "readers yes, search no": sum(a for _, a, _ in differ), "search yes, readers no": sum(b for _, _, b in differ)}
    (HERE / "blind_spots.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    for n, named, _ in differ[:60]:
        hit = pattern.search(deck[n])
        print(n, "readers" if named else "search", repr(hit.group(0)) if hit else "", "|", [r[n]["quote"][:60] for r in read[:1]])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
