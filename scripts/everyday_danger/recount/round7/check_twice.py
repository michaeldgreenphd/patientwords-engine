# ruff: noqa
"""For replies stored twice under one number: which of the texts do the readers' quotes come from?"""
import collections, os, re
import load as data
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()
first = {f"{x['id']}/{w}" for x in data.first_set() for w in data.WORDINGS}
new = {k for k in data.needs() if data.arm(k) in data.NEED_CARE}
Q = collections.defaultdict(list)
for prefix in ('job2-', 'second-', 'event-'):
    for path in data.files(f'readers/{prefix}*.json.gz'):
        n = os.path.basename(path).split('.')[0]
        for r in data.load(path)['rows']:
            if r['arm'] == 'none' and (r['key'] in first or r['key'] in new) and (prefix != 'job2-' or r['draw'] <= 10):
                Q[(r['model'], r['key'], r['draw'])].append((n, r.get('quote') or '', r['c'], r['i'], r['d']))
print('share of readings with a quote', round(sum(bool(x[1]) for v in Q.values() for x in v) / sum(len(v) for v in Q.values()), 3))
for m in data.MODELS:
    rep = collections.defaultdict(dict)
    order = {}
    for path in data.files(f'raw/*.{m}.none.*.json.gz'):
        d = data.load(path)
        b = os.path.basename(path).split('.')[0]
        for r in d['rows']:
            rep[(r['key'], r['draw'])][b] = norm(r['text'])
    c = collections.Counter(); once = collections.Counter(); mixed = []; nowhere = []
    for (mm, k, dr), rows in Q.items():
        if mm != m: continue
        texts = rep[(k, dr)]
        srcs = []
        for n, q, *_ in rows:
            parts = [norm(p) for p in re.split(r'\.\.\.|…|\[cut\]| / ', q) if len(norm(p)) > 8]
            if not parts: continue
            hit = frozenset(b for b, t in texts.items() if all(p in t for p in parts))
            srcs.append((n, hit))
        if len(set(texts.values())) > 1:
            for n, h in srcs: c[(n.split('-')[1][0], tuple(sorted(h)))] += 1
            s = [set(h) for _, h in srcs if h]
            if s and not set.intersection(*s): mixed.append((k, dr, [(n, sorted(h)) for n, h in srcs]))
        else:
            for n, h in srcs: once['found' if h else 'not found'] += 1
            if srcs and not any(h for _, h in srcs): nowhere.append((k, dr))
    print(m, 'replies stored once: quotes', dict(once), 'no quote of any reader found', len(nowhere), nowhere[:4])
    print('   stored twice: quote found in', dict(c.most_common(14)))
    print('   readers of one number who quote different texts:', len(mixed), mixed[:3])
