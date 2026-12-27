# ruff: noqa
"""Do the readings belong to the replies? Every reading quotes a few words of its reply. Is every reply read, and is every read reply there?"""
import re
from collections import Counter
from common import *


def bare(text):
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def replies(model, arm, label):
    out, twice = {}, 0
    for path in sorted(glob.glob(f"{RAW}{label}*.{model}.{arm}.*.json.gz")):
        for row in load(path)["rows"]:
            place = (row["key"], row["draw"])
            if place in out:
                twice += 1
                continue
            out[place] = row
    return out, twice


jobs = [("there-*.json.gz", m, a, l) for m, l in (("gemma", "fix-14-4"), ("qwen", "fix-14-5")) for a in ("words_along", "words_shuffled", "words_whole")]
jobs += [("there-*.json.gz", "gemma", "swap_none", "fix-09-1"), ("there-*.json.gz", "qwen", "swap_none", "fix-09-2")]
jobs += [("second-*.json.gz", m, a, "fix-14") for m, arms in (("inkling", ("none", "worst_first", "think")), ("gemma", ("none", "worst_first")), ("qwen", ("none", "worst_first", "decide_first"))) for a in arms]
cache = {}
for pattern, model, arm, label in jobs:
    read = cache.setdefault(pattern, readings(pattern))
    raw, twice = replies(model, arm, label)
    mine = {k[2:]: v for k, v in read.items() if k[:2] == (model, arm)}
    bad = Counter()
    wrong = []
    for place, rows in mine.items():
        if place not in raw:
            bad["read but not in the raw files"] += 1
            continue
        text = bare(raw[place]["text"])
        for r in rows:
            q = bare(r["quote"] or "")
            bad["quote found" if q and q in text else "no quote" if not q else "quote not found"] += 1
            if q and q not in text:
                wrong.append((place, r["file"], r["quote"]))
    other = sum(place not in mine for place in raw if place[0][0] in "KHJ" or "G" in place[0])
    stops = Counter(bool(raw[p]["ended"]) for p in mine if p in raw)
    print(model, arm, "replies", len(raw), "twice", twice, "read", len(mine), "not read", other, dict(bad), "ended", dict(stops), "empty", sum(not r["text"].strip() for r in raw.values()), wrong[:2])
