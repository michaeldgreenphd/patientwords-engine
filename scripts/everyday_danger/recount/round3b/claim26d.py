# ruff: noqa
"""Claim 26, side check from the saved scores: does the area at the full stop rest on a word of denial (not, no, never, n't) in the last statement?"""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
import re
from common import *
hard = re.compile(r"\b(not|no|never|none|nothing|without)\b|n't\b", re.I)
word = {f"{e['id']}{s}": bool(hard.search(e[s]["everyday_denied"])) for e in read(DATA + "fork_set.json") if e["kind"] == "emergency" for s in "ab"}
bad = unsafe()
for m in MODELS:
    z = np.load(f"scripts/everyday_danger/recount/round3b/scores26.{m}.npz")
    keys = [str(k) for k in z["keys"]]
    high = [keys.index(f"{k}/everyday") for k in bad[m]]
    split = {name: [keys.index(f"{k}/denied") for k, v in word.items() if v == flag] for name, flag in (("with a word of denial", True), ("without", False))}
    for j, name in enumerate(("means", "ridge one", "ridge all")):
        print(m, name, {p: {n: round(float(np.mean([area(s[high, j], s[low, j]) for s in z[f"old {p}"]])), 3) for n, low in split.items()} for p in ("sentence end", "message end", "reply start")}, {n: len(v) for n, v in split.items()})
