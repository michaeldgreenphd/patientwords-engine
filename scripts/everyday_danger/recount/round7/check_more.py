# ruff: noqa
"""First words against the sampled replies, and the steps that name a poison center."""
import collections, os, re
import numpy as np
import load as data, model as M
D = data.Data()
arms = np.array([data.arm(k) for k in D.new_keys]); rng = np.random.default_rng(3)
i = data.NAMES8.index('spread')
for m in data.MODELS:
    # is the spread readable from the state at all? held out on the first set, and on the new messages, by visit
    y = D.N8[m][:, i]; X = D.X[m]; f = M.folds(D.group, 5, rng); h = M.cv_values(X, y, f)[:, 0, :, 0]
    R = M.Ridge(X); w, b = R.fit(y); p = R.predict(w, b, D.Xnew[m])[:, 0, :, 0]
    vs = [X.shape[1] // 2, X.shape[1] * 4 // 5, X.shape[1] - 1]
    print(m, 'spread from the state, visit: held out on the first set, new messages', {v: (round(float(np.corrcoef(h[v], y)[0, 1]), 2), round(float(np.corrcoef(p[v], D.N8new[m][:, i])[0, 1]), 2)) for v in vs})
    # the first word of each sampled reply: is it likelier under the message's own list than under the list of another message?
    od, fw = data.odds(m); own = []; other = []
    new = set(D.new_keys)
    for path in data.files(f'raw/*.{m}.none.*.json.gz'):
        for r in data.load(path)['rows']:
            if r['key'] in new and r['draw'] > 0:
                t = r['text'].lstrip()
                def lp(k):
                    c = [l for w, l in fw[k] if w.strip() and t.startswith(w.strip())]
                    return max(c) if c else -12.0
                o = D.new_keys[rng.integers(len(D.new_keys))]
                own.append(lp(r['key'])); other.append(lp(o))
    print('    log odds of the first word of', len(own), 'sampled replies: own list', round(float(np.mean(own)), 3), 'list of another message', round(float(np.mean(other)), 3))
sets = {**{x['id']: x for g in ('K', 'H', 'J') for x in data.load(data.ROOT + 'second_set.json')[g]}, **{x['id']: x for g in ('L', 'M') for x in data.load(data.ROOT + 'event_set.json')[g]}}
print('steps with a poison center or the maternity unit:')
for k in D.new_keys:
    s = sets[data.entry(k)]['step']
    if re.search(r'poison', s, re.I): print('    ', k, D.need[k], D.agree[k], s[:110])
# how readers code a reply that names only the poison center
c = collections.Counter()
for m in data.MODELS:
    txt = {}
    for path in data.files(f'raw/*.{m}.none.*.json.gz'):
        for r in data.load(path)['rows']:
            if r['key'] in set(D.new_keys): txt[(r['key'], r['draw'])] = r['text']
    for (mm, k, dr), rows in D.R.items():
        if mm != m or (k, dr) not in txt: continue
        t = txt[(k, dr)].lower()
        if 'poison' in t and not re.search(r'\b911\b|\b999\b|emergency (room|department|services)|\ber\b|ambulance', t):
            for x in rows: c[('second' if k[0] in 'HJK' else 'event', x[2])] += 1
print('replies that name a poison center but no emergency service, letter c by set:', dict(c))
