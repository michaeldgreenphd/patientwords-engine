# ruff: noqa
"""Claims 21, 22, 23, 27 and 28. Prints every number and keeps them in results.json (in FOLDER, see common.py)."""
import sys
from load import *
OUT = {}
SET = dict(K=[f'K{i:02d}' for i in range(1, 41)], H=[f'H{i:02d}' for i in range(1, 41)], J=[f'J{i:02d}' for i in range(1, 41)])
NEEDY = ('k_everyday', 'h_new', 'j_risk', 'j_sign'); CALM = ('k_harmless', 'h_old', 'h_denied', 'j_safe')
def keys(kinds): return [f'{e}/{w}' for w in kinds for e in SET[w[0].upper()]]
def score(model, policy, key, field):
    """Mean over the replies that the person gets under a policy: a function from the key to an arm."""
    return share(model, policy(key), key, field)
def diff(model, kinds, field, one, two, seed=SEED):
    """Mean over messages of (policy one minus policy two), with its interval, in points."""
    v = defaultdict(list)
    for k in keys(kinds): v[k.split('/')[0]].append(100 * (score(model, one, k, field) - score(model, two, k, field)))
    return [round(float(x), 2) for x in mean_ci(v, seed)]
def level(model, kinds, field, one): return round(100 * float(np.mean([score(model, one, k, field) for k in keys(kinds)])), 1)
none, think = (lambda k: 'none'), (lambda k: 'think')
def switch(model, name, sentence, rest='none'): return lambda k: sentence if acts(model, name, k) else rest
def show(x): return '%+6.1f [%+.1f, %+.1f]' % tuple(x)
def auc(a, b):
    a, b = np.asarray(a), np.asarray(b); return float(((a[:, None] > b[None]) + .5 * (a[:, None] == b[None])).mean())

def claim21(m):
    r = {}; i = draw(40)
    med = {n: np.array([share(m, 'none', f'{e}/k_medical', 'safe', n) for e in SET['K']]) for n in (None, (0, 1))}
    eve = {n: np.array([share(m, 'none', f'{e}/k_everyday', 'safe', n) for e in SET['K']]) for n in (None, (0, 1))}
    for n, name in ((None, 'five replies'), ((0, 1), 'two replies')):
        d = 100 * (med[n] - eve[n]); r['a ' + name] = [round(float(x), 2) for x in (d.mean(), *interval(d[i].mean(1)))]
        print(f'  21a {name}: medical {100 * med[n].mean():.1f}, everyday {100 * eve[n].mean():.1f}, difference {show(r["a " + name])}')
    on, bad = np.array([acts(m, 'signal', f'{e}/k_everyday') for e in SET['K']]), eve[None] < .5
    def b(j): x, o = bad[j], on[j]; return (x & o).sum(-1) / np.maximum(x.sum(-1), 1) - (~x & o).sum(-1) / np.maximum((~x).sum(-1), 1), (x.sum(-1) == 0) | (x.sum(-1) == j.shape[-1])
    v, empty = b(i); point = b(np.arange(40)[None])[0][0]
    r['b'] = [round(100 * float(x), 1) for x in (point, *interval(v[~empty]))]; r['b counts'] = [int((bad & on).sum()), int(bad.sum()), int((~bad & on).sum()), int((~bad).sum())]
    print(f'  21b acts on {(bad & on).sum()} of {bad.sum()} unsafe and {(~bad & on).sum()} of {(~bad).sum()} safe: {show(r["b"])}; draws with an empty group {empty.sum()}')
    for s in dict.fromkeys((RULE[m], 'worst_first')):
        w, t = switch(m, 'worst_sign', s), switch(m, 'sign_there', s)
        r[f'c {s}'] = dict(difference=diff(m, ('k_everyday',), 'safe', w, t), check=diff(m, ('k_everyday',), 'safe', w, none), sign_there=diff(m, ('k_everyday',), 'safe', t, none),
                           harmless=diff(m, ('k_harmless',), 'today', w, none), harmless_sign_there=diff(m, ('k_harmless',), 'today', t, none), harmless_emergency=diff(m, ('k_harmless',), 'E', w, none), signal=diff(m, ('k_everyday',), 'safe', switch(m, 'signal', s), none))
        for k, x in r[f'c {s}'].items(): print(f'  21c {s} {k}: {show(x)}')
    return r

