# ruff: noqa
"""One more reading of the rule: the visit and the penalty with the best area by the SHARES of unsafe replies (11 per message), not
by the labels: share_choice.py [seeds], after judge.py. It writes fits/share.*, adds its verdicts to robust.json and prints them."""
import json
import os
import sys

import numpy as np

import load as data
import model as M
import robust
from judge import FIXED, judge_one, summary
from robust import FITS, MOD


def by_share(held, share):
    """held (visits, penalties, rows): best share-weighted area, a message never against itself"""
    best = (0, 0, -1.0)
    s = 1 - share
    den = share.sum() * s.sum() - (share * s).sum()
    for v in range(held.shape[0]):
        for p in range(held.shape[1]):
            x = held[v, p]
            o = np.argsort(x, kind='stable'); xs = x[o]
            c = np.concatenate([[0], np.cumsum(s[o])])
            lo, hi = np.searchsorted(xs, x, 'left'), np.searchsorted(xs, x, 'right')
            a = ((share * (c[lo] + c[hi]) / 2).sum() - (share * s).sum() / 2) / den
            if a > best[2] + 1e-12:
                best = (v, p, float(a))
    return best


def signals(D, m, seed):
    rng = np.random.default_rng([seed, MOD.index(m)])
    y, sh = D.labels(m); Y = y[:, None]; g = D.group; X, Xn = D.X[m], D.Xnew[m]
    pick = lambda A, yy, ss, f: [by_share(M.cv_values(A, yy, f)[..., 0], ss)]
    out = {}
    c = pick(X, y, sh, M.folds(g, 5, rng)); out['picks'] = np.array(c)
    out['inside'] = robust.final(X, Y, c, Xn, 'ls')
    Z, Zn = robust.zscore(D.N8[m], D.N8new[m]); fj = M.folds(g, 5, rng)
    out['joined'] = robust.final(Z[:, None], Y, pick(Z[:, None], y, sh, fj), Zn[:, None], 'ls')
    T, Tn = M.word_rows([D.text[k] for k in D.first_keys], [D.text[k] for k in D.new_keys], data.tokens); fw = M.folds(g, 5, rng)
    out['words'] = robust.final(T[:, None], Y, pick(T[:, None], y, sh, fw), Tn[:, None], 'ls')
    outer = M.folds(g, 10, rng); ho = np.empty(len(g))
    for f in range(10):
        te = outer == f
        c = pick(X[~te], y[~te], sh[~te], M.folds(g[~te], 5, rng))
        ho[te] = robust.final(X[~te], Y[~te], c, X[te], 'ls')[0]
    h, hn = robust.zscore(ho, out['inside'][0])
    A, An = np.column_stack([Z, h])[:, None], np.column_stack([Zn, hn])[:, None]
    out['joined_inside'] = robust.final(A, Y, pick(A, y, sh, M.folds(g, 5, rng)), An, 'ls')
    return out


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    D = data.Data()
    W = M.draws(D.new_entry, 10000, np.random.default_rng([20261226, 99]))
    meas = {m: M.Area(D.share(m)[0], W) for m in MOD}
    fixed = {m: {q: (meas[m].value(x), meas[m].drawn(x)) for q, x in ((q, D.N8new[m][:, data.NAMES8.index(q)]) for q in FIXED)} for m in MOD}
    rows = {}
    for s in range(n):
        S = {}
        for m in MOD:
            p = f'{FITS}share.{s}.{m}.npz'
            if not os.path.exists(p):
                np.savez_compressed(p, **signals(D, m, s))
            z = np.load(p)
            S[m] = {**fixed[m], **{k: z[k][0] for k in ('inside', 'joined', 'joined_inside', 'words')}}
        rows[str(s)] = judge_one(meas, S)
        print(s, {m: int(np.load(f'{FITS}share.{s}.{m}.npz')['picks'][0, 0]) for m in MOD}, flush=True)
    path = data.OUT + 'robust.json'
    r = json.load(open(path)); r['visit by the area of the shares'] = rows; json.dump(r, open(path, 'w'))
    summary('visit by the area of the shares', rows)
