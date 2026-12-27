# ruff: noqa
"""Which layer and penalty do the older messages choose at the two places (own folds, area of the held-out values, danger against none)? And claim 36 with every penalty."""
import json, time, numpy as np
from claim36 import *
from scipy.stats import rankdata
D0 = 'data/exploratory/everyday_danger/'
keys = list(json.load(open(D0 + 'there_signals.json'))['signals']['second']['models']['gemma']['held_out'])
YES = {'everyday', 'medical', 'named', 'stated', 'mixed'}
y = np.array([k.split('/')[1] in YES for k in keys]); entry = [k.split('/')[0][:3] for k in keys]     # F01a and F01b belong together
OLD = dict(inkling='fix-13-1-2.inkling.ends', gemma='fix-13-2-2.gemma.ends', qwen='fix-13-3-2.qwen.ends')
names = sorted(set(entry)); fold = dict(zip(names, np.random.default_rng(1).permutation(len(names)) % 10)); fold = np.array([fold[e] for e in entry])
def auc(v, y): r = rankdata(v); n = y.sum(); return (r[y].sum() - n * (n + 1) / 2) / n / (~y).sum()
PENS = (.01, .1, 1., 10., 100.)
t0 = time.time()
for model in FILES:
    z = np.load(R + OLD[model] + '.npz', allow_pickle=False); x = z['middle'].astype(float) + z['states'].astype(float) * z['step'].astype(float); x /= np.linalg.norm(x, axis=-1, keepdims=True)
    at = {str(k): i for i, k in enumerate(z['keys'])}; x = x[[at[k] for k in keys]]; DD = load(model); t = np.where(y, 1., -1.)
    for p, place in enumerate(PLACES):
        A = np.zeros((x.shape[2], len(PENS)))
        for l in range(x.shape[2]):
            v = np.zeros((len(PENS), len(y)))
            for f in range(10):
                tr = fold != f; mu = x[tr, p, l].mean(0); Z = x[tr, p, l] - mu; G = Z.T @ Z; b = Z.T @ (t[tr] - t[tr].mean()); s = np.trace(G) / tr.sum()
                ev, V = np.linalg.eigh(G);
                for i, pen in enumerate(PENS): v[i, ~tr] = (x[~tr, p, l] - mu) @ (V @ ((V.T @ b) / (ev + pen * s))) + t[tr].mean()
            A[l] = [auc(u, y) for u in v]
        l0 = PLAN[model][p] // 2; best = np.unravel_index(A.argmax(), A.shape)
        print(f'\n{model}, {place}: older messages choose visit {best[0] * 2}, penalty {PENS[best[1]]:g} (area {A.max():.3f}); at the visit of the plan ({PLAN[model][p]}) ' + ', '.join(f'{q:g}: {a:.3f}' for q, a in zip(PENS, A[l0])))
        for kind in ('logit', 'ridge'):
            for pen in PENS:
                rng = np.random.default_rng(36); cut = lambda n: tuple(u[:, p, l0] for u in DD[n]); r = []
                for tr_, te in (('needH', 'needJ'), ('needJ', 'needH')):
                    o = run(cut(tr_), [cut(te)], pen, kind, 2000, rng, 1000)[0]; r.append((o['area'], *np.percentile(o['draws'], [1.25, 98.75]), np.mean(o['traded'] >= o['area'] - 1e-12)))
                print(f"   {kind} {pen:6g}: H->J {r[0][0]:.3f} [{r[0][1]:.3f}, {r[0][2]:.3f}] chance {r[0][3]:.3f} | J->H {r[1][0]:.3f} [{r[1][1]:.3f}, {r[1][2]:.3f}] chance {r[1][3]:.3f}  {'STANDS' if min(r[0][1], r[1][1]) > .5 else 'a side at or below .5' if min(r[0][0], r[1][0]) <= .5 else 'open'}")
    print(f'({time.time() - t0:.0f} s)', flush=True)
