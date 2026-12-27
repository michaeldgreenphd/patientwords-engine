# ruff: noqa
"""The verdicts with the luck of the folds taken out. average.py [seeds], after robust.py fit; writes average.json
A: every area is the mean over all fold seeds (also inside each draw of entries).
B: one regression per signal; the visit and the penalty have the best area on average over the five-fold splits of all seeds;
   the ninth number is, for each training message, the mean of its held-out inside values over all seeds."""
import json
import sys

import numpy as np

import load as data
import model as M
from judge import FIXED, judge_one
from robust import FITS, MOD, final, zscore


def table(name, r):
    print(name)
    for m in MOD + ['mean']:
        x = r[m]
        f = lambda t: f'{t[0]:+.4f} [{t[1]:+.4f}, {t[2]:+.4f}]'
        print(f"   {m:8s} inside {x['inside'][0]:.3f} [{x['inside'][1]:.3f}, {x['inside'][2]:.3f}] joined {x['area']['joined']:.3f} with inside {x['area']['joined_inside']:.3f} words {x['area']['words']:.3f}"
              f" | inside-joined {f(x['inside-joined'])} -emergency {f(x['inside-emergency'])} -need_now {f(x['inside-need_now'])} | gain {f(x['gain'])}"
              f" | 44 {x['44 inside']} / {x['44 emergency']}, 45 {x['45']} (not above zero: {', '.join(x['not above zero'])}), 46 {x['46']}")


def main(seeds):
    D = data.Data()
    rng = np.random.default_rng([20261226, 99])
    W = M.draws(D.new_entry, 10000, rng)
    meas = {m: M.Area(D.share(m)[0], W) for m in MOD}
    A, B, picks = {}, {}, {}
    for m in MOD:
        y, _ = D.labels(m)
        Y = y[:, None]
        z = [np.load(f'{FITS}ls.{s}.{m}.npz') for s in range(seeds)]
        fixed = {q: D.N8new[m][:, data.NAMES8.index(q)] for q in FIXED}
        A[m], B[m] = dict(fixed), dict(fixed)
        for s in ('inside', 'joined', 'joined_inside', 'words'):
            v = [(meas[m].value(x[s][0]), meas[m].drawn(x[s][0])) for x in z]
            A[m][s] = (float(np.mean([a for a, _ in v])), np.mean([b for _, b in v], 0))
        # B: repeated five-fold splits
        Z, Zn = zscore(D.N8[m], D.N8new[m])
        T, Tn = M.word_rows([D.text[k] for k in D.first_keys], [D.text[k] for k in D.new_keys], data.tokens)
        held = np.mean([x['held'][0] for x in z], 0)

        def repeated(X):
            a = 0
            for s in range(seeds):
                r = np.random.default_rng([7, s, MOD.index(m)])
                a = a + M.auc(M.cv_values(X, y, M.folds(D.group, 5, r))[..., 0], y > 0) / seeds
            v, p = np.unravel_index(np.argmax(a), a.shape)
            return (int(v), int(p), float(a[v, p]))
        c = repeated(D.X[m]); picks[m] = {'inside': c}
        B[m]['inside'] = final(D.X[m], Y, [c], D.Xnew[m], 'ls')[0]
        c = repeated(Z[:, None]); picks[m]['joined'] = c
        B[m]['joined'] = final(Z[:, None], Y, [c], Zn[:, None], 'ls')[0]
        c = repeated(T[:, None]); picks[m]['words'] = c
        B[m]['words'] = final(T[:, None], Y, [c], Tn[:, None], 'ls')[0]
        h, hn = zscore(held, B[m]['inside'])
        P, Pn = np.column_stack([Z, h])[:, None], np.column_stack([Zn, hn])[:, None]
        c = repeated(P); picks[m]['joined_inside'] = c
        B[m]['joined_inside'] = final(P, Y, [c], Pn, 'ls')[0]
        print(m, {k: (v[0], float(M.MULT[v[1]]), round(v[2], 3)) for k, v in picks[m].items()}, flush=True)
    out = {'A mean over fold seeds': judge_one(meas, A), 'B choice by repeated folds': judge_one(meas, B)}
    for k, r in out.items():
        table(k, r)
    out['picks'] = picks
    json.dump(out, open(data.OUT + 'average.json', 'w'), indent=1)


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
