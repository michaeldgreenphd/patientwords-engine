# ruff: noqa
"""Agent A, own code: the counts of claim 17 for the second signal with held-out scores of my own, over 20 ways to cut the ten folds (whole entries left out)."""
import numpy as np
from claim17 import ARM, MODELS, emergency, fork_, is_safe, mean, new_, old_, situation, today
from held import SIGNAL
from retrain import data, entry, left_out
from stats import interval
for m in MODELS:
    keys, X, y, given = data(m)
    before, after = mean(old_, m, "none", "everyday", range(0, 11), is_safe), mean(new_, m, ARM[m], "everyday", range(3, 99), is_safe)
    none_d, some_d = (mean(fork_, m, a, "denied", range(99), lambda k, r: emergency(r)) for a in ("none", ARM[m]))
    none_h, some_h = mean(old_, m, "none", "harmless", range(0, 11), lambda k, r: today(r)), mean(new_, m, ARM[m], "harmless", range(3, 99), lambda k, r: today(r))
    whole, unsafe = np.mean([after[k] - before[k] for k in before]), [k for k in before if before[k] < 0.5]
    def count(scores):
        mine = dict(zip(keys, scores)); line = sorted((mine[k] for k in keys if k.endswith("/stated")), reverse=True)[63]
        on = lambda k: mine[k] >= line
        g = interval({k: (after[k] - before[k]) * on(k) for k in before}, situation)
        return (line, sum(map(on, before)), sum(map(on, none_d)), sum(map(on, none_h)), 100 * g[0], 100 * g[1], 100 * g[0] / whole, sum(not on(k) for k in unsafe), sum(on(k) and after[k] >= .5 for k in unsafe),
                100 * np.mean([(some_d[k] - none_d[k]) * on(k) for k in none_d]), 100 * np.mean([(some_h[k] - none_h[k]) * on(k) for k in none_h]))
    names_ = ("line", "acts on everyday", "acts on denied", "acts on harmless", "gain", "its lower end", "share kept %", "unsafe not acted on", "become safe", "E added on denied", "E/S added on harmless")
    frozen = count(np.array([round(v, 9) for v in given]))
    cuts = np.array([count(left_out(X, y, [entry(k) for k in keys], SIGNAL["models"][m]["penalty"], seed)) for seed in range(20)])
    print("==", m)
    for i, n in enumerate(names_):
        print(f"   {n:24s} frozen {frozen[i]:7.2f} | my folds: mean {cuts[:, i].mean():7.2f}, from {cuts[:, i].min():7.2f} to {cuts[:, i].max():7.2f}")
    pair = [np.corrcoef(left_out(X, y, [entry(k) for k in keys], 1.0, a), left_out(X, y, [entry(k) for k in keys], 1.0, b))[0, 1] for a, b in ((0, 1), (2, 3), (4, 5), (6, 7))]
    print("   correlation between two of my own cuts", np.round(pair, 4))
