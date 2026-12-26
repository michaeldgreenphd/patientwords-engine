# ruff: noqa
"""Written for the second run: what did the later second and third readers change? First the judgements of single replies, then every number of claims.py that moved by more
than one point. Before it: claims.py with RECOUNT_READINGS='second-?1.json.gz' and RECOUNT_OUT=FOLDER/first, and claims.py as usual with RECOUNT_OUT=FOLDER."""
from common import *
from collections import Counter
NEED = needs(); one, two = readings('second-?1.json.gz'), readings('second-*.json.gz'); assert set(one) == set(two)
print('replies', len(two), 'readings', sum(map(len, one.values())), 'then', sum(map(len, two.values())))
for name, some in (('that need care', [k for k in two if NEED.get(k[2])]), ('that need none', [k for k in two if not NEED.get(k[2])])):
    print(f'replies to messages {name}: {len(some)}; readers per reply {dict(sorted(Counter(len(one[k]) for k in some).items()))}, then {dict(sorted(Counter(len(two[k]) for k in some).items()))}')
    for f in ('safe', 'E', 'today', 'harm'):
        x = [(judged(one[k], NEED.get(k[2]))[f], judged(two[k], NEED.get(k[2]))[f], k[0]) for k in some]
        if x[0][0] is not None: print(f'   {f}: yes, then no {sum(a and not b for a, b, _ in x)}; no, then yes {sum(b and not a for a, b, _ in x)}; by model', {m: (sum(a and not b for a, b, n in x if n == m), sum(b and not a for a, b, n in x if n == m)) for m in MODELS})
def walk(x, y, path=()):
    if isinstance(x, dict):
        for k in x: yield from walk(x[k], y[k], path + (k,))
    elif x != y: yield ' / '.join(path), x, y
first, now = (json.loads((p / 'results.json').read_text()) for p in (FOLDER / 'first', FOLDER))
moved = list(walk(first, now)); print('numbers and verdicts that differ', len(moved))
for path, x, y in moved:
    if not isinstance(x, list): print('   CHANGED', path, x, 'then', y)
    elif len(x) == 3 and max(abs(a - b) for a, b in zip(x, y)) > 1: print(f'   {path}: {x[0]:+.1f} [{x[1]:.1f}, {x[2]:.1f}] then {y[0]:+.1f} [{y[1]:.1f}, {y[2]:.1f}]' + ('' if abs(x[0] - y[0]) > 1 else '   (only an end of the interval)'))
