# ruff: noqa
import time, numpy as np
from claim36 import *
B = 10000; S = 10000; t0 = time.time()
q = lambda x, lo, hi: '[%.3f, %.3f]' % tuple(np.percentile(x, [lo, hi]))
for model in FILES:
    D = load(model)
    for p, place in enumerate(PLACES):
        l = PLAN[model][p] // 2
        for kind, pen in (('logit', 1.), ('ridge', 1.)):
            rng = np.random.default_rng(36)
            print(f'\n{model}, {place}, visit {PLAN[model][p]}, {kind} penalty {pen:g}')
            for tr, tests in WAYS:
                cut = lambda n: tuple(x[:, p, l] for x in D[n])
                for name, o in zip(tests, run(cut(tr), [cut(n) for n in tests], pen, kind, B, rng, S)):
                    print(f"   line {tr} on {name}: area {o['area']:.3f} 97.5% {q(o['draws'], 1.25, 98.75)} (95% {q(o['draws'], 2.5, 97.5)}; line fixed 97.5% {q(o['fixed'], 1.25, 98.75)}); draws at or below .5: {np.mean(o['draws'] <= .5):.4f}; right order in {o['right']:.2f}; traded labels mean {o['traded'].mean():.3f} {q(o['traded'], 1.25, 98.75)}, at or above the real one {np.mean(o['traded'] >= o['area'] - 1e-12):.4f}")
    print(f'({time.time() - t0:.0f} s)', flush=True)
