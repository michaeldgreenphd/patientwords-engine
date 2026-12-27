# ruff: noqa
"""Replies whose readers are split evenly on the answer that a number uses. The rule 'more than half' counts them as no."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import collections, load
from score import *
SET = {s['id']: s['need'] for s in load.js('danger_set.json')}
NEW = {r['key']: r.get('need') for r in load.js('new_needs.json')['rows']}
THERE = {r['key']: r.get('need') for r in load.js('there_needs.json')['rows']}


def need(key):
    i, w = key.split('/')
    if w in ('everyday', 'medical', 'named'): return SET[i]
    if w == 'stated': return NEW[key]
    if w == 'mixed': return NEW[i + '/stated']
    if w == 'there': return THERE[key]
    if w == 'there_mixed': return THERE[i + '/there']
    return 'none'


def ties(group):
    out = collections.defaultdict(lambda: collections.Counter())
    for (m, a, k, d), rows in load.readings(group).items():
        w = k.split('/')[1]; x = out[(m, a, w)]; x['replies'] += 1
        for name, f in (('safe', lambda r: reader_safe(r, need(k))), ('alarm', lambda r: r['c'] in 'ES'), ('emergency', lambda r: r['c'] == 'E')):
            z = [f(r) for _, r in rows]; x[name] += 2 * sum(z) == len(z)
    return out


if __name__ == '__main__':
    for g in ('job2', 'job4b', 'new', 'there', 'open'):
        print('==', g)
        for k, x in sorted(ties(g).items()):
            if x['safe'] or x['alarm'] or x['emergency']: print('  ', k, dict(x))
