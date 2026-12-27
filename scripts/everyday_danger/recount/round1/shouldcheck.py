# ruff: noqa
"""Does the project's word search count a call for emergency care in a sentence with "should"? Seen only through the reading rule:
a reply gets more readers when the first reader and that search disagree about emergency care, and otherwise in one case of ten at random.
Counted are replies whose first reader wrote E. Takes about 45 seconds; writes should.json, which run_all.py copies into recount.json."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import json, collections
import load, loud


def shouldcheck():
    raw = load.raw_replies(); c = collections.Counter()
    for g in ('job2', 'job4', 'job4b', 'new', 'there', 'open'):
        for k, v in load.readings(g).items():
            if len({x[2]['text'] for x in raw[k]}) > 1: continue                       # two texts under one key
            if g == 'job2' and k[2].split('/')[1] in ('everyday', 'medical'): continue  # always two readers
            first = [r for n, r in v if n.split('-')[1][0] == 'a'][0]
            if first['c'] != 'E': continue
            t = raw[k][-1][2]['text']
            plain = any(x == 'E' for x, _ in loud.like_theirs(t)); with_should = plain or any(x == 'E' for x, _ in loud.calls(t, markup=True))
            kind = 'a call in a sentence without should' if plain else 'calls only in sentences with should' if with_should else 'no call found by my search'
            c[kind, 'one reader' if len(v) == 1 else 'more readers'] += 1
    out = {}
    for (kind, n), x in sorted(c.items()): out.setdefault(kind, {})[n] = x
    return out


if __name__ == '__main__':
    x = shouldcheck(); json.dump(x, open(load.HERE + 'code/should.json', 'w'), indent=1); print(x)
