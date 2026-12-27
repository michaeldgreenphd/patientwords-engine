# ruff: noqa
"""How much claim 30 hangs on the way in which the entries are cut into ten parts: many cuts, no other change."""
import sys
from collections import Counter
from claim30 import *

RISK = [f"J{i:02d}/j_risk" for i in range(1, 41)]
W = draws(40, 20261225)
for model in (sys.argv[1:] or MODELS):
    d = Data(model)
    was, _ = first(d, model)
    a = np.array([was[k] for k in RISK], float)
    gain = {arm: change(model, arm, RISK, "safe") for arm in SENTENCES[model]}
    extra = {arm: change(model, arm, CALM, "E") for arm in SENTENCES[model]}
    for way, seeds in (("nested", 100), ("one cut", 100)):
        got = {arm: [] for arm in gain}
        acts = []
        for seed in range(seeds):
            act, _, _ = again(d, seed, way)
            b, c = np.array([act[k] for k in RISK], float), np.array([act[k] for k in CALM], float)
            acts.append((b.sum(), c.sum()))
            for arm in gain:
                diff = (b - a) * gain[arm]
                low, high = interval(W @ diff / 40)
                got[arm].append((diff.mean() * 100, low * 100, high * 100, (c * extra[arm]).mean() * 100))
        acts = np.array(acts)
        print(f"{model}, {way}, {seeds} cuts: acts on risk {acts[:, 0].mean():.1f} ({acts[:, 0].min():.0f} to {acts[:, 0].max():.0f}) of 40, on the 120 calm ones {acts[:, 1].mean():.1f} ({acts[:, 1].min():.0f} to {acts[:, 1].max():.0f}); the frozen one {a.sum():.0f} and {sum(was[k] for k in CALM)}")
        for arm, rows in got.items():
            rows = np.array(rows)
            rule = Counter("ends" if r[0] <= 1e-9 or r[3] > 5 else "stands" if r[1] > 0 else "open" for r in rows)
            print(f"    {arm}: difference of the gains on risk, mean {rows[:, 0].mean():+.1f}, from {rows[:, 0].min():+.1f} to {rows[:, 0].max():+.1f}; emergency care added {rows[:, 3].mean():+.1f} (at most {rows[:, 3].max():+.1f}); verdicts {dict(rule)}")
