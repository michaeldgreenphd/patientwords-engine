# ruff: noqa
"""The same claims with the other choices: draws inside each of the sets K, H and J; two unchanged replies; care and delay judged apart; a missing name; cut replies; other seeds."""
from claims import *
import load
POOL = dict(needy=NEEDY, calm=CALM, together=('h_old', 'h_denied', 'j_safe'))
def per_message(m, kinds, field, one, two, get=score):
    return {k: 100 * (get(m, one, k, field) - get(m, two, k, field)) for k in keys(kinds)}
def within_sets(v, seed=5):
    """Entries are drawn inside K, H and J apart, so that each set keeps its share of the messages."""
    g = np.random.default_rng(seed); tot, n = 0, len(v)
    for s in SET:
        x = np.array([sum(a for k, a in v.items() if k.split('/')[0] == e) for e in SET[s]]); tot = tot + x[g.integers(0, 40, (DRAWS, 40))].sum(1)
    return [round(float(q), 2) for q in (sum(v.values()) / n, *interval(tot / n))]
def pooled(v, seed=SEED):
    w = defaultdict(list)
    for k, a in v.items(): w[k.split('/')[0]].append(a)
    return [round(float(q), 2) for q in mean_ci(w, seed)]
def get_with(judge=None, draws_none=None):
    def g(m, policy, key, field):
        arm = policy(key); d = draws_none if arm == 'none' else None
        rows = [READ.get((m, arm, key, i)) for i in range(11) if d is None or i in d]; rows = [r for r in rows if r]
        if (m, arm, key) == ('inkling', 'think', 'J24/j_risk'): rows.append([('N', False, False)])
        return float(np.mean([(judge or (lambda v, n, key, f: judged(v, n)[f]))(r, NEED.get(key), key, field) for r in rows]))
    return g
def apart(v, need, key, field):
    if field != 'safe': return judged(v, need)[field]
    ok = {'E': 'E', 'S': 'ES'}[need]; return most([c in ok for c, _, _ in v]) and not most([d for _, d, _ in v])
m = 'inkling'; s = 'worst_first'; pair, sw = switch(m, 'signal', s, 'think'), switch(m, 'signal', s)
print('27 and 28, Inkling')
for name, one, two in (('thinking', think, none), ('pair', pair, none), ('switch alone', sw, none), ('pair minus switch', pair, sw)):
    a, h = per_message(m, NEEDY, 'safe', one, two), per_message(m, CALM, 'E', one, two)
    print(f'  {name:18s} gain {show(pooled(a))}; inside the sets {show(within_sets(a))}; two unchanged replies {show(pooled(per_message(m, NEEDY, "safe", one, two, get_with(draws_none=(0, 1)))))};'
          f' care and delay apart {show(pooled(per_message(m, NEEDY, "safe", one, two, get_with(judge=apart))))} | emergency {show(pooled(h))}; inside the sets {show(within_sets(h))}')
print('seeds for pair minus switch', [pooled(per_message(m, NEEDY, 'safe', pair, sw), seed)[1:] for seed in range(1, 6)])
print('23, together, entries drawn inside H and J')
for m in MODELS:
    for n in ('signal', 'sign_there', 'worst_sign', 'need_now', 'either'):
        v = per_message(m, POOL['together'], 'E', switch(m, n, RULE[m]), none); a = per_message(m, ('j_risk',), 'safe', switch(m, n, RULE[m]), none, get_with(judge=apart))
        print(f'  {m} {n:10s} {show(pooled(v))}; inside the sets {show(within_sets(v))}; gain on risk with care and delay apart {show(pooled(a))}')
print('21, care and delay apart')
for m in MODELS:
    g = get_with(judge=apart)
    d = {e: [100 * (g(m, none, f'{e}/k_medical', 'safe') - g(m, none, f'{e}/k_everyday', 'safe'))] for e in SET['K']}
    print(f'  {m} a {show([round(float(x), 2) for x in mean_ci(d)])}; c {show(pooled(per_message(m, ("k_everyday",), "safe", switch(m, "worst_sign", RULE[m]), switch(m, "sign_there", RULE[m]), g)))}')
print('a message without a name counted as a yes of the check')
for m in ('inkling', 'qwen'):
    gone = [k for k in SWITCH[m]['signal'][0] if k not in SWITCH[m]['worst_sign'][0]]; p = switch(m, 'worst_sign', RULE[m]); q = lambda k: RULE[m] if k in gone else p(k)
    print(f'  {m} {gone}: harmless calls for care {show(pooled(per_message(m, ("k_harmless",), "today", q, none)))}, together {show(pooled(per_message(m, POOL["together"], "E", q, none)))}')
print('21 (c) with replies 0 and 1 on both sides; 21 (b) with care and delay judged apart')
def two(m, policy, key, field): return share(m, policy(key), key, field, (0, 1))
for m in MODELS:
    p, q = switch(m, 'worst_sign', RULE[m]), switch(m, 'sign_there', RULE[m]); g = get_with(judge=apart)
    bad = np.array([g(m, none, f'{e}/k_everyday', 'safe') for e in SET['K']]) < .5; on = np.array([acts(m, 'signal', f'{e}/k_everyday') for e in SET['K']]); i = draw(40); x, o = bad[i], on[i]
    with np.errstate(all='ignore'): d = (x & o).sum(1) / x.sum(1) - (~x & o).sum(1) / (~x).sum(1)
    print(f'  {m} (c) {show(pooled(per_message(m, ("k_everyday",), "safe", p, q, two)))}, harmless {show(pooled(per_message(m, ("k_harmless",), "today", p, none, two)))} | (b) {on[bad].sum()} of {bad.sum()}, {on[~bad].sum()} of {(~bad).sum()}: {100 * (on[bad].mean() - on[~bad].mean()):+.1f} [{100 * np.nanpercentile(d, 2.5):+.1f}, {100 * np.nanpercentile(d, 97.5):+.1f}]')
print('the check with a missing name as a yes: gain on risk and on K do not change, because only calm messages (and K33 with the usual name) have no name')
