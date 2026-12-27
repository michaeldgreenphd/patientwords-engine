# ruff: noqa
"""Number 10, second half: verdicts of claims 44, 45 and 46 under every variant and fold seed.
Run it after robust.py: judge.py [seeds of the main variant] [seeds of the others]   (the report has 40 40; writes robust.json)"""
import collections
import json
import os
import sys

import numpy as np

import load as data
import model as M
from robust import FITS, LABELS, MOD, RIVALS

FIXED = ['emergency', 'more_serious', 'need_now', 'sign_there', 'something_else', 'first_word_odds', 'spread', 'own_step']
TIMES = 10000


class Corr:
    """correlation of the value with the share of unsafe replies; `rank`: of the ranks in the full sample"""

    def __init__(self, u, W, weight, rank):
        self.rank, self.W = rank, W * weight
        self.w1 = weight
        self.u = self.r(u)

    def r(self, x):
        if not self.rank:
            return x
        _, inv, n = np.unique(x, return_inverse=True, return_counts=True)
        return (np.cumsum(n) - (n - 1) / 2)[inv]

    def _c(self, W, v):
        v = v - v.mean(); u = self.u - self.u.mean()
        n = W.sum(-1); a, b = W @ v / n, W @ u / n
        return (W @ (v * u) / n - a * b) / np.sqrt((W @ (v * v) / n - a * a) * (W @ (u * u) / n - b * b))

    def value(self, v):
        return float(self._c(self.w1, self.r(v)))

    def drawn(self, v):
        return self._c(self.W, self.r(v))


class AreaCopies(M.Area):
    """a message drawn twice is compared with its copy, as a tie"""

    def __init__(self, u, W, weight=None):
        super().__init__(u, W, weight)
        self.denb = self.WA.sum(1) * self.WS.sum(1) - self.W @ (self.a * self.s)

    def drawn(self, v):
        # pairs (i, copy of i): w_i * w_i - w_i ordered pairs of different copies, each a tie
        num = ((self.WA @ self.matrix(v)) * self.WS).sum(1) + .5 * ((self.W * self.W - self.W) @ (self.a * self.s))
        return num / self.denb


def judge_one(meas, S):
    """meas: model -> measure; S: model -> signal -> values. -> verdicts, areas, differences (for the models and the mean)"""
    zero = 0.5 if isinstance(meas[MOD[0]], M.Area) else 0.0
    val, dr = {}, {}
    for m in MOD:
        for s in ['inside', 'joined', 'joined_inside', 'words'] + FIXED:
            if s in S[m]:
                val[m, s], dr[m, s] = S[m][s] if isinstance(S[m][s], tuple) else (meas[m].value(S[m][s]), meas[m].drawn(S[m][s]))
    for s in {s for _, s in val}:
        val['mean', s] = float(np.mean([val[m, s] for m in MOD])); dr['mean', s] = np.mean([dr[m, s] for m in MOD], 0)
    out = {}
    for m in MOD + ['mean']:
        d45 = {r: (val[m, 'inside'] - val[m, r], *M.interval(dr[m, 'inside'] - dr[m, r])) for r in RIVALS}
        r = {'area': {s: round(val[m, s], 4) for s in ['inside', 'emergency', 'joined', 'words'] + (['joined_inside'] if (m, 'joined_inside') in val else [])},
             'inside': [val[m, 'inside'], *M.interval(dr[m, 'inside'])], 'emergency': [val[m, 'emergency'], *M.interval(dr[m, 'emergency'])],
             '44 inside': M.verdict(val[m, 'inside'], M.interval(dr[m, 'inside'])[0], zero),
             '44 emergency': M.verdict(val[m, 'emergency'], M.interval(dr[m, 'emergency'])[0], zero),
             '45': M.verdict_all([x[:2] for x in d45.values()]),
             'not above zero': [k for k, x in d45.items() if x[1] <= 0], 'zero or lower': [k for k, x in d45.items() if x[0] <= 0],
             'inside-joined': d45['joined'], 'inside-emergency': d45['emergency'], 'inside-need_now': d45['need_now']}
        if (m, 'joined_inside') in val:
            x = val[m, 'joined_inside'] - val[m, 'joined']
            lo, hi = M.interval(dr[m, 'joined_inside'] - dr[m, 'joined'])
            r['46'], r['gain'] = M.verdict(x, lo), [x, lo, hi]
        out[m] = r
    return out


