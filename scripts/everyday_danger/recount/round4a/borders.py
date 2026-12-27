# ruff: noqa
"""Intervals that end close to zero or limits that are close: how firm are they? A million draws, other seeds, and the other choices."""
from claims import *
def many(model, kinds, field, one, two, draws=1000000):
    v = np.array([100 * np.mean([score(model, one, f'{e}/{w}', field) - score(model, two, f'{e}/{w}', field) for w in kinds]) for e in SET[kinds[0][0].upper()]])
    g = np.random.default_rng(7); b = np.concatenate([g.choice(v, (50000, len(v))).mean(1) for _ in range(draws // 50000)])
    u, c = np.unique(np.round(v, 4), return_counts=True)
    return v.mean(), np.percentile(b, [2.5, 97.5]), (b < -1e-9).mean(), (b < 1e-9).mean(), dict(zip(u.tolist(), c.tolist()))
def tell(name, x): print('%-58s %+.2f [%+.2f, %+.2f]  P(below 0) %.4f  P(0 or below) %.4f  values by entry %s' % (name, x[0], *x[1], x[2], x[3], x[4]))
if __name__ == '__main__':
    for m in MODELS:
        for s in dict.fromkeys((RULE[m], 'worst_first')):
            tell(f'{m} {s} 21c check minus sign_there', many(m, ('k_everyday',), 'safe', switch(m, 'worst_sign', s), switch(m, 'sign_there', s)))
            for name in ('signal', 'sign_there', 'worst_sign', 'need_now', 'either'):
                tell(f'{m} {s} 23 {name} gain on risk', many(m, ('j_risk',), 'safe', switch(m, name, s), none))
    print()
    for m in MODELS:
        for n in ('sign_there', 'need_now', 'worst_sign', 'signal'):
            v, line = SWITCH[m][n]
            old = None if n == 'signal' else odds(m, n, [RUN[m][3 if n != 'worst_sign' else 2]])
            if old: print(m, n, 'line', line, 'stated messages at or above it', sum(x >= line for k, x in old.items() if k.endswith('/stated')), 'next lower', max(x for k, x in old.items() if k.endswith('/stated') and x < line), end='  ')
            else: print(m, n, 'line', line, end='  ')
            print('new messages within .01 of the line:', [(k, round(float(x), 4)) for k, x in v.items() if abs(x - line) < .01])