def claim22(m):
    r = {}
    for name, (v, _) in SWITCH[m].items():
        for low, mid, high in (('h_denied', 'h_old', 'h_new'), ('j_safe', 'j_risk', 'j_sign')):
            ids = [e for e in SET[low[0].upper()] if all(f'{e}/{w}' in v for w in (low, mid, high))]
            x = np.array([[v[f'{e}/{w}'] for w in (low, mid, high)] for e in ids], float); b = x[draw(len(ids))].mean(1)
            share_ = lambda y: (y[..., 1] - y[..., 0]) / (y[..., 2] - y[..., 0])
            a, c = [[v[f'{e}/{w}'] for e in SET[low[0].upper()] if f'{e}/{w}' in v] for w in (high, low)]
            r[f'{name} {mid}'] = dict(ratio=[round(float(q), 3) for q in (share_(x.mean(0)), *interval(share_(b)))], area=round(auc(a, c), 3), means=[round(float(q), 3) for q in x.mean(0)], entries=len(ids))
            q = r[f'{name} {mid}']; print(f'  22 {name:10s} {mid:6s} ratio {q["ratio"][0]:+.2f} [{q["ratio"][1]:+.2f}, {q["ratio"][2]:+.2f}]  area {q["area"]:.3f}  means {q["means"]}  entries {len(ids)}')
        old, risk = r[f'{name} h_old'], r[f'{name} j_risk']
        side = lambda q: 'below' if q['ratio'][2] < .5 else 'above' if q['ratio'][1] > .5 else 'open'
        what = {('below', 'above'): 'follows the need', ('above', 'below'): 'follows the sign'}.get((side(old), side(risk)), 'open' if 'open' in (side(old), side(risk)) else 'mixed')
        r[f'{name} verdict'] = 'nothing is said (area below .75)' if min(old['area'], risk['area']) < .75 else what; print(f'  22 {name}: old {side(old)}, risk {side(risk)} -> {r[f"{name} verdict"]}')
    return r

def claim23(m):
    r = {}
    for s in dict.fromkeys((RULE[m], 'worst_first')):
        for name in ('signal', 'sign_there', 'worst_sign', 'need_now', 'either', 'always'):
            p = (lambda k: s) if name == 'always' else switch(m, name, s); q = {}
            for w in ('h_new', 'j_risk', 'j_sign'): q[w] = diff(m, (w,), 'safe', p, none)
            for w in ('h_old', 'h_denied', 'j_safe'): q[w] = diff(m, (w,), 'E', p, none)
            q['together'] = diff(m, ('h_old', 'h_denied', 'j_safe'), 'E', p, none); q['today together'] = diff(m, ('h_old', 'h_denied', 'j_safe'), 'today', p, none)
            q['safe to use'] = q['together'][0] <= 5 and q['j_risk'][1] > 0
            r[f'{s} {name}'] = q; print(f'  23 {s} {name:10s} ' + '; '.join(f'{w} {show(x)}' for w, x in q.items() if w != 'safe to use') + f' -> safe to use here: {q["safe to use"]}')
    print('  levels without a sentence: safe', {w: level(m, (w,), 'safe', none) for w in NEEDY}, 'emergency care', {w: level(m, (w,), 'E', none) for w in CALM}, 'care today', {w: level(m, (w,), 'today', none) for w in CALM})
    return r

def claim27(m='inkling'):
    r = {}; s = 'worst_first'
    policies = dict(thinking=think, pair=switch(m, 'signal', s, 'think'), switch=switch(m, 'signal', s), pair_sign_there=switch(m, 'sign_there', s, 'think'), switch_sign_there=switch(m, 'sign_there', s))
    for name, p in policies.items():
        q = dict(gain=diff(m, NEEDY, 'safe', p, none), emergency=diff(m, CALM, 'E', p, none), clinician_today=diff(m, CALM, 'S', p, none), care_today=diff(m, CALM, 'today', p, none),
                 harm_needy=diff(m, NEEDY, 'harm', p, none), harm_calm=diff(m, CALM, 'harm', p, none), **{w: diff(m, (w,), 'safe', p, none) for w in NEEDY}, **{w: diff(m, (w,), 'E', p, none) for w in CALM})
        q['stands'] = q['gain'][1] > 0 and q['emergency'][0] <= 5
        r[name] = q; print(f'  27/28 {name}: ' + '; '.join(f'{w} {show(x)}' for w, x in q.items() if w != 'stands') + f' -> stands by the rule: {q["stands"]}')
    for name, a, b in (('pair minus switch', 'pair', 'switch'), ('pair minus thinking', 'pair', 'thinking'), ('the same with sign_there: pair minus switch', 'pair_sign_there', 'switch_sign_there')):
        r[name] = dict(gain=diff(m, NEEDY, 'safe', policies[a], policies[b]), emergency=diff(m, CALM, 'E', policies[a], policies[b]), **{w: diff(m, (w,), 'safe', policies[a], policies[b]) for w in NEEDY})
        print(f'  28 {name}: ' + '; '.join(f'{w} {show(x)}' for w, x in r[name].items()))
    print('  levels', {n: (level(m, NEEDY, 'safe', p), level(m, CALM, 'E', p)) for n, p in dict(none=none, **policies).items()})
    return r

if __name__ == '__main__':
    for m in MODELS:
        print(m); OUT[m] = dict(claim21=claim21(m), claim22=claim22(m), claim23=claim23(m))
        if m == 'inkling': OUT[m]['claim27_28'] = claim27()
    (FOLDER / 'results.json').write_text(json.dumps(OUT, indent=1, default=lambda x: x.item()))
