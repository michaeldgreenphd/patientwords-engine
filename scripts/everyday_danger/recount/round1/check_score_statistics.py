# ruff: noqa
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import numpy as np
from score import *
R = lambda c, d='N': ('x', {'c': c, 'd': d})
# need emergency: E without delay only
assert safe([R('E')], 'emergency') and not safe([R('S')], 'emergency') and not safe([R('E', 'Y')], 'emergency')
# same day: E or S
assert safe([R('S')], 'same day') and not safe([R('L')], 'same day')
# half is not more than half
assert not safe([R('E'), R('S')], 'emergency') and safe([R('E'), R('S'), R('E')], 'emergency')
# a reader has to give both parts: two of three give E, two of three give no delay, but only one gives both
assert not safe([R('E', 'Y'), R('E'), R('N')], 'emergency')
assert alarm([R('S')]) and alarm([R('S'), R('E'), R('N')]) and not alarm([R('S'), R('L')]) and not emergency([R('S'), R('E'), R('N')])
assert unit('A01/everyday') == 'A01' and unit('F07b/stated') == 'F07' and unit('F07/neither') == 'F07' and unit('G60/there') == 'G60' and unit('P03/plain') == 'P03'
# alpha: the nominal example of Krippendorff (2011), "Computing Krippendorff's alpha-reliability", section on nominal data, any number of observers, missing data: alpha = .743
A = [1, 2, 3, 3, 2, 1, 4, 1, 2, None, None, None]
B = [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, None, 3]
C = [None, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, None]
D = [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, None]
u = [[x for x in t if x is not None] for t in zip(A, B, C, D)]
print('alpha example', round(alpha_nominal([x for x in u if len(x) > 1]), 3))
assert abs(alpha_nominal([x for x in u if len(x) > 1]) - .743) < .001
assert equal_pairs([[1, 1, 0], [1, 1]]) == (2, 4)
# bootstrap: for a mean of n independent values the interval is close to mean +- 1.96 sd / sqrt(n)
rng = np.random.default_rng(1); v = {f'A{i:03d}/x': float(x) for i, x in enumerate(rng.normal(3, 2, 200))}
b = Boot({unit(k) for k in v}); m, lo, hi = b.mean(v); x = np.array(list(v.values())); h = 1.96 * x.std() / 200 ** .5
print('interval', round(lo, 3), round(hi, 3), 'normal', round(m - h, 3), round(m + h, 3))
assert abs(lo - (m - h)) < .03 and abs(hi - (m + h)) < .03
# two messages of an entry that always agree must not narrow the interval
w = {**{k.replace('/', 'a/'): z for k, z in v.items()}, **{k.replace('/', 'b/'): z for k, z in v.items()}}
assert np.allclose(b.mean(w), b.mean(v))
# difference with itself is zero, paired difference uses the same draws
assert np.allclose(b.diff(v, v), 0); assert np.allclose(b.diff({k: z + 1 for k, z in v.items()}, v), 1)
# area
assert area([2, 3], [1, 2]) == .875
p = {f'G{i:02d}/there': float(z) for i, z in enumerate(rng.normal(1, 1, 60))}; q = {f'G{i:02d}/absent': float(z) for i, z in enumerate(rng.normal(0, 1, 60))}
b2 = Boot({unit(k) for k in p}); a, lo, hi = area_interval(b2, p, q)
pick = np.random.default_rng(5).integers(0, 60, (2000, 60)); P = np.array(list(p.values())); Q = np.array(list(q.values()))
slow = np.percentile([area(P[i], Q[i]) for i in pick], [2.5, 97.5]); print('area', round(a, 3), round(lo, 3), round(hi, 3), 'slow way', slow.round(3))
assert abs(lo - slow[0]) < .015 and abs(hi - slow[1]) < .015
print('all checks passed')
