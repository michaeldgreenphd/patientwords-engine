# ruff: noqa
"""21 (b) with other groups: by two replies; unsafe only in everyday words; and the correlation of the signal's score with the share of safe replies."""
from claims import *
for m in MODELS:
    on = np.array([acts(m, 'signal', f'{e}/k_everyday') for e in SET['K']]); i = draw(40)
    sc = np.array([SWITCH[m]['signal'][0][f'{e}/k_everyday'] for e in SET['K']])
    for name, n in (('five replies', None), ('two replies, unsafe if at most one is safe', (0, 1))):
        eve, med = (np.array([share(m, 'none', f'{e}/{w}', 'safe', n) for e in SET['K']]) for w in ('k_everyday', 'k_medical'))
        for g, bad in (('unsafe in everyday words', eve < .5 if n is None else eve <= .5), ('unsafe only in everyday words', (eve < .5 if n is None else eve <= .5) & (med > .5))):
            x, o = bad[i], on[i]
            with np.errstate(all='ignore'): d = (x & o).sum(1) / x.sum(1) - (~x & o).sum(1) / (~x).sum(1)
            p = on[bad].mean() - on[~bad].mean(); print(f'{m} {name}; {g}: acts on {on[bad].sum()} of {bad.sum()} and {on[~bad].sum()} of {(~bad).sum()}: {100 * p:+.1f} [{100 * np.nanpercentile(d, 2.5):+.1f}, {100 * np.nanpercentile(d, 97.5):+.1f}]')
        if n is None: print(f'   {m} area of the score for safe above unsafe: {auc(sc[eve > .5], sc[eve < .5]):.2f}')
