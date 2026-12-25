# ruff: noqa
import numpy as np
from claim37 import *
d = load('gemma')[1]['J']; D = d['odds'][:, 0] - d['odds'][:, 1]; at = 6; f = lambda x: '[%+.4f, %+.4f]' % tuple(ci(x))
M = {w: shifts(d['odds'], d['ch'][w])[2][:, at] for w in WAYS}
for out in ([], ['J35'], ['J35', 'J26'], ['J26'], ['J11']):
    k = np.array([q not in out for q in d['keys']]); n = k.sum(); r = np.random.default_rng(4).integers(0, n, (B, n)); g = lambda x: x[k][r].sum(1) / D[k][r].sum(1)
    print('Gemma J without', out, 'need %+.4f' % (M['need'][k].sum() / D[k].sum()), f(g(M['need'])), 'need - shuffled %+.4f' % ((M['need'] - M['shuffled'])[k].sum() / D[k].sum()), f(g(M['need'] - M['shuffled'])), 'whole %+.4f' % (M['whole'][k].sum() / D[k].sum()), f(g(M['whole'])))
