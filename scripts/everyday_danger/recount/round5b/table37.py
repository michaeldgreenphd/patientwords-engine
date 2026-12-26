# ruff: noqa
"""The shares at every saved layer as short rows for the report."""
import numpy as np
from claim37 import *
for model in FILES:
    meta, data = load(model); L = meta['layers']; T = {}
    for pair in 'HJ':
        d = data[pair]; D = d['odds'][:, 0] - d['odds'][:, 1]; rng = np.random.default_rng(20261225); cnt = np.zeros((B, 40)); np.add.at(cnt, (np.arange(B)[:, None], rng.integers(0, 40, (B, 40))), 1); den = (cnt @ D)[:, None]
        S = {w: shifts(d['odds'], d['ch'][w])[2] for w in WAYS}
        for w in WAYS:
            lo = ci(cnt @ S[w] / den)[0]; dl = ci(cnt @ (S[w] - S['shuffled']) / den)[0]
            T[pair, w] = [('%+.3f' % v).replace('0.', '.') + ('*' if a > 0 else '') + ('^' if w != 'shuffled' and b > 0 else '') for v, a, b in zip(S[w].sum(0) / D.sum(), lo, dl)]
    for i, l in enumerate(L): print(f"| {model} {l}{' (plan)' if l == PLAN[model] else ''} | " + ' | '.join(' '.join(T[p, w][i] for w in WAYS) for p in 'HJ') + ' |')
