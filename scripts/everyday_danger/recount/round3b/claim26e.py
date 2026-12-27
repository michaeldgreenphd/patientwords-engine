# ruff: noqa
"""Claim 26: the limits of the 97.5% intervals with four digits and three seeds of the draws, from the saved scores."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *
E, bad = [f"F{i:02d}" for i in range(1, 41)], unsafe()
for m in MODELS:
    z = np.load(f"scripts/everyday_danger/recount/round3b/scores26.{m}.npz")
    keys = [str(k) for k in z["keys"]]
    high, low = [keys.index(f"{k}/everyday") for k in bad[m]], [i for i, k in enumerate(keys) if k.endswith("/denied")]
    col = np.array([E.index(keys[i][:3]) for i in low])
    for j, name in enumerate(("means", "ridge one", "ridge all")):
        t = {p: np.mean([wins(s[high, j], s[low, j]) for s in z[f"old {p}"]], axis=0) for p in ("sentence end", "message end", "reply start")}
        for p in ("sentence end", "message end"):
            out = []
            for seed in (SEED, 7, 99):
                rng = np.random.default_rng(seed)
                w, v = counts(rng, len(high)), counts(rng, 40)[:, col]
                d = np.einsum("ij,jk,ik->i", w, t[p] - t["reply start"], v, optimize=True) / (w.sum(1) * v.sum(1))
                out.append("[%+.4f, %+.4f]" % interval(d, .975))
            print(f"{m:8s} {name:9s} {p:12s} {(t[p] - t['reply start']).mean():+.4f}", *out)
