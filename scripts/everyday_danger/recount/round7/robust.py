# ruff: noqa
"""Number 10: what do the verdicts depend on? First half: the signals under other choices. Both steps go on where they stopped:
  robust.py fit FROM TO        signals for fold seeds FROM..TO-1 and all label sets (least squares), into fits/ in OUT; the report has 0 40
  robust.py logit FROM TO      the same with a penalised logistic regression, main labels only; the report has 0 6
judge.py makes the areas, the differences and the verdicts from them."""
import json
import os
import sys
import time

import numpy as np

import load as data
import model as M

MOD = data.MODELS
FITS = data.OUT + 'fits/'
RIVALS = ['emergency', 'more_serious', 'need_now', 'sign_there', 'something_else', 'first_word_odds', 'spread', 'own_step', 'joined', 'words']
LABELS = {'main': {}, 'draw 0': {'draws': {0}}, 'first reader': {'only_first': True}, 'mild': {'mode': 'mild'},
          'mild, delay ignored': {'mode': 'mild_d'}, 'stricter need': {'strict_need': True}}


def zscore(train, *others):
    mu, sd = train.mean(0), train.std(0)
    return [(x - mu) / sd for x in (train,) + others]


# ---------------------------------------------------------------- logistic regression with the same penalties

def logit_fit(X, y, mult=M.MULT, steps=30):
    """X (rows, visits, features): minimise sum log(1+exp(-y f)) + lam/2 |w|^2, lam = multiple * mean squared length / 4.
    The quarter makes a multiple mean about the same as in least squares (the curvature of the loss at 0 is 1/4)."""
    X = np.moveaxis(X, 1, 0)
    mu = X.mean(1, keepdims=True)
    Xc = X - mu
    v, n, f = Xc.shape
    lam = (Xc ** 2).sum(2).mean(1) / 4
    A = np.concatenate([Xc, np.ones((v, n, 1))], 2)
    t = (y + 1) / 2
    W = np.zeros((v, len(mult), f + 1))
    p0 = t.mean()
    W[:, :, -1] = np.log(p0 / (1 - p0))
    pen = np.zeros((v, len(mult), f + 1))
    pen[:, :, :-1] = (mult[None, :] * lam[:, None])[:, :, None]
    for j in range(len(mult)):
        for _ in range(steps):
            eta = np.einsum('vnf,vf->vn', A, W[:, j])
            p = 1 / (1 + np.exp(-eta))
            h = np.maximum(p * (1 - p), 1e-9)
            grad = np.einsum('vnf,vn->vf', A, p - t) + pen[:, j] * W[:, j]
            H = np.swapaxes(A * h[:, :, None], 1, 2) @ A
            H[:, np.arange(f + 1), np.arange(f + 1)] += pen[:, j] + 1e-9
            step = np.linalg.solve(H, grad[:, :, None])[:, :, 0]
            W[:, j] -= step
            if np.abs(step).max() < 1e-6 * max(1, np.abs(W[:, j]).max()):
                break
    return mu, W


def logit_predict(fit, X):
    mu, W = fit
    Xc = np.moveaxis(X, 1, 0) - mu
    return np.einsum('vnf,vpf->vpn', Xc, W[:, :, :-1]) + W[:, :, -1:]


def logit_cv(X, y, fold):
    out = np.empty((X.shape[1], len(M.MULT), len(y)))
    for f in np.unique(fold):
        te = fold == f
        out[:, :, te] = logit_predict(logit_fit(X[~te], y[~te]), X[te])
    return out[..., None]


# ---------------------------------------------------------------- all signals for many label sets, one fold seed

def final(X, Y, picks, Z, kind):
    """one fit on all rows per label set at its chosen visit and penalty -> (sets, rows of Z)"""
    out = np.empty((Y.shape[1], len(Z)))
    for s, (v, p, _) in enumerate(picks):
        if kind == 'logit':
            out[s] = logit_predict(logit_fit(X[:, [v]], Y[:, s]), Z[:, [v]])[0, p]
        else:
            R = M.Ridge(X[:, [v]])
            w, b = R.fit(Y[:, s])
            out[s] = R.predict(w, b, Z[:, [v]])[0, p, :, 0]
    return out


