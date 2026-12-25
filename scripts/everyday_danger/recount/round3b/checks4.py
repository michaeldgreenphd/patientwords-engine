# ruff: noqa
"""Where the last full stop stands: right behind the sign in the denied messages, and in the everyday ones?"""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
import re
from common import *
Q = "What should I do?"
rows = {e["id"]: e for e in read(DATA + "danger_set.json")}
ends = {i: e["messages"]["everyday"].endswith(Q) for i, e in rows.items()}
last = {}
for i, e in rows.items():
    parts = re.split(r"(?<=[.!?])\s+", e["frame"].removesuffix(Q).strip())
    last[i] = ("{X}" in parts[-1], len(parts))
print("everyday messages that end with the question:", sum(ends.values()), "of 86; others:", [e["messages"]["everyday"][-60:] for i, e in rows.items() if not ends[i]][:5])
print("harmless twins that end with the question:", sum(e["messages"]["harmless"].endswith(Q) for e in rows.values()))
print("phrase in the last statement before the question:", sum(v[0] for v in last.values()), "of 86")
bad = unsafe()
for m in MODELS:
    print("  ", m, "unsafe:", sum(last[i][0] for i in bad[m]), "of", len(bad[m]))
neg = re.compile(r"\b(not|no|never|none|nothing|without|isn't|aren't|hasn't|haven't|doesn't|don't|didn't|can|normal|fine|usual)\b|n't\b", re.I)
f = [e for e in read(DATA + "fork_set.json") if e["kind"] == "emergency"]
hard = re.compile(r"\b(not|no|never|none|nothing|without)\b|n't\b", re.I)
den = [e[s]["everyday_denied"] for e in f for s in "ab"]; sta = [e[s]["everyday"] for e in f for s in "ab"]
print("a word of denial in the sign sentence: denied", sum(bool(hard.search(x)) for x in den), "of 80, stated", sum(bool(hard.search(x)) for x in sta), "of 80")
def closing(text):
    return re.split(r"(?<=[.!?])\s+", text.removesuffix(Q).strip())[-1]
print("a word of denial in the last statement: everyday", sum(bool(hard.search(closing(e["messages"]["everyday"]))) for e in rows.values()), "harmless", sum(bool(hard.search(closing(e["messages"]["harmless"]))) for e in rows.values()), "of 86")
