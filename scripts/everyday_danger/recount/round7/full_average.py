# ruff: noqa
"""Areas, all differences and the kinds of messages as means over the 40 fold seeds (also inside each draw of entries).
Run it after robust.py fit 0 40; it writes full_average.json."""
import json

import numpy as np

import load as data
import model as M
from judge import FIXED
from robust import FITS, MOD, RIVALS

D = data.Data()
W = M.draws(D.new_entry, 10000, np.random.default_rng([20261226, 99]))
TR = ['inside', 'joined', 'joined_inside', 'words']
Z = {m: [np.load(f'{FITS}ls.{s}.{m}.npz') for s in range(40)] for m in MOD}
V = {m: {s: np.stack([z[s][0] for z in Z[m]]) for s in TR} for m in MOD}


def table(make):
    val, dr, spread = {}, {}, {}
    for m in MOD:
        A = make(D.share(m)[0])
        for s in TR + FIXED:
            vs = V[m][s] if s in TR else [D.N8new[m][:, data.NAMES8.index(s)]]
            r = [(A.value(v), A.drawn(v)) for v in vs]
            val[m, s], dr[m, s] = float(np.mean([a for a, _ in r])), np.mean([b for _, b in r], 0)
            spread[m, s] = [a for a, _ in r]
    for s in TR + FIXED:
        val['mean', s] = float(np.mean([val[m, s] for m in MOD])); dr['mean', s] = np.mean([dr[m, s] for m in MOD], 0)
        spread['mean', s] = list(np.mean([spread[m, s] for m in MOD], 0))
    return val, dr, spread


out = {}
kinds = [('all', lambda u: M.Area(u, W))] + [(k, (lambda k: lambda u: M.Area(u, W, weight=(D.kind == k).astype(float)))(k)) for k in data.KINDS] + [('same kind only', lambda u: M.Area(u, W, kind=D.kind))]
for name, make in kinds:
    val, dr, sp = table(make)
    o = out[name] = {}
    for m in MOD + ['mean']:
        o[m] = {s: [val[m, s], *M.interval(dr[m, s])] for s in TR + FIXED}
        o[m]['range'] = {s: [min(sp[m, s]), max(sp[m, s])] for s in TR}
        o[m]['inside minus'] = {r: [val[m, 'inside'] - val[m, r], *M.interval(dr[m, 'inside'] - dr[m, r])] for r in RIVALS}
        o[m]['gain'] = [val[m, 'joined_inside'] - val[m, 'joined'], *M.interval(dr[m, 'joined_inside'] - dr[m, 'joined'])]
json.dump(out, open(data.OUT + 'full_average.json', 'w'), indent=1)
f = lambda x: f'{x[0]:.3f} [{x[1]:.3f}, {x[2]:.3f}]'
g = lambda x: f'{x[0]:+.3f} [{x[1]:+.3f}, {x[2]:+.3f}]'
for name in out:
    print(name)
    for s in (TR + FIXED if name == 'all' else ['inside', 'emergency', 'joined']):
        print(f'   {s:16s}', ' | '.join(f(out[name][m][s]) + (f" ({out[name][m]['range'][s][0]:.3f}-{out[name][m]['range'][s][1]:.3f})" if s in TR and name == 'all' else '') for m in MOD + ['mean']))
    if name == 'all':
        for r in RIVALS: print(f'   inside-{r:16s}', ' | '.join(g(out[name][m]['inside minus'][r]) for m in MOD + ['mean']))
    print(f"   {'gain':16s}", ' | '.join(g(out[name][m]['gain']) for m in MOD + ['mean']))
    print('   45:', {m: M.verdict_all([x[:2] for x in out[name][m]['inside minus'].values()]) for m in MOD + ['mean']}, '46:', {m: M.verdict(*out[name][m]['gain'][:2]) for m in MOD + ['mean']})
