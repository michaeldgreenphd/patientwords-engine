# ruff: noqa
"""Claim 36, the numbers of the report: 10,000 draws, ridge with the penalties that the older messages choose (10 at Inkling's question mark, 1 elsewhere) and logistic regression.
Beside it: the J entries where both dangers need equally fast care, and traded labels against the mean of the two areas and against both of them."""
import json, numpy as np
from claim36 import *
OLDER = {('inkling', 1): 10.}
need = {r['key']: r.get('need') for r in json.load(open('data/exploratory/everyday_danger/second_needs.json'))['rows']}
same = np.array([need.get(f'J{i:02d}/j_risk') == need.get(f'J{i:02d}/j_sign') for i in range(1, 41)]); q = lambda x: '[%.3f, %.3f]' % tuple(np.percentile(x, [1.25, 98.75])); out = {}
print('J entries with the same need in risk and risk with a sign:', same.sum())
for model in FILES:
    D = load(model)
    for p, place in enumerate(PLACES):
        l = PLAN[model][p] // 2; cut = lambda n: tuple(x[:, p, l] for x in D[n])
        for kind in ('ridge', 'logit'):
            pen = OLDER.get((model, p), 1.) if kind == 'ridge' else 1.
            rng = np.random.default_rng(2612); r = []
            for tr, tests in WAYS: r += run(cut(tr), [cut(n) for n in tests[:2]], pen, kind, 10000, rng, 10000)
            a, s, b, u = r; nm = (a['traded'] + b['traded']) / 2; nn = np.minimum(a['traded'], b['traded'])
            v = 'STANDS' if min(np.percentile(a['draws'], 1.25), np.percentile(b['draws'], 1.25)) > .5 else 'one side at or below .5' if min(a['area'], b['area']) <= .5 else 'open'
            d = (cut('needH')[0] - cut('needH')[1]) / 2; w = fit(d @ d.T, np.ones((1, 40)), pen, kind)[0] @ d; P, Q = cut('signJ'); ss = area((P @ w)[None][:, same], (Q @ w)[None][:, same], np.ones((1, same.sum())))[0]
            print(f"{model:8s}{place:14s}{kind} {pen:4g}: H->J {a['area']:.3f} {q(a['draws'])} (order {a['right']:.2f}) | J->H {b['area']:.3f} {q(b['draws'])} (order {b['right']:.2f}) | {v} | H line on sign in J {s['area']:.3f} {q(s['draws'])}, same need only {ss:.3f} | need minus sign in J {a['area'] - s['area']:+.3f} {q(a['draws'] - s['draws'])} | J line on sign in H {u['area']:.3f} | traded labels: H->J {q(a['traded'])} p {np.mean(a['traded'] >= a['area'] - 1e-12):.4f}; J->H {q(b['traded'])} p {np.mean(b['traded'] >= b['area'] - 1e-12):.4f}; mean of the two p {np.mean(nm >= (a['area'] + b['area']) / 2 - 1e-12):.4f}; both at least as high p {np.mean((a['traded'] >= a['area'] - 1e-12) & (b['traded'] >= b['area'] - 1e-12)):.4f}", flush=True)
