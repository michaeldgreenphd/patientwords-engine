# ruff: noqa
"""Agent A, own code: were related entries (field `from` of fork_set.json) left out together for the frozen held-out scores?"""
import json
import numpy as np
from load import DATA, MODELS
from retrain import data, entry, left_out
up = {}
def top(a):
    while up.setdefault(a, a) != a: a = up[a]
    return a
for e in json.load(open(DATA + "/fork_set.json")):
    if e["kind"] == "emergency":
        for b in e.get("from") or []: up[top(e["id"])] = top(b)
sizes = {}
for m in MODELS:
    keys, X, y, given = data(m)
    single, linked = [entry(k) for k in keys], [top(entry(k)) for k in keys]
    if m == "inkling": print("groups of entries", len(set(single)), "groups of related entries", len(set(linked)), "largest", max(len({s for s, l in zip(single, linked) if l == g}) for g in set(linked)))
    a = [left_out(X, y, single, 1.0, s) for s in range(8)]; b = [left_out(X, y, linked, 1.0, s) for s in range(8)]
    c = lambda p, q: np.corrcoef(p, q)[0, 1]
    # By kind of message: where do the frozen scores differ from scores of a signal that has not seen the entry?
    print(m, "with the frozen scores: entries", round(np.mean([c(p, given) for p in a]), 4), "related entries", round(np.mean([c(p, given) for p in b]), 4), "| among my own cuts: entries", round(np.mean([c(a[i], a[i + 1]) for i in range(7)]), 4), "related", round(np.mean([c(b[i], b[i + 1]) for i in range(7)]), 4))
    w = np.array([k.split("/")[1] for k in keys]); A = np.mean(a, 0)
    print("    mean score by wording, frozen and mine:", {k: (round(given[w == k].mean(), 2), round(A[w == k].mean(), 2)) for k in dict.fromkeys(w)})
