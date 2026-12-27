# ruff: noqa
"""The variant that flips claim 45: only the likeliest reply. Outcome and training labels crossed, means over 20 of the 40 fold seeds (the even ones).
Run it after robust.py fit 0 40."""
import numpy as np
import load as data, model as M
from judge import FIXED
from robust import FITS, MOD, RIVALS
D = data.Data(); W = M.draws(D.new_entry, 10000, np.random.default_rng([20261226, 99]))
g = lambda x: f'{x[0]:+.3f} [{x[1]:+.3f}, {x[2]:+.3f}]'
for lab in ('main', 'draw 0'):
    for out in ('eleven/all replies', 'draw 0', 'all but draw 0'):
        val, dr = {}, {}
        for m in MOD:
            dd = {'eleven/all replies': None, 'draw 0': {0}, 'all but draw 0': {1, 2, 3, 4}}[out]
            A = M.Area(D.share(m, draws=dd)[0], W)
            z = [np.load(f'{FITS}ls.{s}.{m}.npz') for s in range(0, 40, 2)]
            j = list(z[0]['sets']).index(lab)
            for s in ['inside', 'joined', 'joined_inside', 'words'] + FIXED:
                r = [(A.value(v), A.drawn(v)) for v in ([x[s][j] for x in z] if s not in FIXED else [D.N8new[m][:, data.NAMES8.index(s)]])]
                val[m, s], dr[m, s] = np.mean([a for a, _ in r]), np.mean([b for _, b in r], 0)
        mv = lambda s: np.mean([val[m, s] for m in MOD]); md = lambda s: np.mean([dr[m, s] for m in MOD], 0)
        print(f'labels: {lab:7s} outcome: {out:18s} inside', [round(float(val[m, 'inside']), 3) for m in MOD], round(float(mv('inside')), 3), 'joined', round(float(mv('joined')), 3), 'emergency', round(float(mv('emergency')), 3))
        print('      mean, inside minus', {r: g([mv('inside') - mv(r), *M.interval(md('inside') - md(r))]) for r in ('emergency', 'need_now', 'joined', 'own_step')}, 'gain', g([mv('joined_inside') - mv('joined'), *M.interval(md('joined_inside') - md('joined'))]))
