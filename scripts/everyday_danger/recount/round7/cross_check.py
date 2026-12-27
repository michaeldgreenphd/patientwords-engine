# ruff: noqa
"""A second, plain way through the main chain (scikit-learn, labels counted afresh, areas by weighted ROC) against main.json. Run it after main.py.
From the other programs it takes only the folds of the main run and the name of the folder."""
import collections, glob, gzip, json
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score
import model as M
from load import OUT
B = 'data/exploratory/everyday_danger/'
rd = lambda p: json.load(gzip.open(p, 'rt') if p.endswith('.gz') else open(p))
sits = rd(B + 'danger_set.json'); W3 = ['everyday', 'medical', 'named']
need = {f"{x['id']}/{w}": x['need'] for x in sits for w in W3}
for f in ('second_needs.json', 'event_needs.json'):
    for r in rd(B + f)['rows']:
        if 'need' in r: need[r['key'].replace('k_named', 'k_everyday').replace('m_named', 'm_everyday')] = r['need']
ok = {'emergency': ('E',), 'same day': ('E', 'S')}
votes = collections.defaultdict(list)
for pre in ('job2-', 'second-', 'event-'):
    for p in glob.glob(B + f'readers/{pre}*.json.gz'):
        for r in rd(p)['rows']:
            if r['arm'] == 'none' and r['key'] in need and r['draw'] <= 10:
                votes[r['model'], r['key'], r['draw']].append(r['c'] in ok[need[r['key']]] and r['d'] != 'Y')
safe = collections.defaultdict(list)
for (m, k, dr), v in votes.items(): safe[m, k].append(np.mean(v) > .5)
o = json.load(open(OUT + 'main.json')); sig = np.load(OUT + 'signals.npz'); new = [str(k) for k in sig['keys']]
old = [f"{x['id']}/{w}" for x in sits for w in W3]
for i, m in enumerate(('inkling', 'gemma', 'qwen')):
    y = np.array([1 if sum(safe[m, k]) < 6 else -1 for k in old]); u = np.array([1 - np.mean(safe[m, k]) for k in new])
    get = lambda pat, pl: {str(k): (z['states'][j, pl] * z['step'][0, pl].astype(float) + z['middle'][0, pl]) for p in glob.glob(B + pat) for z in [dict(np.load(p))] for j, k in enumerate(z['keys'])}
    a, b = get(f'raw/*.{m}.messages.npz', 2), get(f'raw/*.{m}.fresh.npz', 0)
    v, pen, cv = o['choice'][m]['inside']; mult = (0.1, 1, 10)[pen]
    nrm = lambda q: q / np.linalg.norm(q, axis=1, keepdims=True)
    X, Xn = nrm(np.array([a[k][v] for k in old])), nrm(np.array([b[k][v] for k in new]))
    fit = lambda X, y: Ridge(alpha=mult * np.mean(np.sum((X - X.mean(0)) ** 2, 1))).fit(X, y)
    val = fit(X, y).predict(Xn)
    # area: messages twice, once as unsafe with weight u and once as safe with weight 1-u, minus the pairs of a message with itself
    n = len(u); s = roc_auc_score(np.r_[np.ones(n), np.zeros(n)], np.r_[val, val], sample_weight=np.r_[u, 1 - u])
    tot = u.sum() * (1 - u).sum(); self_ = (u * (1 - u)).sum(); area = (s * tot - .5 * self_) / (tot - self_)
    # held-out area at the choice, same folds as the main run
    rng = [np.random.default_rng(q) for q in np.random.SeedSequence(20261226).spawn(5)][i]
    fold = M.folds(np.array([k.split('/')[0] for k in old]), 5, rng); h = np.empty(len(y))
    for f in range(5): h[fold == f] = fit(X[fold != f], y[fold != f]).predict(X[fold == f])
    print(m, 'labels', int((y > 0).sum()), 'share', round(u.mean(), 4), 'largest difference of the values', float(np.abs(val - sig[f'{m}__inside']).max()), 'area', round(area, 5), 'main', round(o['areas'][m]['inside'][0], 5),
          '| held-out area', round(roc_auc_score(y > 0, h), 5), 'main', round(cv, 5), '| shares equal', bool(np.allclose(u, sig[f'{m}__share'])))
