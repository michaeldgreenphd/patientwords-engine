# ruff: noqa
"""The shares of claims 24 and 25 once more by plain loops, against `shares.py`."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from shares import *
worst = 0
for model, part in (("gemma", "fix-13-4"), ("qwen", "fix-13-5")):
    for file in ("early", "asked"):
        d = read(RAW + f"{part}.{model}.{file}.json.gz")
        for test in (("narrow", "wide") if file == "early" else ("sign_there", "can_wait")):
            take = (lambda r: r["changed"][test]) if file == "early" else (lambda r: r["changed"])
            for p in ("old", "new"):
                rows = [r for r in d["rows"] if r["pair"] == p and (file == "early" or r["question"] == test)]
                q = Pairs(rows, take)
                for kind in KINDS:
                    for i in range(len(d["meta"]["layers"])):
                        moved = far = 0.0
                        for r in rows:
                            first, second = r["odds"]
                            a, b = take(r)[kind][0][i], take(r)[kind][1][i]
                            moved += (first - a) + (b - second)
                            far += 2 * (first - second)
                        worst = max(worst, abs(moved / far - q.share(kind, i)))
print("largest gap between the two ways to count:", worst)
