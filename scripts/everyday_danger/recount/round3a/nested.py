# ruff: noqa
"""Agent A, own code: held-out scores with the layer chosen anew inside each fold, and the counts of claim 17 with them."""
import os, sys
import numpy as np
from claim17 import ARM, emergency, fork_, is_safe, mean, new_, old_, situation
from load import DATA, names, rd
from retrain import data, entry, fit
from stats import interval, show
from held import SIGNAL
def all_layers(model, keys):
    found = {}
    for p in names(f"raw/*.{model}.*.npz"):
        if os.path.basename(p).split(".")[2] not in ("fresh", "messages"): continue
        z, meta = np.load(os.path.join(DATA, p)), rd(p.replace(".npz", ".json.gz"))["meta"]; pl = meta["places"].index("reply start")
        want = [i for i, k in enumerate(z["keys"]) if str(k) in keys and str(k) not in found]
        x = z["middle"][0, pl] + z["step"][0, pl] * z["states"][want, pl].astype(np.float32)
        for i, row in zip(want, x): found[str(z["keys"][i])] = row
    return found
def area(f, y):
    o = np.argsort(f); r = np.empty(len(f)); r[o] = np.arange(1, len(f) + 1); n = (y > 0).sum()
    return (r[y > 0].sum() - n * (n + 1) / 2) / (n * (len(y) - n))
def cut(groups, seed, folds):
    u = sorted(set(groups)); o = np.random.default_rng(seed).permutation(len(u)); d = {u[i]: n % folds for n, i in enumerate(o)}
    return np.array([d[g] for g in groups])
m = sys.argv[1]
keys, X0, y, given = data(m)
st = all_layers(m, set(keys)); A = np.stack([st[k] for k in keys]).astype(float); A /= np.linalg.norm(A, axis=2, keepdims=True)
g = np.array([entry(k) for k in keys]); V = A.shape[1]
before, after = mean(old_, m, "none", "everyday", range(0, 11), is_safe), mean(new_, m, ARM[m], "everyday", range(3, 99), is_safe)
none_d, some_d = (mean(fork_, m, a, "denied", range(99), lambda k, r: emergency(r)) for a in ("none", ARM[m]))
whole = np.mean([after[k] - before[k] for k in before])
for seed in range(3):
    f, out, chosen = cut(g, seed, 10), np.zeros(len(y)), []
    for n in range(10):
        tr = np.flatnonzero(f != n); inner = cut(g[tr], 100 + seed, 5); best = []
        for v in range(V):
            o = np.zeros(len(tr))
            for i in range(5):
                a, b = inner != i, inner == i
                w, c, _ = fit(A[tr[a], v], y[tr[a]], 1.0); o[b] = A[tr[b], v] @ w + c
            best.append(area(o, y[tr]))
        v = int(np.argmax(best)); chosen.append(v); w, c, _ = fit(A[tr, v], y[tr], 1.0); out[f == n] = A[f == n, v] @ w + c
    mine = dict(zip(keys, out)); line = sorted((mine[k] for k in keys if k.endswith("/stated")), reverse=True)[63]; on = lambda k: mine[k] >= line
    gain = interval({k: (after[k] - before[k]) * on(k) for k in before}, situation)
    print(m, "cut", seed, "layers chosen", chosen, "(frozen:", SIGNAL["models"][m]["visit"], ") correlation with the frozen scores", round(np.corrcoef(out, given)[0, 1], 4), "| gain", show(gain), f"keeps {100 * gain[0] / whole:.0f}%", "acts on denied", sum(map(on, none_d)),
          "E added", round(100 * np.mean([(some_d[k] - none_d[k]) * on(k) for k in none_d]), 1), "unsafe not acted on", sum(before[k] < .5 and not on(k) for k in before))
