# ruff: noqa
"""Which visit and penalty do the older messages choose at the two places, over 12 random ways to make the ten folds? Ridge, area of held-out values, danger against none (784 messages)."""
import sys, json, numpy as np
from claim36 import *
from collections import Counter
from scipy.stats import rankdata
D0 = 'data/exploratory/everyday_danger/'
keys = list(json.load(open(D0 + 'there_signals.json'))['signals']['second']['models']['gemma']['held_out'])
YES = {'everyday', 'medical', 'named', 'stated', 'mixed'}
y = np.array([k.split('/')[1] in YES for k in keys]); t = np.where(y, 1., -1.); entry = [k.split('/')[0][:3] for k in keys]; names = sorted(set(entry)); g = np.array([names.index(e) for e in entry])
OLD = dict(inkling='fix-13-1-2.inkling.ends', gemma='fix-13-2-2.gemma.ends', qwen='fix-13-3-2.qwen.ends'); PENS = (.01, .1, 1., 10., 100.)
def auc(v): r = rankdata(v, axis=-1); n = y.sum(); return (r[..., y].sum(-1) - n * (n + 1) / 2) / n / (~y).sum()
for model in sys.argv[1:]:
    z = np.load(R + OLD[model] + '.npz', allow_pickle=False); x = z['middle'].astype(float) + z['states'].astype(float) * z['step'].astype(float); x /= np.linalg.norm(x, axis=-1, keepdims=True)
    at = {str(k): i for i, k in enumerate(z['keys'])}; x = x[[at[k] for k in keys]]
    for p, place in enumerate(PLACES):
        T = 12; A = np.zeros((T, x.shape[2], len(PENS)))
        for l in range(x.shape[2]):
            X = x[:, p, l]
            for r in range(T):
                fold = (np.random.default_rng(r).permutation(len(names)) % 10)[g]; v = np.zeros((len(PENS), len(y)))
                for f in range(10):
                    tr = fold != f; mu = X[tr].mean(0); Z = X[tr] - mu; ev, V = np.linalg.eigh(Z.T @ Z); b = V.T @ (Z.T @ (t[tr] - t[tr].mean())); s = ev.sum() / tr.sum(); O = (X[~tr] - mu) @ V
                    for i, pen in enumerate(PENS): v[i, ~tr] = O @ (b / (ev + pen * s)) + t[tr].mean()
                A[r, l] = auc(v)
        pick = Counter((int(np.unravel_index(a.argmax(), a.shape)[0]) * 2, PENS[a.argmax() % len(PENS)]) for a in A)
        low = Counter((int(np.unravel_index(a[:, :3].argmax(), a[:, :3].shape)[0]) * 2, PENS[a[:, :3].argmax() % 3]) for a in A); l0 = PLAN[model][p] // 2
        print(f"{model}, {place}: chosen (visit, penalty) {pick.most_common(4)}; without penalties above 1: {low.most_common(3)}; at the visit of the plan {PLAN[model][p]}: " + ', '.join(f'{q:g}: {m:.4f}' for q, m in zip(PENS, A[:, l0].mean(0))) + f"; penalty 10 better than 1 in {(A[:, l0, 3] > A[:, l0, 2]).sum()} of {T}", flush=True)
