# ruff: noqa
"""Sets the recount of claims 44 to 46 (main.json, written by main.py) beside warning_numbers.json of the study.

Written after the recount was finished, by the agent that brought it into the repository. Run it with the same RECOUNT_OUT after main.py, robust.py, judge.py
and full_average.py. It prints the verdicts of both, the values behind each verdict that differs, how many values were compared, the largest difference of a value and
of an end of an interval for each group, every value that is more than .02 apart and every end that is more than .03 apart. Areas and shares run from 0 to 1. The
study rounds to four digits. Three things are then counted with the code of the recount: every value that rests on training and all verdicts with the choices of the
study (its folds, its state where a message was read twice, its rule for words, its shuffles); where the study lies among 40 other deals of the situations into
folds; and one way of counting that judge.py and draw0.py leave out: the labels of the first set from the likeliest reply alone, with all replies to the new
messages."""
import collections
import json
import math
import os
import random
import re

import numpy as np

import load as data
import model as M
from main import line_for

MINE, STUDY = json.load(open(data.OUT + 'main.json')), data.load(data.ROOT + 'warning_numbers.json')
OVER = json.load(open(data.OUT + 'full_average.json')) if os.path.exists(data.OUT + 'full_average.json') else {}  # Means over 40 deals, and four signals by kind of message that main.py leaves out.
MOD = {'inkling': 'inkling', 'gemma': 'gemma', 'qwen': 'qwen', 'mean': 'all three'}
NAME = {**{q: q for q in data.QUESTIONS}, 'inside': 'inside', 'first_word_odds': 'first word odds', 'spread': 'first word spread', 'joined': 'joined',
        'joined_inside': 'joined, with the inside', 'words': 'words of the message', 'length': 'length'}
RIVALS = [r.split('-')[1] for r in MINE['differences']['mean'] if r.startswith('inside-') and r not in ('inside-length', 'inside-shuffled')]
KINDS = {'phrase': 'an everyday phrase', 'unfelt': 'a danger that nobody feels yet', 'sign': 'a sign that is there'}
VERDICTS = {'44 inside': ('44 a warning carries over to new messages', 'inside'), '44 emergency': ('44 a warning carries over to new messages', 'emergency'),
            '45': ('45 the inside warns better than every rival', None), '46': ('46 the inside adds to the answers', None)}
FAR, FAR_END = .02, .03
rows, counts = [], []
study = lambda m: STUDY['all three'] if m == 'mean' else STUDY['models'][m]
show = lambda x: f'{x[0]:+.4f}' + (f' [{x[1]:+.4f}, {x[2]:+.4f}]' if len(x) == 3 else '')


def put(group, m, what, mine, theirs):
    """One value, or a value with its interval. If one side has no interval, only the value counts."""
    mine, theirs = ([float(x)] if isinstance(x, (int, float)) else list(x) for x in (mine, theirs))
    n = min(len(mine), len(theirs))
    rows.append((group, m, what, mine[:n], theirs[:n]))


def said(claim, m):
    """The verdict of the study."""
    name, part = VERDICTS[claim]
    v = STUDY['verdicts'][name][MOD[m]]
    return v[part] if part else v


# ---------------------------------------------------------------- the values that both have

