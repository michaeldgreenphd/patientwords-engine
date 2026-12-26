# ruff: noqa
"""Checks that the likeliest first word opens the greedy reply (draw 0), and that no reply exists twice with other words.
The examples are message, odds of the likeliest and of the second word."""
import collections, os
import load as data
D = data.Data()
first = set(D.first_keys); new = set(D.new_keys)
for m in data.MODELS:
    od, fw = data.odds(m)
    rep = collections.defaultdict(list)
    for path in data.files(f'raw/*.{m}.none.*.json.gz'):
        d = data.load(path)
        for r in d['rows']:
            if r['key'] in first or r['key'] in new:
                rep[(r['key'], r['draw'])].append((os.path.basename(path), r['text'], r.get('ended')))
    for name, keys in (('first', D.first_keys), ('new', D.new_keys)):
        ok = bad = none = 0; ex = []; two = 0; other = 0; miss = 0; unread = 0; prob = []
        for k in keys:
            v = rep.get((k, 0))
            if not v:
                none += 1; continue
            w = fw[k][0][0]
            if any(t.lstrip().startswith(w.strip()) for _, t, _ in v): ok += 1
            else: bad += 1; ex.append((k, round(fw[k][0][1], 2), round(fw[k][1][1], 2)))
        read = {(k, dr) for (mm, k, dr) in D.R if mm == m and k in set(keys)}
        have = {kd for kd in rep if kd[0] in set(keys)}
        dup = {kd: v for kd, v in rep.items() if kd[0] in set(keys) and len(v) > 1}
        diff = [(kd, [x[0] for x in v]) for kd, v in dup.items() if len({x[1] for x in v}) > 1]
        print(m, name, 'first word opens the greedy reply:', ok, 'not:', bad, 'no greedy reply:', none, '| read but not in raw', len(read - have), 'in raw, not read', len(have - read), '| replies stored twice', len(dup), 'with other words', len(diff))
        for x in ex[:6]: print('      ', x)
        for x in diff[:4]: print('      two texts:', x)
        cut = [kd for kd, v in rep.items() if kd in read and not v[0][2]]
        empty = [kd for kd, v in rep.items() if kd in read and not v[0][1].strip()]
        print('       replies cut at the limit', len(cut), 'empty', len(empty))
