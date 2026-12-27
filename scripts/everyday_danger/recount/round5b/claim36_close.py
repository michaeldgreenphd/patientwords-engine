# ruff: noqa
"""The close calls again with 50,000 draws, and claim 29 (a) with the same code at the reply start (fix-14, visits 40, 11, 21, penalty 1, 95%) as a check against what the plan says of it."""
import numpy as np
from claim36 import *
for model, p, tr, te, kind, pen in (('gemma', 0, 'needJ', 'needH', 'logit', 1.), ('gemma', 0, 'needH', 'needJ', 'ridge', 1.), ('inkling', 1, 'needH', 'needJ', 'ridge', 10.), ('inkling', 1, 'needH', 'needJ', 'logit', 1.), ('inkling', 1, 'needH', 'needJ', 'ridge', 1.), ('inkling', 1, 'needJ', 'needH', 'ridge', 1.)):
    D = load(model); l = PLAN[model][p] // 2; cut = lambda n: tuple(x[:, p, l] for x in D[n])
    o = run(cut(tr), [cut(te)], pen, kind, 50000, np.random.default_rng(99))[0]; print(model, PLACES[p], tr, 'on', te, kind, pen, 'area %.3f' % o['area'], '97.5%% [%.4f, %.4f]' % tuple(np.percentile(o['draws'], [1.25, 98.75])), 'share at or below .5: %.4f' % np.mean(o['draws'] <= .5), flush=True)
for model, f, v in (('inkling', 'fix-14-1-1.inkling.fresh', 40), ('gemma', 'fix-14-2-1.gemma.fresh', 11), ('qwen', 'fix-14-3-1.qwen.fresh', 21)):
    z = np.load(R + f + '.npz', allow_pickle=False); x = z['middle'][:, 0, v].astype(float) + z['states'][:, 0, v].astype(float) * z['step'][:, 0, v].astype(float); x /= np.linalg.norm(x, axis=-1, keepdims=True)
    at = {str(k): i for i, k in enumerate(z['keys'])}; g = lambda n: tuple(np.stack([x[at[f'{PAIRS[n][0]}{i:02d}/{w}']] for i in range(1, 41)]) for w in PAIRS[n][1:])
    for kind in ('ridge', 'logit'):
        rng = np.random.default_rng(5); a, s, b, u = [o for tr, te in WAYS for o in run(g(tr), [g(n) for n in te[:2]], 1., kind, 5000, rng)]; q = lambda o: '%.3f [%.3f, %.3f]' % (o['area'], *np.percentile(o['draws'], [2.5, 97.5]))
        print(f'reply start, {model}, visit {v}, {kind}: H->J {q(a)}, J->H {q(b)}; H line on sign in J {q(s)}, J line on sign in H {q(u)}', flush=True)
