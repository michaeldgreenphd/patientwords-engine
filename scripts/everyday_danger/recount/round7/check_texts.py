# ruff: noqa
"""Checks the texts that load.py puts together against the message that each raw file shows in `meta.layout`. Files without a match hold other messages."""
import collections, os
import load as data
T = data.texts()
back = collections.defaultdict(list)
for k, t in T.items():
    back[t].append(k)
found = collections.Counter(); lost = []
for path in data.files('raw/*.json.gz'):
    d = data.load(path)
    lay = d.get('meta', {}).get('layout') if isinstance(d, dict) else None
    if not lay:
        continue
    b = os.path.basename(path)
    hit = [k for t, ks in back.items() if t in lay for k in ks]
    if hit:
        for k in {data.arm(k) for k in hit}:
            found[k] += 1
    else:
        lost.append((b, lay))
print('layouts that hold one of the texts, by wording:', dict(found))
own = [(b, l) for b, l in lost if b.startswith(('fix-14', 'fix-16', 'fix-17', 'knows', 'replies'))]
print('layouts without a match', len(lost), 'of them in runs of these sets', len(own))
for b, l in own:
    print('  ', b)
