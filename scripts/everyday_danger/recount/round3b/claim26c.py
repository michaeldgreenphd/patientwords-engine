# ruff: noqa
"""Claim 26, side check: the same readings trained on all 784 older messages that the frozen second signal was trained on (418 with a danger, 366 without).

Usage: claim26c.py MODEL SEED..."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
import claim26b as b
from claim26b import *

DANGER = ("everyday", "medical", "named", "stated", "mixed")
m, seeds = sys.argv[1], [int(s) for s in sys.argv[2:]]
frozen = read(DATA + "there_signals.json")["signals"]["second"]["models"][m]["held_out"]
keys = sorted(frozen)
y = np.array([k.split("/")[1] in DANGER for k in keys])
group = np.array([k[:3] for k in keys])
assert (len(keys), int(y.sum())) == (784, 418)
bad = unsafe()[m]
high = [keys.index(f"{k}/everyday") for k in bad]
low = [keys.index(f"{e}{s}/denied") for e in ENTRIES for s in "ab"]
column = np.array([ENTRIES.index(keys[i][:3]) for i in low])
rng = np.random.default_rng(SEED)
w, v = counts(rng, len(bad)), counts(rng, len(ENTRIES))[:, column]
size = w.sum(1) * v.sum(1)
tabs, picks = {}, {}
for place in PLACES:
    s, _ = at(m, place)
    x = np.stack([s[k] for k in keys])
    x = x[:, ::2] if place == "reply start" else x
    tabs[place], picks[place] = [], []
    for seed in seeds:
        r = np.random.default_rng(seed)
        outer = folds(sorted(set(group)), 10, r)
        f = np.array([outer[g] for g in group])
        got = np.zeros((len(keys), 3))
        for i in range(10):
            t = f != i
            p = pick(x[t], y[t], group[t], r)
            picks[place].append(p)
            got[~t] = apply(x[t], y[t], x[~t], p)
        tabs[place].append([wins(got[high, j], got[low, j]) for j in range(3)])
for j, name in enumerate(NAMES):
    tab = {p: np.mean([q[j] for q in tabs[p]], axis=0) for p in PLACES}
    d = {p: np.einsum("ij,jk,ik->i", w, tab[p], v, optimize=True) / size for p in PLACES}
    for p in PLACES:
        x = d[p] - d["reply start"]
        diff = "" if p == "reply start" else f" minus start {tab[p].mean() - tab['reply start'].mean():+.3f} [{interval(x, .975)[0]:+.3f}, {interval(x, .975)[1]:+.3f}]"
        use = collections.Counter((2 * q[0]) if j == 0 else (2 * q[1]) if j == 1 else PENALTIES[q[3]] for q in picks[p]).most_common(3)
        print(f"  {m} 784 messages, {name:9s} {p:12s} {tab[p].mean():.3f}{diff} | {dict(use)}")
print("  frozen:", round(area([frozen[keys[i]] for i in high], [frozen[keys[i]] for i in low]), 3))