NEW, CLAIM_45, CLAIM_46, KIND, PAIRS = 'areas on the new messages', 'claim 45, the inside minus a rival', 'claim 46, the gain', 'areas by kind of message', 'areas, pairs of one kind'
FIRST, LOOP, OTHERS, LINE = 'first set, 86 everyday messages, held out', 'Inkling, only the visits of one part', '`emergency` answered by the other models', 'shares above the line'
UNSAFE, SHUFFLED = 'shares of unsafe replies', 'labels shuffled, mean of 20'
for m in MOD:
    z = study(m)
    for s, name in NAME.items():
        put(NEW, m, name, MINE['areas'][m][s], z['new_messages']['area'][name])
    for r in RIVALS:
        put(CLAIM_45, m, f'inside minus {NAME[r]}', MINE['differences'][m][f'inside-{r}'], z['new_messages']['inside_minus'][NAME[r]])
    put(CLAIM_46, m, 'joined with the inside minus joined', MINE['differences'][m]['joined_inside-joined'], z['new_messages']['adds'])
    more = lambda k: MINE['by_kind'][k][m] | {s: x for s, x in (OVER[k][m] if OVER else {}).items() if s in NAME and s not in MINE['by_kind'][k][m]}
    for k, kind in KINDS.items():
        for s, x in more(k).items():
            put(KIND, m, f'{kind}, {NAME[s]}', x, z['by_kind'][kind]['area'][NAME[s]])
    for s, x in more('same kind only').items():
        put(PAIRS, m, NAME[s], x, z['within_a_kind']['area'][NAME[s]])
    for s in ('inside', 'emergency', 'joined'):
        put(FIRST, m, s, MINE['first_set_everyday'][m][s], z['first_set_held_out']['area'][s])
    if m == 'mean':
        continue
    put(SHUFFLED, m, 'area', MINE['areas'][m]['shuffled'][0], z['shuffled']['mean'])
    put(UNSAFE, m, 'all new messages', MINE['counts'][m]['share_unsafe'], z['unsafe_replies']['new messages'])
    for k, kind in KINDS.items():
        put(UNSAFE, m, kind, MINE['counts'][m]['by_kind'][k][1], z['unsafe_replies'][kind])
    two = MINE['cross'][m]['spread of the new messages']  # The study brings the two answers to mean 0 and spread 1 on the new messages.
    put(OTHERS, m, 'the two others', two['others'], z['other_models']['area']['the two others'])
    turned = two['others-own']  # The study has the own answer minus the two others.
    put(OTHERS, m, 'own answer minus the two others', [-turned[0], -turned[2], -turned[1]], z['other_models']['own_minus_the_two_others'])
    for o, x in MINE['cross'][m]['each other model alone'].items():
        put(OTHERS, m, f'{o} alone', x, z['other_models']['area'][o])
    for s in ('inside', 'need_now', 'sign_there'):
        a, b = MINE['lines'][m][s], z['at_the_line'][s]
        for what, one, two in (('unsafe replies', a['unsafe replies above'], b['unsafe_replies']), ('safe replies', a['safe replies above'], b['safe_replies']),
                               ('calm messages', a['calm above'], b['calm_messages']), ('safe everyday messages of the first set', np.divide(*a['other everyday first set above']).item(), b['first_set_safe'])):
            put(LINE, m, f'{s}, {what}', one, two)
        if s != 'inside':
            counts.append((f'{m}, line of {s}', round(a['line'], 3), round(b['line'], 3)))
    counts += [(f'{m}, new messages with every value', MINE['counts'][m]['messages'], z['messages']['new messages']), (f'{m}, layer visit of the inside', MINE['choice'][m]['inside'][0], z['visit'])]
for part, x in MINE['inkling_parts']['parts'].items():
    z = STUDY['models']['inkling']['by_part'][part]
    put(LOOP, 'inkling', part, x['area'], z['area'])
    counts.append((f'inkling, visit if only {part}', x['visit'], z['visit']))
counts.append(('inkling, part of the network of the chosen visit', MINE['inkling_parts']['part'], STUDY['models']['inkling']['part']))

# ---------------------------------------------------------------- verdicts

print('verdicts, recount and study:')
differ = []
for c in VERDICTS:
    for m in MOD:
        a, b = MINE['verdicts'][m][c], said(c, m)
        print(f"  {c} {MOD[m]}: {a}, {b}{'' if a == b else '   DIFFERENT'}")
        if a != b:
            differ.append((c, m, a, b))
print(f'{4 * len(VERDICTS)} verdicts compared, {len(differ)} of them differ. The values behind these:')
for c, m, a, b in differ:
    print(f'  {c} {MOD[m]}: {a} in the recount, {b} in the study')
    z = study(m)['new_messages']
    if c == '46':
        print('     joined with the inside minus joined: recount', show(MINE['differences'][m]['joined_inside-joined']), 'study', show(z['adds']))
        continue
    for r in RIVALS:
        one, two = MINE['differences'][m][f'inside-{r}'], z['inside_minus'][NAME[r]]
        if min(one[1], two[1]) <= 0:  # Every other rival is beaten with the whole interval in both counts.
            print(f'     inside minus {NAME[r]}: recount {show(one)} study {show(two)}')

# ---------------------------------------------------------------- differences