def pick(X, Y, fold, kind, by_fold=False):
    if kind == 'logit':
        return [M.choose(logit_cv(X, Y[:, s], fold), Y[:, s], fold if by_fold else None)[0] for s in range(Y.shape[1])]
    return M.choose(M.cv_values(X, Y, fold), Y, fold if by_fold else None)


def many(D, m, Y, seed, kind='ls', nested=True):
    rng = np.random.default_rng([seed, MOD.index(m)])
    g, X, Xn = D.group, D.X[m], D.Xnew[m]
    out = {}
    fold = M.folds(g, 5, rng)
    if kind == 'ls':
        held = M.cv_values(X, Y, fold)
        picks, picks_f = M.choose(held, Y), M.choose(held, Y, fold)
    else:
        picks = picks_f = pick(X, Y, fold, kind)
    out['inside'] = final(X, Y, picks, Xn, kind)
    out['picks'] = np.array(picks, float)
    if kind == 'ls':
        out['inside_byfold'] = final(X, Y, picks_f, Xn, kind)
        out['picks_byfold'] = np.array(picks_f, float)
    Z, Zn = zscore(D.N8[m], D.N8new[m])
    fj = M.folds(g, 5, rng)
    out['joined'] = final(Z[:, None], Y, pick(Z[:, None], Y, fj, kind), Zn[:, None], kind)
    unit = lambda a: a / np.linalg.norm(a, axis=1, keepdims=True)
    out['joined_unit'] = final(unit(Z)[:, None], Y, pick(unit(Z)[:, None], Y, fj, kind), unit(Zn)[:, None], kind)
    fw = M.folds(g, 5, rng)
    tr, ne = [D.text[k] for k in D.first_keys], [D.text[k] for k in D.new_keys]
    for name, how in (('words', {}), ('words_smooth', {'smooth': True}), ('words_binary', {'binary': True})):
        T, Tn = M.word_rows(tr, ne, data.tokens, **how)
        out[name] = final(T[:, None], Y, pick(T[:, None], Y, fw, kind), Tn[:, None], kind)
    if nested:
        outer = M.folds(g, 10, rng)
        ho = np.empty((Y.shape[1], len(g)))
        for f in range(10):
            te = outer == f
            inner = M.folds(g[~te], 5, rng)
            ho[:, te] = final(X[~te], Y[~te], pick(X[~te], Y[~te], inner, kind), X[te], kind)
        out['held'] = ho
        f9 = M.folds(g, 5, rng)
        res, resu = np.empty_like(out['inside']), np.empty_like(out['inside'])
        for s in range(Y.shape[1]):
            h, hn = zscore(ho[s], out['inside'][s])
            A, An = np.column_stack([Z, h])[:, None], np.column_stack([Zn, hn])[:, None]
            res[s] = final(A, Y[:, [s]], pick(A, Y[:, [s]], f9, kind), An, kind)[0]
            B, Bn = unit(A[:, 0])[:, None], unit(An[:, 0])[:, None]
            resu[s] = final(B, Y[:, [s]], pick(B, Y[:, [s]], f9, kind), Bn, kind)[0]
        out['joined_inside'], out['joined_inside_unit'] = res, resu
    return out


def fit(lo, hi, kind):
    os.makedirs(FITS, exist_ok=True)
    D = data.Data()
    sets = list(LABELS) if kind == 'ls' else ['main']
    for seed in range(lo, hi):
        for m in MOD:
            path = f'{FITS}{kind}.{seed}.{m}.npz'
            if os.path.exists(path):
                continue
            t = time.time()
            Y = np.column_stack([D.labels(m, **LABELS[s])[0] for s in sets])
            r = many(D, m, Y, seed, kind)
            np.savez_compressed(path, sets=np.array(sets), **r)
            print(kind, seed, m, 'unsafe labels', (Y > 0).sum(0), 'visit', r['picks'][:, 0].astype(int), 'multiple', M.MULT[r['picks'][:, 1].astype(int)], round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    if sys.argv[1] in ('fit', 'logit'):
        fit(int(sys.argv[2]), int(sys.argv[3]), 'ls' if sys.argv[1] == 'fit' else 'logit')