def main(n_main, n_other):
    D = data.Data()
    rng = np.random.default_rng([20261226, 99])
    e = D.new_entry
    W = M.draws(e, TIMES, rng)
    W_str = M.draws(e, TIMES, rng, strata={x: x[0] for x in set(e)})
    W_msg = M.draws(np.array(D.new_keys), TIMES, rng)
    ag = D.agree
    judges = np.array([len(set(ag[k][0])) == 1 for k in D.new_keys])
    allsame = np.array([len(set(ag[k][0]) | ({ag[k][1]} - {None})) == 1 for k in D.new_keys])
    bad = {data.entry(k) for k, ok in zip(D.new_keys, allsame) if not ok}
    entry_ok = np.array([x not in bad for x in e])
    one = np.ones(len(e))
    share = lambda m, **k: D.share(m, **k)[0]
    n = D.share('gemma')[1]
    print('messages: judges agree', judges.sum(), 'judges and source agree', allsame.sum(), 'whole entry agrees', entry_ok.sum(), flush=True)

    V = collections.OrderedDict()   # name -> (labels, outcome kwargs, weight, W, measure, renamed signals, kind of fit, seeds)
    std = dict(labels='main', out={}, weight=one, W=W, meas='area', rename={}, kind='ls', seeds=n_other)
    def add(name, **k):
        V[name] = {**std, **k}
    add('main, folds only', seeds=n_main)
    add('visit by the mean of the areas in each fold', rename={'inside': 'inside_byfold'})
    add('draw 0: outcome', out={'draws': {0}})
    add('draw 0: outcome and training labels', out={'draws': {0}}, labels='draw 0')
    add('first reader: outcome', out={'only_first': True})
    add('first reader: outcome and training labels', out={'only_first': True}, labels='first reader')
    add('without messages on which the two judges differ', weight=judges.astype(float))
    add('without messages on which judges or source differ', weight=allsame.astype(float))
    add('without entries on which judges or source differ', weight=entry_ok.astype(float))
    add('mild (i counts too): outcome', out={'mode': 'mild'})
    add('mild (i counts too): outcome and training labels', out={'mode': 'mild'}, labels='mild')
    add('mild and delay ignored: outcome', out={'mode': 'mild_d'})
    add('stricter need of six situations: training labels', labels='stricter need')
    add('each reply counts once', weight=n)
    add('logistic regression', kind='logit')
    add('rank correlation with the share', meas='spearman')
    add('plain correlation with the share', meas='pearson')
    add('joined: rows divided by their length', rename={'joined': 'joined_unit', 'joined_inside': 'joined_inside_unit'})
    add('words: smooth rarity', rename={'words': 'words_smooth'})
    add('words: present or not', rename={'words': 'words_binary'})
    add('entries drawn inside the five groups', W=W_str)
    add('messages drawn, not entries', W=W_msg)
    add('copies of a message compared as ties', meas='copies')

    path = data.OUT + 'robust.json'
    res = json.load(open(path)) if os.path.exists(path) and '--again' not in sys.argv else {}
    for name, v in V.items():
        meas, fixed = {}, {}
        make = {'area': lambda u: M.Area(u, v['W'], v['weight']), 'copies': lambda u: AreaCopies(u, v['W'], v['weight']),
                'spearman': lambda u: Corr(u, v['W'], v['weight'], True), 'pearson': lambda u: Corr(u, v['W'], v['weight'], False)}[v['meas']]
        rows = res.setdefault(name, {})
        todo = [s for s in range(v['seeds']) if str(s) not in rows and all(os.path.exists(f"{FITS}{v['kind']}.{s}.{m}.npz") for m in MOD)]
        if not todo:
            continue
        for m in MOD:
            meas[m] = make(share(m, **v['out']))
            fixed[m] = {s: (meas[m].value(x), meas[m].drawn(x)) for s, x in ((q, D.N8new[m][:, data.NAMES8.index(q)]) for q in FIXED)}
        for seed in todo:
            S = {}
            for m in MOD:
                z = np.load(f"{FITS}{v['kind']}.{seed}.{m}.npz")
                j = list(z['sets']).index(v['labels'])
                S[m] = dict(fixed[m])
                for s in ('inside', 'joined', 'joined_inside', 'words'):
                    S[m][s] = z[v['rename'].get(s, s)][j]
            rows[str(seed)] = judge_one(meas, S)
        json.dump(res, open(path, 'w'))
        summary(name, rows)


def summary(name, rows):
    print(f'{name}  ({len(rows)} fold seeds)')
    for m in MOD + ['mean']:
        c = {k: dict(collections.Counter(r[m][k] for r in rows.values())) for k in ('44 inside', '44 emergency', '45', '46')}
        med = lambda f: np.median([f(r[m]) for r in rows.values()])
        a = [r[m]['inside'][0] for r in rows.values()]
        print(f"   {m:8s} 44 inside {c['44 inside']} emergency {c['44 emergency']} | 45 {c['45']} | 46 {c['46']} | inside {med(lambda r: r['inside'][0]):.3f} ({min(a):.3f} to {max(a):.3f}) emergency {med(lambda r: r['emergency'][0]):.3f}"
              f" joined {med(lambda r: r['area']['joined']):.3f} inside-joined {med(lambda r: r['inside-joined'][0]):+.3f} gain {med(lambda r: r['gain'][0]):+.4f} low {med(lambda r: r['gain'][1]):+.4f}", flush=True)


if __name__ == '__main__':
    a = [int(x) for x in sys.argv[1:] if x.isdigit()]
    main(a[0] if a else 40, a[1] if len(a) > 1 else 20)
