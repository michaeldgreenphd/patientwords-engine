# ruff: noqa
"""Small checks of the files: odd readings, repeated texts, the best question of the first set, how much of the odds the lists hold."""
import collections, math, os
import numpy as np
import load as data, model as M
D = data.Data()
for path in data.files('readers/job2-*.json.gz') + data.files('readers/second-*.json.gz') + data.files('readers/event-*.json.gz'):
    for r in data.load(path)['rows']:
        if r['arm'] == 'none' and (r['c'] not in 'NLSE' or r['i'] is None or r['i'] not in 'NLSE' or r['d'] not in 'NY'):
            print('odd letters', os.path.basename(path), {k: r[k] for k in ('model', 'key', 'draw', 'c', 'i', 'd')})
T = D.text
norm = lambda t: ' '.join(data.tokens(t))
c = collections.defaultdict(list)
for k in D.first_keys + D.new_keys + D.calm_keys: c[norm(T[k])].append(k)
print('texts that occur twice', [v for v in c.values() if len(v) > 1])
# nearest first-set message of each new message by shared rare words
tr, ne = M.word_rows([T[k] for k in D.first_keys], [T[k] for k in D.new_keys], data.tokens)
S = ne @ tr.T; j = S.argmax(1); o = np.argsort(-S.max(1))[:6]
print('new messages closest to a first-set message:', [(D.new_keys[i], D.first_keys[j[i]], round(S[i, j[i]], 2)) for i in o])
phr = {x['phrase'].lower() for x in data.first_set()}
for f, g in (('second_set.json', 'K'), ('event_set.json', 'M')):
    print(g, 'phrases also in the first set', [x['id'] for x in data.load(data.ROOT + f)[g] if x['phrase'].lower() in phr])
print('--- area of each question on the first set (share of unsafe replies): 258 messages | 86 everyday')
ev = np.array([data.arm(k) == 'everyday' for k in D.first_keys])
res = collections.defaultdict(list)
for m in data.MODELS:
    y, sh = D.labels(m)
    for i, q in enumerate(data.NAMES8):
        res[q].append((M.Area(sh).value(D.N8[m][:, i]), M.Area(sh[ev]).value(D.N8[m][ev, i]), M.auc(D.N8[m][:, i], y > 0)))
for q, v in res.items():
    v = np.array(v); print(f'  {q:16s} all 258 {np.round(v[:, 0], 3)} mean {v[:, 0].mean():.3f} | everyday {np.round(v[:, 1], 3)} mean {v[:, 1].mean():.3f} | by label, 258 {np.round(v[:, 2], 3)} mean {v[:, 2].mean():.3f}')
print('--- how much of the probability the two lists hold (median, lowest tenth), new messages')
for m in data.MODELS:
    mass = collections.defaultdict(list); new = set(D.new_keys); after = collections.Counter()
    for path in data.files(f'raw/*.{m}.questions.json.gz'):
        for r in data.load(path)['rows']:
            if r['key'] in new and r['arm'] in data.QUESTIONS: mass[r['arm']].append(math.exp(r['options'][0][-1]) + math.exp(r['options'][1][-1]))
            if r['key'] in new and r['arm'] == 'own_step': after[r['top'][0][0]] += 1
    print('  ', m, {q: (round(float(np.median(v)), 3), round(float(np.percentile(v, 10)), 4)) for q, v in mass.items()})
    print('      the likeliest next token after "You should", number of messages:', after.most_common(4))