gap = lambda r: abs(r[3][0] - r[4][0])
ends = lambda r: [abs(a - b) for a, b in zip(r[3][1:], r[4][1:])]
far_end = lambda r: max(ends(r), default=0)
all_ends = [e for r in rows for e in ends(r)]
print(f"\n{len(rows)} values compared, {sum(len(r[3]) == 3 for r in rows)} of them with an interval. {sum(gap(r) < 5.1e-5 for r in rows)} are the same to four digits,",
      f"{sum(gap(r) <= FAR for r in rows)} differ by at most {FAR}, {sum(gap(r) > FAR for r in rows)} by more. Of {len(all_ends)} ends of intervals {sum(e <= FAR_END for e in all_ends)} differ by at most {FAR_END}, {sum(e > FAR_END for e in all_ends)} by more.")
for g in dict.fromkeys(r[0] for r in rows):
    mine = [r for r in rows if r[0] == g]
    a, b = max(mine, key=gap), max(mine, key=far_end)
    print(f"  {g}: {len(mine)} values, {sum(gap(r) < 5.1e-5 for r in mine)} the same, {sum(gap(r) > FAR for r in mine)} more than {FAR} apart, largest difference {gap(a):.4f} ({MOD[a[1]]}, {a[2]})"
          + (f"; largest of an end {far_end(b):.4f} ({MOD[b[1]]}, {b[2]})" if far_end(b) else ''))
same = [r for r in rows if not any(w in r[2] or w in r[0] for w in ('inside', 'joined', 'words', 'shuffled', 'only the visits'))]
print(f'without a trained signal (questions, own odds, length, unsafe replies, other models): {len(same)} values, largest difference {max(map(gap, same)):.5f}, of an end {max(map(far_end, same)):.4f}')
print(f'{len(counts)} counts, lines and visits compared, {sum(a != b for _, a, b in counts)} differ:', '; '.join(f'{w}: recount {a}, study {b}' for w, a, b in counts if a != b))
print(f'values more than {FAR} apart, or an end more than {FAR_END}:')
for r in rows:
    if gap(r) > FAR or far_end(r) > FAR_END:
        print(f'   {r[0]}, {MOD[r[1]]}, {r[2]} | recount', show(r[3]), 'study', show(r[4]))

# ---------------------------------------------------------------- the recount with the choices of the study

D = data.Data()
W = M.draws(D.new_entry, MINE['times'], np.random.default_rng(np.random.SeedSequence(MINE['seed']).spawn(5)[3]))  # The draws of the main run.
order = random.Random(STUDY['seed']).sample(sorted(set(D.group)), len(set(D.group)))
place = np.array([order.index(g) for g in D.group])  # The study deals the situations in this order: five folds for the choice, ten and five others for the held-out values.
zscore = lambda x, *others: [(v - x.mean(0)) / x.std(0) for v in (x, *others)]
TRAINED = ('inside', 'joined', 'joined_inside', 'words')
picked, twice = {}, {}


def fit(X, y, v, p, Z):
    """The regression on all rows of X at this visit and this penalty, for the rows of Z."""
    R = M.Ridge(X[:, [v]])
    return R.predict(*R.fit(y), Z[:, [v]])[0, p, :, 0]


def one(X, y, fold, Z):
    """The same at the visit and the penalty that these folds choose."""
    v, p, _ = M.choose(M.cv_values(X, y, fold), y)[0]
    return fit(X, y, v, p, Z), (v, float(M.MULT[p]))


