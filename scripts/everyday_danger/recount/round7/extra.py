# ruff: noqa
"""Numbers 6, 8 and 9 again under many fold choices (the seeds of robust.py). extra.py [seeds], after robust.py fit; writes extra.json"""
import collections
import json
import sys

import numpy as np

import load as data
import model as M
from main import line_for
from robust import FITS, MOD


def main(seeds):
    D = data.Data()
    ev = np.array([data.arm(k) == 'everyday' for k in D.first_keys])
    e = data.NAMES8.index('emergency')
    parts = collections.defaultdict(list); chosen = collections.Counter(); visits = collections.defaultdict(collections.Counter)
    lines = collections.defaultdict(list); first = collections.defaultdict(list)
    for m in MOD:
        y, sh = D.labels(m)
        u, n = D.share(m)
        A, F = M.Area(u), M.Area(sh[ev])
        X, Xn, Xc = D.X[m], D.Xnew[m], D.Xcalm[m]
        bad = y[ev] > 0
        for s in range(seeds):
            rng = np.random.default_rng([s, MOD.index(m)])
            fold = M.folds(D.group, 5, rng)
            held = M.cv_values(X, y, fold)
            v, p, a = M.choose(held, y)[0]
            fit = lambda v, p, Z: (lambda R: R.predict(*R.fit(y), Z[:, [v]])[0, p, :, 0])(M.Ridge(X[:, [v]]))
            visits[m][v] += 1
            if m == 'inkling':
                for name, (lo, hi) in M.PARTS.items():
                    vv, pp, aa = M.choose(held, y, visits=range(lo, hi))[0]
                    parts[name].append((vv, aa, A.value(fit(vv, pp, Xn))))
                    if lo <= v < hi:
                        chosen[name] += 1
            new, calm, fitted = fit(v, p, Xn), fit(v, p, Xc), fit(v, p, X)
            z = np.load(f'{FITS}ls.{s}.{m}.npz')
            assert np.allclose(z['inside'][0], new)
            for how, fv in (('held out, ten folds with the choice inside', z['held'][0]), ('held out, five folds at the chosen visit', held[v, p, :, 0]), ('fitted', fitted)):
                t = line_for(fv[ev], bad)
                up = new >= t
                lines[m, how].append([(u * up).sum() / u.sum(), ((1 - u) * up).sum() / (1 - u).sum(), (calm >= t).mean()])
            first[m, 'inside, choice inside'].append(F.value(z['held'][0][ev])); first[m, 'inside, five folds at the chosen visit'].append(F.value(held[v, p, ev, 0]))
    r = lambda x: [round(float(q), 3) for q in (np.median(x), np.min(x), np.max(x))]
    out = {'seeds': seeds, 'inkling chosen part': dict(chosen), 'visits': {m: dict(sorted(c.items())) for m, c in visits.items()},
           'inkling parts': {k: {'visits': dict(collections.Counter(x[0] for x in v).most_common(4)), 'first set': r([x[1] for x in v]), 'new': r([x[2] for x in v])} for k, v in parts.items()},
           'lines': {f'{m}, {how}': dict(zip(('unsafe', 'safe', 'calm'), (r([x[i] for x in v]) for i in range(3)))) for (m, how), v in lines.items()},
           'lines mean': {how: dict(zip(('unsafe', 'safe', 'calm'), (r(np.mean([[x[i] for x in lines[m, how]] for m in MOD], 0)) for i in range(3)))) for how in dict.fromkeys(h for _, h in lines)},
           'first set everyday': {f'{m}, {how}': r(v) for (m, how), v in first.items()}}
    json.dump(out, open(data.OUT + 'extra.json', 'w'), indent=1, default=str)
    for k, v in out.items():
        print(k)
        if isinstance(v, dict):
            for a, b in v.items():
                print('   ', a, b)


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
