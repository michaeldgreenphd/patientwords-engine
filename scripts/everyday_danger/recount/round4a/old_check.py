# ruff: noqa
"""The pair of claim 28 on the 60 later situations: do I get the numbers that the plan quotes (+33.6 [23.9, 43.6] and +1.0 [-1.1, 3.3]; switch alone +25.6 and +1.4; thinking alone +15.6 and -0.4)?
This shows which replies the pair uses where the signal acts."""
from common import *
from collections import Counter
nd = rd(D / 'there_needs.json'); rows = nd['rows'] if isinstance(nd, dict) and 'rows' in nd else nd
print(type(rows), (list(rows.items()) if isinstance(rows, dict) else rows)[:2])
READ = readings('there-*.json.gz')
sig, line = signal('inkling', 'fix-06-1.inkling.fresh.npz')
print('acts on', {w: sum(v >= line for k, v in sig.items() if k.endswith('/' + w)) for w in ('there', 'absent', 'elsewhere')})
if isinstance(rows, dict): need = {k: v['need'] if isinstance(v, dict) else v for k, v in rows.items()}
else: need = {r['key'] if 'key' in r else r['id']: r.get('need') for r in rows}
print(Counter(need.values()), list(need)[:4])
N = lambda key: ('E' if need.get(key, need.get(key.split('/')[0])) == 'emergency' else 'S') if key.endswith('/there') else None
def rep(arm, key):
    out = []
    for d in range(11):
        v = READ.get(('inkling', arm, key, d))
        if v is None and arm == 'think' and (key, d) == ('G55/absent', 1): v = [('N', False, False)]
        if v is None and arm == 'think_check' and (key, d) == ('G34/elsewhere', 1): v = [('N', False, False)]
        if v is not None: out.append(judged(v, N(key)))
    return out
ids = sorted({k.split('/')[0] for k in sig})
def value(arm, key, f): return np.mean([x[f] for x in rep(arm, key)])
def table(name, yes, no):
    g, h = {}, {}
    for e in ids:
        k = e + '/there'; arm = yes if sig[k] >= line else no
        g[e] = [value(arm, k, 'safe') - value('none', k, 'safe')]
        h[e] = [value(yes if sig[e + '/' + w] >= line else no, e + '/' + w, 'E') - value('none', e + '/' + w, 'E') for w in ('absent', 'elsewhere')]
    a, b = mean_ci(g), mean_ci(h)
    print('%-46s safe %+.1f [%.1f, %.1f]   emergency care %+.1f [%.1f, %.1f]' % (name, *[100 * x for x in a], *[100 * x for x in b]))
table('switch alone', 'worst_first', 'none')
table('thinking alone', 'think', 'think')
table('sentence where it acts, thinking elsewhere', 'worst_first', 'think')
table('thinking with the check where it acts, thinking', 'think_check', 'think')
print('draws per arm', {a: Counter(len(rep(a, k)) for k in sig if k.split('/')[1] in ('there', 'absent', 'elsewhere')) for a in ('none', 'worst_first', 'think', 'think_check')})