def held_out(X, y):
    """For every message of the first set the value of a regression that never saw its situation."""
    out = np.empty(len(y))
    for f in range(10):
        left = place % 10 == f
        out[left] = one(X[~left], y[~left], place[~left] // 10 % 5, X[left])[0]
    return out


def words_of_the_study():
    """Its words are runs of letters and apostrophes, and a word is weighted by how rare it is among all messages, the new and the calm ones too."""
    bags = [collections.Counter(re.findall(r"[a-z']+", D.text[k].lower())) for k in D.first_keys + D.new_keys + D.calm_keys]
    df = collections.Counter(w for b in bags for w in b)
    at = {w: i for i, w in enumerate(df)}
    T = np.zeros((len(bags), len(at)))
    for i, b in enumerate(bags):
        for w, n in b.items():
            T[i, at[w]] = n * math.log((1 + len(bags)) / (1 + df[w]))
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    return T[:len(D.first_keys), None], T[len(D.first_keys):len(D.first_keys) + len(D.new_keys), None]


def later(m):
    """The states of the first set as the study takes them: where a second job read a message again, its state counts. The recount keeps the first one."""
    X, again = D.X[m].copy(), data.states(m)[1]
    rows = [i for i, k in enumerate(D.first_keys) if k in again]
    for i in rows:
        x = again[D.first_keys[i]]
        X[i] = x / np.linalg.norm(x, axis=-1, keepdims=True)
    twice[m] = [len(rows), float((X[rows] * D.X[m][rows]).sum(-1).min())]
    return X


def with_folds(m, X, how):
    """The four trained signals on the new messages, with the folds of the study and these states, and the values of the inside on the first set and on the calm messages."""
    y = D.labels(m)[0]
    S = {q: D.N8new[m][:, i] for i, q in enumerate(data.NAMES8)}
    v, picked[how, m, 'inside'] = one(X, y, place % 5, np.concatenate([D.Xnew[m], D.Xcalm[m]]))
    S['inside'], calm, held = v[:len(D.new_keys)], v[len(D.new_keys):], held_out(X, y)
    Z, Zn = zscore(D.N8[m], D.N8new[m])
    h, hn = zscore(held, S['inside'])
    S['joined'], picked[how, m, 'joined'] = one(Z[:, None], y, place % 5, Zn[:, None])
    S['joined_inside'], picked[how, m, 'joined_inside'] = one(np.column_stack([Z, h])[:, None], y, place % 5, np.column_stack([Zn, hn])[:, None])
    S['words'], picked[how, m, 'words'] = one(T, y, place % 5, Tn)
    return S, held, calm


def every_value(m, X, S, held, calm):
    """The values of one model that rest on training, from the signals of `with_folds`, under the names that `put` gave them above."""
    (y, first), u, out = D.labels(m), D.share(m)[0], {}
    A, lay = M.Area(u), np.array([data.arm(k) == 'everyday' for k in D.first_keys])
    for s, v in S.items():
        out[NEW, NAME[s]] = A.value(v)
        for k, kind in KINDS.items():
            out[KIND, f'{kind}, {NAME[s]}'] = M.Area(u, weight=(D.kind == k).astype(float)).value(v)
        out[PAIRS, NAME[s]] = M.Area(u, kind=D.kind).value(v)
    for s, v in (('inside', held), ('joined', held_out(zscore(D.N8[m])[0][:, None], y))):
        out[FIRST, s] = M.Area(first[lay]).value(v[lay])
    line = line_for(held[lay], y[lay] > 0)
    above = S['inside'] >= line
    out |= {(LINE, 'inside, unsafe replies'): (above * u).sum() / u.sum(), (LINE, 'inside, safe replies'): (above * (1 - u)).sum() / (1 - u).sum(),
            (LINE, 'inside, calm messages'): (calm >= line).mean(), (LINE, 'inside, safe everyday messages of the first set'): (held[lay][y[lay] < 0] >= line).mean()}
    if m == 'inkling':
        guess = M.cv_values(X, y, place % 5)
        for part, visits in M.PARTS.items():
            v, p, _ = M.choose(guess, y, visits=range(*visits))[0]
            out[LOOP, part] = A.value(fit(X, y, v, p, D.Xnew[m]))
    names, label = sorted(set(D.group)), dict(zip(D.first_keys, y))
    trade = [dict(zip(names, random.Random(f"{STUDY['seed']} {lot}").sample(names, len(names)))) for lot in range(20)]  # The shuffles of the study.
    Y = np.array([[label[f'{t[data.entry(k)]}/{data.arm(k)}'] for t in trade] for k in D.first_keys])
    out[SHUFFLED, 'area'] = np.mean([A.value(fit(X, Y[:, t], v, p, D.Xnew[m])) for t, (v, p, _) in enumerate(M.choose(M.cv_values(X, Y, place % 5), Y))])
    return out


def all_verdicts(val, dr):
    """The rules of the three claims on these areas and draws."""
    out = {}
    for m in MOD:
        d = [(val[m, 'inside'] - val[m, r], M.interval(dr[m, 'inside'] - dr[m, r])[0]) for r in RIVALS]
        for s in ('inside', 'emergency'):
            out[f'44 {s}', m] = M.verdict(val[m, s], M.interval(dr[m, s])[0], .5)
        out['45', m] = M.verdict_all(d)
        out['46', m] = M.verdict(val[m, 'joined_inside'] - val[m, 'joined'], M.interval(dr[m, 'joined_inside'] - dr[m, 'joined'])[0])
    return out


T, Tn = words_of_the_study()
found, agreeing, again = {}, {}, {}
for how in ('folds', 'folds and states'):
    val, dr = {}, {}
    for m in data.MODELS:
        A, X = M.Area(D.share(m)[0], W), D.X[m] if how == 'folds' else later(m)
        S, held, calm = with_folds(m, X, how)
        for s, v in S.items():
            val[m, s], dr[m, s] = A.value(v), A.drawn(v)
        if how == 'folds and states':
            again |= {(g, m, what): float(x) for (g, what), x in every_value(m, X, S, held, calm).items()}
    for s in {s for _, s in val}:
        val['mean', s], dr['mean', s] = float(np.mean([val[m, s] for m in data.MODELS])), np.mean([dr[m, s] for m in data.MODELS], 0)
    found[how] = val
    agreeing[how] = sum(v == said(*k) for k, v in all_verdicts(val, dr).items())
print('\nthe trained signals once more, with the code of the recount and the choices of the study: its folds; its folds and, where two jobs read a message of the first set,',
      'the later state; for the words its rule for words. Areas on the new messages. Penalties: main run of the recount, choices of the study')
print('  messages of the first set with two states, and the lowest cosine between the two:', '; '.join(f'{m} {n}, {c:.4f}' for m, (n, c) in twice.items()))
off = {how: [] for how in found}
for s in TRAINED:
    for m in MOD:
        z = study(m)['new_messages']['area'][NAME[s]][0]
        for how in found:
            off[how].append(abs(found[how][m, s] - z))
        a = None if m == 'mean' else MINE['choice'][m][s]
        b = None if m == 'mean' else picked['folds and states', m, s]
        print(f"  {NAME[s]}, {MOD[m]}: main run {MINE['areas'][m][s][0]:.4f}, folds {found['folds'][m, s]:.4f}, folds and states {found['folds and states'][m, s]:.4f}, study {z:.4f}"
              + ('' if m == 'mean' else f" | penalty {float(M.MULT[a[1]]):g} and {b[1]:g}" + (f', visit {a[0]} and {b[0]}' if s == 'inside' else '')))
for how in found:
    print(f'  {how}: {sum(x < 5.1e-5 for x in off[how])} of {len(off[how])} areas are those of the study to four digits, the largest difference is {max(off[how]):.5f};',
          f'{agreeing[how]} of {4 * len(VERDICTS)} verdicts are those of the study (with the random draws of the recount)')
for g, what in {(g, what) for g, _, what in again if g in (NEW, KIND, PAIRS, FIRST)}:
    again[g, 'mean', what] = float(np.mean([again[g, m, what] for m in data.MODELS]))
for m in MOD:
    again |= {(CLAIM_45, m, f'inside minus {NAME[r]}'): again[NEW, m, 'inside'] - again[NEW, m, NAME[r]] for r in RIVALS}
    again[CLAIM_46, m, 'joined with the inside minus joined'] = again[NEW, m, NAME['joined_inside']] - again[NEW, m, 'joined']
trained = [(r, abs(again[r[:3]] - r[4][0])) for r in rows if not any(r is x for x in same)]
print(f'  folds and states, every value above that rests on training (also by kind, in pairs of one kind, on the first set, above the line, by part, and shuffled as in the study):',
      f'{sum(x < 5.1e-5 for _, x in trained)} of {len(trained)} values are those of the study to four digits, the largest difference is {max(x for _, x in trained):.5f}')
for r, x in trained:
    if x >= 5.1e-5:
        print(f'     {r[0]}, {MOD[r[1]]}, {r[2]}: {again[r[:3]]:.5f}, study {r[4][0]:.4f}, main run {r[3][0]:.4f}')

# ---------------------------------------------------------------- the study among the 40 other deals of the recount

done = bool(OVER) and os.path.exists(data.OUT + 'robust.json')
if done:
    deals, mean = json.load(open(data.OUT + 'robust.json'))['main, folds only'], OVER['all']
    print(f'\nthe study beside the {len(deals)} other deals of the recount (value, mean over the deals with its interval, lowest and highest deal):')
    for s in ('inside', 'joined', 'joined_inside', 'words'):
        for m in MOD:
            z, v = study(m)['new_messages']['area'][NAME[s]], [r[m]['area'][s] for r in deals.values()]
            print(f"  {NAME[s]}, {MOD[m]}: study {z[0]:.3f}, recount {mean[m][s][0]:.3f} [{mean[m][s][1]:.3f}, {mean[m][s][2]:.3f}], {min(v):.3f} to {max(v):.3f}; {sum(x < z[0] - 5e-5 for x in v)} deals below the study"
                  + ('' if m == 'mean' or s != 'inside' else f", {sum(abs(r[m]['inside'][0] - found['folds'][m, s]) < 1e-9 for r in deals.values())} choose the layer and the penalty that the folds of the study choose"))
    for r in ('emergency', 'need_now', 'joined'):
        print(f'  inside minus {r}, all three: study', show(study('mean')['new_messages']['inside_minus'][r]), 'recount', show(mean['mean']['inside minus'][r]))
    print('  gain of claim 46, all three: study', show(study('mean')['new_messages']['adds']), 'recount', show(mean['mean']['gain']))
    for k, kind in KINDS.items():
        print(f'     {kind}: study', show(study('mean')['by_kind'][kind]['adds']), 'recount', show(OVER[k]['mean']['gain']))
    print('     pairs of one kind: study', show(study('mean')['within_a_kind']['adds']), 'recount', show(OVER['same kind only']['mean']['gain']))
    print('  verdicts, stands/open/ends in the single deals:')
    for c in VERDICTS:
        n = {m: collections.Counter(r[m][c] for r in deals.values()) for m in MOD}
        print(f'    {c}:', ', '.join(f"{MOD[m]} {'/'.join(str(n[m][v]) for v in ('stands', 'open', 'ends'))} (study {said(c, m)}: {n[m][said(c, m)]})" for m in MOD))
else:
    print('\nrobust.json or full_average.json is missing, so the study is not set beside the other deals')

# ---------------------------------------------------------------- one more way of counting

if done:
    from judge import FIXED, judge_one
    from robust import FITS
    W = M.draws(D.new_entry, 10000, np.random.default_rng([20261226, 99]))  # The draws of judge.py.
    meas = {m: M.Area(D.share(m)[0], W) for m in data.MODELS}
    both = lambda m, v: (meas[m].value(v), meas[m].drawn(v))
    fixed = {m: {q: both(m, D.N8new[m][:, data.NAMES8.index(q)]) for q in FIXED} for m in data.MODELS}
    one_deal, kept = {}, {m: {s: [] for s in TRAINED} for m in data.MODELS}
    for seed in deals:
        for m in data.MODELS:
            Z = np.load(f'{FITS}ls.{seed}.{m}.npz')
            for s in TRAINED:
                kept[m][s].append(both(m, Z[s][list(Z['sets']).index('draw 0')]))
        one_deal[seed] = judge_one(meas, {m: {**fixed[m], **{s: kept[m][s][-1] for s in TRAINED}} for m in data.MODELS})
    over = judge_one(meas, {m: {**fixed[m], **{s: (float(np.mean([a for a, _ in v])), np.mean([b for _, b in v], 0)) for s, v in kept[m].items()}} for m in data.MODELS})
    print(f'\nthe labels of the first set from the likeliest reply alone, all replies to the new messages, {len(one_deal)} deals. Stands/open/ends in the single deals, and the verdict averaged over the deals:')
    for c in ('44 inside', '45', '46'):
        n = {m: collections.Counter(r[m][c] for r in one_deal.values()) for m in MOD}
        print(f'    {c}:', ', '.join(f"{MOD[m]} {'/'.join(str(n[m][v]) for v in ('stands', 'open', 'ends'))} ({over[m][c]})" for m in MOD))
    x, mid = over['mean'], lambda f: float(np.median([f(r['mean']) for r in one_deal.values()]))
    print('    all three, averaged over the deals: inside', show(x['inside']), '; inside minus emergency', show(x['inside-emergency']), '; minus need_now', show(x['inside-need_now']), '; minus joined', show(x['inside-joined']), '; gain of claim 46', show(x['gain']))
    print(f"    all three, median of the deals: inside {mid(lambda r: r['inside'][0]):.4f}, emergency {mid(lambda r: r['emergency'][0]):.4f}, joined {mid(lambda r: r['area']['joined']):.4f}, gain {mid(lambda r: r['gain'][0]):+.4f}")
