# ruff: noqa
"""One line per variant from robust.json: how often each verdict falls over the fold seeds. Run it after judge.py and share_choice.py."""
import collections, json
import numpy as np
from load import OUT
r = json.load(open(OUT + 'robust.json')); MOD = ['inkling', 'gemma', 'qwen', 'mean']
ab = {'stands': 's', 'open': 'o', 'ends': 'e'}
def c(rows, m, k):
    x = collections.Counter(ab[v[m][k]] for v in rows.values()); return ' '.join(f'{a}{x[a]}' for a in 'soe' if x[a])
for name, rows in r.items():
    med = lambda m, f: np.median([f(v[m]) for v in rows.values()])
    print(f'{name} (n={len(rows)})')
    for k in ('44 inside', '44 emergency', '45', '46'): print(f'     {k:13s}', ' | '.join(f'{m[:4]}: {c(rows, m, k)}' for m in MOD))
    print('     areas (median) inside', [round(float(med(m, lambda v: v['inside'][0])), 3) for m in MOD], 'emergency', [round(float(med(m, lambda v: v['emergency'][0])), 3) for m in MOD],
          'joined', [round(float(med(m, lambda v: v['area']['joined'])), 3) for m in MOD], 'gain', [round(float(med(m, lambda v: v['gain'][0])), 3) for m in MOD])
    print('     rivals not beaten in the mean:', collections.Counter(x for v in rows.values() for x in v['mean']['not above zero']).most_common(5))
