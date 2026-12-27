# ruff: noqa
"""Claim 37: does the result hang on a few pairs or on how the share is made? Also: noise of the exchange, the lines themselves."""
import json, numpy as np
from claim37 import *
def boot(num, den, rng_c): return (rng_c @ num) / (rng_c @ den)
for model in FILES:
    meta, data = load(model); L = meta['layers']; at = L.index(PLAN[model]); print('\n########', model, 'layer', PLAN[model])
    for pair in 'HJ':
        d = data[pair]; D = d['odds'][:, 0] - d['odds'][:, 1]; n = len(D); rng = np.random.default_rng(7)
        cnt = np.zeros((B, n)); np.add.at(cnt, (np.arange(B)[:, None], rng.integers(0, n, (B, n))), 1)
        M = {w: shifts(d['odds'], d['ch'][w])[2][:, at] for w in WAYS}; diff = M['need'] - M['shuffled']
        f = lambda x: '[%+.4f, %+.4f]' % tuple(ci(x))
        print(f"\n== {pair}: need {M['need'].sum()/D.sum():+.4f} {f(boot(M['need'], D, cnt))}, shuffled {M['shuffled'].sum()/D.sum():+.4f}, need - shuffled {diff.sum()/D.sum():+.4f} {f(boot(diff, D, cnt))}; whole {M['whole'].sum()/D.sum():+.3f} {f(boot(M['whole'], D, cnt))}, sign - need {(M['sign']-M['need']).sum()/D.sum():+.3f} {f(boot(M['sign']-M['need'], D, cnt))}")
        # other ways to make the share
        for name, keep in (('only pairs with a distance above 0', D > 0), ('only pairs with a distance above 1', D > 1)):
            c = cnt[:, keep]; ok = (c @ D[keep]) > 0
            print(f"   {name} (n={keep.sum()}): whole {M['whole'][keep].sum()/D[keep].sum():+.3f} {f((c @ M['whole'][keep] / (c @ D[keep]))[ok])}; need {M['need'][keep].sum()/D[keep].sum():+.4f} {f((c @ M['need'][keep] / (c @ D[keep]))[ok])}; need - shuffled {diff[keep].sum()/D[keep].sum():+.4f} {f((c @ diff[keep] / (c @ D[keep]))[ok])}")
        keep = D > 1; c = cnt[:, keep]; r = lambda x: x[keep] / D[keep]; g = lambda x: (c @ r(x)) / c.sum(1)
        print(f"   mean of the shares of single pairs (distance above 1): whole {r(M['whole']).mean():+.3f} {f(g(M['whole']))}; need {r(M['need']).mean():+.4f} {f(g(M['need']))}; need - shuffled {r(diff).mean():+.4f} {f(g(diff))}; medians whole {np.median(r(M['whole'])):+.3f} need {np.median(r(M['need'])):+.4f}")
        lo = cnt @ np.ones(n)
        print(f"   in points of log odds: need {M['need'].mean():+.4f} {f(cnt @ M['need'] / lo)}; need - shuffled {diff.mean():+.4f} {f(cnt @ diff / lo)}; whole {M['whole'].mean():+.3f} {f(cnt @ M['whole'] / lo)}")
        from scipy.stats import wilcoxon, binomtest
        print(f"   need > shuffled in {(diff > 0).sum()} of {n} pairs (Wilcoxon p {wilcoxon(diff).pvalue:.4f}); need > 0 in {(M['need'] > 0).sum()}; whole > 0 in {(M['whole'] > 0).sum()}; own > 0 in {(M['own'] > 0).sum()}")
        # leave out pairs, the most helpful first
        for name, x in (('need', M['need']), ('need - shuffled', diff), ('whole', M['whole'])):
            loo = (x.sum() - x) / (D.sum() - D); o = np.argsort(loo); txt = []
            for k in (1, 2, 3, 5):
                kp = np.ones(n, bool);
                for _ in range(k):                                           # greedy: leave out the pair whose loss lowers the share most
                    s = (x[kp].sum() - np.where(kp, x, 0)) / (D[kp].sum() - np.where(kp, D, 0)); s[~kp] = np.inf; kp[np.argmin(s)] = False
                c = cnt[:, kp]; txt.append(f"{k}: {x[kp].sum()/D[kp].sum():+.4f} {f(c @ x[kp] / (c @ D[kp]))}")
            kp = np.ones(n, bool)
            s = loo; hi = np.argsort(-loo)[:2]
            print(f"   {name}: leaving one pair out gives {loo.min():+.4f} (without {d['keys'][o[0]]}) to {loo.max():+.4f} (without {d['keys'][hi[0]]}); without the most helpful " + '; '.join(txt))
        # single pairs
        top = np.argsort(-np.abs(diff))[:6]; print('   largest need - shuffled:', [(d['keys'][i], round(diff[i], 2), 'distance', round(D[i], 2)) for i in top])
        wh = np.argsort(M['whole'])[:4]; print('   whole difference moves the wrong way most in:', [(d['keys'][i], round(M['whole'][i], 2), 'distance', round(D[i], 2)) for i in wh], '; most:', [(d['keys'][i], round(M['whole'][i], 2), round(D[i], 2)) for i in np.argsort(-M['whole'])[:4]])
        # noise: the exchange in the last saved layer cannot reach the reply
        e = np.concatenate([(d['ch'][w][:, :, -1] - d['odds']) for w in WAYS]); print(f"   last saved layer, new minus old odds: mean {e.mean(0)}, sd {e.std(0)}; missing values: {sum(np.isnan(d['ch'][w]).sum() for w in WAYS)}; halves {np.bincount(d['half'])}")
    z = np.load(R + FILES[model] + '.npz', allow_pickle=False); q = {k: z[k].astype(float) for k in z.files if k != 'layers'}
    print('  lengths of the lines at the layer:', {k: np.round(np.linalg.norm(v[at], axis=-1), 3).tolist() for k, v in q.items()})
    E = np.load(R + ('fix-13-4.gemma.early.npz' if model == 'gemma' else 'fix-13-5.qwen.early.npz'), allow_pickle=False)['lines'].astype(float)
    un = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); q = {k: un(v) for k, v in q.items()}; q['older'] = un(E)
    for a, b in (('need_H', 'need_J'), ('sign_H', 'sign_J'), ('need_H', 'sign_J'), ('need_J', 'sign_J'), ('need_H', 'sign_H'), ('need_J', 'sign_H'), ('need_H', 'older'), ('need_J', 'older')):
        print(f"  cosine {a} {b}: at the layer, by token {np.round((q[a][at] * q[b][at]).sum(-1), 2).tolist()}; mean over the first six tokens by layer {np.round((q[a] * q[b]).sum(-1)[:, :6].mean(1), 2).tolist()}")
