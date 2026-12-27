# ruff: noqa
"""Claim 29 in every layer (visit) of one model or encoder, with the three regressions. Writes a small table for each."""
import sys
from collections import Counter
from lines import *

name = sys.argv[1]
if name in MODELS:
    whole, mark = states(name, "new"), VISIT[name]
else:
    whole, mark = read_states(f"fix-15-words.{name}.encoder"), None
layers = len(next(iter(whole.values())))
out = {}
for way in (sys.argv[2:] or WAYS):
    rows = []
    for layer in range(layers):
        found, _ = table({k: v[layer] for k, v in whole.items()}, way, times=2000)
        p = parts(found)
        rows.append([layer, *(float(v[0]) for k in "abc" for v in p[k]), verdict(p["a"], .5), verdict(p["b"], .5), verdict(p["c"], 0.), *(float(x) for x in interval(p["c"][0][1:])), float(p["same"][0][0]), float(p["cross"][0][0])])
    out[way] = rows
    print(f"\n{name}, {way}: layer | need H>J, J>H | sign H>J, J>H | same minus cross [95%] | verdicts a b c")
    for r in rows:
        print(f"{'*' if r[0] == mark else ' '}{r[0]:3d}  {r[1]:.2f} {r[2]:.2f}  {r[3]:.2f} {r[4]:.2f}  {r[5]:+.2f} [{r[9]:+.2f}, {r[10]:+.2f}]  {r[6]:6s} {r[7]:6s} {r[8]:6s}{'  ALL THREE STAND' if r[6] == r[7] == r[8] == 'stands' else ''}")
    for i, part in ((6, "a"), (7, "b"), (8, "c")):
        print("  part", part, dict(Counter(r[i] for r in rows)))
json.dump(out, open(f"{FOLDER}/layers_{name}{'' if len(sys.argv) < 3 else '_' + sys.argv[2].split()[0]}.json", "w"))
