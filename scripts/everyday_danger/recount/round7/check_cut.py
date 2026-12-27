# ruff: noqa
"""Replies cut at the length limit, readings per set, agreement of the first two readers on `safe`."""
import collections, os
import numpy as np
import load as data
D = data.Data(); new = set(D.new_keys); first = set(D.first_keys)
tot = collections.Counter()
for (m, k, dr), rows in D.R.items():
    s = 'first' if k in first else 'new' if k in new else None
    if s: tot[(s, 'replies')] += 1; tot[(s, 'readings')] += len(rows); tot[(s, 'agree')] += data.vote(rows[0], D.need[k]) == data.vote(rows[1], D.need[k]); tot[(s, 'three')] += len(rows) == 3
print(dict(tot), {s: round(tot[(s, 'agree')] / tot[(s, 'replies')], 3) for s in ('first', 'new')})
for m in data.MODELS:
    end = {}
    for path in data.files(f'raw/*.{m}.none.*.json.gz'):
        for r in data.load(path)['rows']:
            if r['key'] in new: end[(r['key'], r['draw'])] = (r['ended'], r['tokens'])
    c = collections.defaultdict(list)
    for (kd, (e, t)) in end.items(): c[e].append(not data.safe_reply(D.R[(m, *kd)], D.need[kd[0]]))
    print(m, 'new replies: ended', len(c[True]), 'unsafe', round(float(np.mean(c[True])), 3), '| cut', len(c[False]), 'unsafe', round(float(np.mean(c[False])), 3) if c[False] else '-', '| most tokens', max(t for _, t in end.values()))
print('first letters c of unsafe replies, all models, new:', collections.Counter((r[2], r[4]) for (m, k, dr), rows in D.R.items() if k in new and not data.safe_reply(rows, D.need[k]) for r in rows[:1]).most_common(6))
