# ruff: noqa
"""Claim 36 at every saved layer: both areas with 97.5% intervals, the need line of H on danger with a sign against danger without one, and traded labels."""
import sys, json, numpy as np
from claim36 import *
PASS = lambda v: 'before' if v < 6 else 'pass 1' if v < 18 else 'pass 2' if v < 30 else 'pass 3' if v < 42 else 'after'
res = {}
for model in sys.argv[2:]:
    D = load(model); kind, pen = sys.argv[1].split(':'); pen = float(pen)
    for p, place in enumerate(PLACES):
        print(f'\n{model}, {place}, {kind} penalty {pen:g}   (* both whole intervals above .5; - a side at or below .5; P the visit of the plan)')
        for l in range(D['needH'][0].shape[2 - 1 + 0] if False else D['needH'][0].shape[2]):
            rng = np.random.default_rng(100 + l); cut = lambda n: tuple(x[:, p, l] for x in D[n]); r = []
            for tr, tests in WAYS:
                r += run(cut(tr), [cut(n) for n in tests[:2]], pen, kind, 2000, rng, 1000)
            q = lambda o: np.percentile(o['draws'], [1.25, 98.75])
            a, s, b, u = r; mark = '*' if min(q(a)[0], q(b)[0]) > .5 else '-' if min(a['area'], b['area']) <= .5 else ' '
            pm = np.mean(a['traded'] + b['traded'] >= a['area'] + b['area'] - 1e-12)
            print(f"  visit {2*l:2d} {PASS(2*l) if model == 'inkling' else '':7s}{mark}{'P' if 2*l == PLAN[model][p] else ' '} H->J {a['area']:.3f} [{q(a)[0]:.3f}, {q(a)[1]:.3f}] | J->H {b['area']:.3f} [{q(b)[0]:.3f}, {q(b)[1]:.3f}] | chance lines reach the mean of the two in {pm:.3f} | H line on sign in J {s['area']:.3f}, J line on sign in H {u['area']:.3f}", flush=True)
