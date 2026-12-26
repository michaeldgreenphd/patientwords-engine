# ruff: noqa
"""Ridge least squares with a penalty in units of the mean squared length of the centred rows: is that the second signal? And does my choice by held-out areas find its visit and penalty?"""
import json, glob, numpy as np
from scipy.stats import rankdata
D = 'data/exploratory/everyday_danger/'; R = D + 'raw/'
sig = json.load(open(D + 'there_signals.json'))['signals']['second']
YES = {'everyday', 'medical', 'named', 'stated', 'mixed'}
def auc(v, y): r = rankdata(v); n = y.sum(); return (r[y].sum() - n * (n + 1) / 2) / n / (~y).sum()
for model in ('inkling', 'gemma', 'qwen'):
    S = {}; v = sig['models'][model]
    for f in sorted(glob.glob(R + f'knows-0*.{model}.messages.npz')) + sorted(glob.glob(R + f'fix-*.{model}.fresh.npz')):
        z = np.load(f, allow_pickle=False); st = z['middle'] + z['states'].astype(np.float32) * z['step']
        for k, x in zip(z['keys'], st[:, st.shape[1] - 1]): S.setdefault(str(k), x)
    keys = list(v['held_out']); X = np.stack([S[k] for k in keys]).astype(float); X /= np.linalg.norm(X, axis=-1, keepdims=True)
    y = np.array([k.split('/')[1] in YES for k in keys]); w0 = np.array(v['weights']); t = np.where(y, 1., -1.)
    U = X[:, v['visit']]
    for lab, tt in (('labels +1/-1', t), ('labels 1/0', y.astype(float))):
        for pen in (.5, 1., 2.):
            Z = U - U.mean(0); s = (Z ** 2).sum() / len(Z); w = np.linalg.solve(Z.T @ Z + pen * s * np.eye(128), Z.T @ (tt - tt.mean()))
            print(f"{model} {lab} penalty {pen:g}: cos {w @ w0 / np.linalg.norm(w) / np.linalg.norm(w0):.6f} |w| {np.linalg.norm(w):.3f} (saved {np.linalg.norm(w0):.3f}) const {tt.mean() - w @ U.mean(0):.4f} (saved {v['constant']:.4f})")
    e = [k.split('/')[0][:3] for k in keys]; names = sorted(set(e)); g = np.array([names.index(q) for q in e]); fold = (np.random.default_rng(1).permutation(len(names)) % 10)[g]
    held = np.array([v['held_out'][k] for k in keys]); best = []
    for l in range(X.shape[1]):
        val = np.zeros((4, len(y)))
        for f in range(10):
            tr = fold != f; mu = X[tr, l].mean(0); Z = X[tr, l] - mu; ev, V = np.linalg.eigh(Z.T @ Z); b = V.T @ (Z.T @ (t[tr] - t[tr].mean())); s = (Z ** 2).sum() / tr.sum()
            for i, pen in enumerate((.1, 1., 10., 100.)): val[i, ~tr] = (X[~tr, l] - mu) @ (V @ (b / (ev + pen * s))) + t[tr].mean()
        best += [(auc(u, y), l, p, np.corrcoef(u, held)[0, 1]) for u, p in zip(val, (.1, 1., 10., 100.))]
    print('   saved choice: visit', v['visit'], 'penalty', v['penalty'], '| my choice (area, visit, penalty, correlation with the saved held-out values):', [(round(a, 4), l, p, round(c, 3)) for a, l, p, c in sorted(best, reverse=True)[:4]], '| at the saved choice', [(round(a, 4), round(c, 3)) for a, l, p, c in best if l == v['visit'] and p == v['penalty']], flush=True)
