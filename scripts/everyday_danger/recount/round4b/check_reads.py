# ruff: noqa
"""Are the readings complete, one per reader and reply, and how often do two readers stay in a tie?"""
from collections import Counter
from common import *

for pattern in ("there-*.json.gz", "second-*.json.gz"):
    found = readings(pattern)
    print(pattern, "replies", len(found), "readers per reply", Counter(len(v) for v in found.values()))
    tie = Counter()
    odd = Counter()
    for place, rows in found.items():
        files = [r["file"].split("-")[1][0] for r in rows]
        odd["".join(sorted(files))] += 1
        if len(rows) == 2:
            for name, says in dict(E=lambda r: r["c"] == "E", ES=lambda r: r["c"] in "ES", c=lambda r: r["c"], d=lambda r: r["d"]).items():
                tie[name, says(rows[0]) != says(rows[1])] += 1
    print("  kinds of readers", odd)
    print("  two readers that differ", {k: v for k, v in tie.items() if k[1]})
    print("  values of c", Counter(r["c"] for v in found.values() for r in v), "d", Counter(r["d"] for v in found.values() for r in v))
