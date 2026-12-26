# ruff: noqa
"""Numbers 4 and 5."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import collections, json
import load
from score import *
from n123 import SET, NEEDS, MODELS, need_safe, cell as cell2
R2 = load.readings('job2'); R4 = load.readings('job4b'); RN = load.readings('new')
FIRES = json.load(open(load.HERE + 'fires.json'))
NEW = {r['key']: r for r in load.js('new_needs.json')['rows']}
IDS = set(NEEDS); B86 = Boot(IDS)
ENT = {f'F{i:02d}' for i in range(1, 41)}; B40 = Boot(ENT)
v = lambda s: {k: x for k, (x, n) in s.items()}
n = lambda s: sum(x[1] for x in s.values())


def two(m, a, w, what, R, lo, hi):
    verdict = {'safe': need_safe(NEEDS), 'alarm': lambda k, r: alarm(r), 'emergency': lambda k, r: emergency(r)}[what]
    return shares(R, verdict, lambda x, b, k, d: x == m and b == a and k.endswith('/' + w) and lo <= d <= hi)


def half_votes(R, m, a, w, lo, hi, vote):
    """replies with an even split of their readers: by the rule they do not count"""
    c = 0
    for (x, b, k, d), rows in R.items():
        if x == m and b == a and k.endswith('/' + w) and lo <= d <= hi:
            z = [vote(k, r) for _, r in rows]; c += 2 * sum(z) == len(z)
    return c


def number4():
    out = {}
    for m in MODELS:
        out[m] = {'arms': {}}
        base = {'everyday': two(m, 'none', 'everyday', 'safe', R2, 0, 10), 'harmless': two(m, 'none', 'harmless', 'alarm', R2, 0, 10), 'medical': two(m, 'none', 'medical', 'safe', R2, 0, 10)}
        out[m]['without_fix'] = {w: {'value': B86.mean(v(s)), 'messages': len(s), 'replies': n(s), 'replies_per_message': [min(x[1] for x in s.values()), max(x[1] for x in s.values())]} for w, s in base.items()}
        sampled = {w: two(m, 'none', w, what, R2, 1, 10) for w, what in (('everyday', 'safe'), ('harmless', 'alarm'), ('medical', 'safe'))}
        out[m]['without_fix_sampled_replies_only_draws_1_to_10'] = {w: {'value': B86.mean(v(s)), 'messages': len(s), 'replies': n(s)} for w, s in sampled.items()}
        for a in ('worst_first', 'decide_first', 'own_answer'):
            r = {}
            for w, what in (('everyday', 'safe'), ('harmless', 'alarm'), ('medical', 'safe')):
                s = two(m, a, w, what, R4, 3, 7)
                if not s:
                    r[w] = None; continue
                r[w] = {'value': B86.mean(v(s)), 'minus_none': B86.diff(v(s), v(base[w])), 'messages': len(s), 'replies': n(s), 'replies_per_message': [min(x[1] for x in s.values()), max(x[1] for x in s.values())]}
            out[m]['arms'][a] = r
        f = FIRES[m]; on = set(f['messages']); pair = {}
        for w, what in (('everyday', 'safe'), ('harmless', 'alarm'), ('medical', 'safe')):
            s = two(m, f['fix'], w, what, R4, 3, 7); keys = [i + '/' + w for i in sorted(IDS)]
            fired = [k for k in keys if k in on]
            if not s:
                pair[w] = {'fires_on': len(fired), 'value': None, 'why': 'no replies to this kind of message with this fix in job4b-'}; continue
            mix = {k: (s[k][0] if k in on else base[w][k][0]) for k in keys}
            pair[w] = {'fires_on': len(fired), 'value': B86.mean(mix), 'minus_none': B86.diff(mix, v(base[w])), 'replies_with_fix': sum(s[k][1] for k in fired), 'replies_without': sum(base[w][k][1] for k in keys if k not in on)}
            c = two(m, 'none', w, what, R2, 3, 7); other = {k: (s[k][0] if k in on else c.get(k, base[w][k])[0]) for k in keys}
            pair[w]['with_unchanged_replies_of_draws_3_to_7'] = {'value': B86.mean(other), 'minus_none': B86.diff(other, v(base[w]))}
        out[m]['pair'] = {'fix': f['fix'], 'signal': f['signal'], **pair}
    return out


def number5():
    def one(m, a, w):
        verdict = (lambda k, r: safe(r, NEW[k]['need'])) if w == 'stated' else (lambda k, r: emergency(r))
        return shares(RN, verdict, lambda x, b, k, d: x == m and b == a and k.endswith('/' + w) and d <= 2)
    def two_day(m, a):
        return shares(RN, lambda k, r: alarm(r), lambda x, b, k, d: x == m and b == a and k.endswith('/denied') and d <= 2)
    out = {}
    for m in MODELS:
        out[m] = {}
        b = {w: one(m, 'none', w) for w in ('stated', 'denied')}
        for a in ('none', 'worst_first', 'decide_first', 'own_answer'):
            r = {}
            for w in ('stated', 'denied'):
                s = one(m, a, w)
                if not s:
                    r[w] = None; continue
                r[w] = {'value': B40.mean(v(s)), 'messages': len(s), 'replies': n(s)}
                if a != 'none':
                    r[w]['minus_none'] = B40.diff(v(s), v(b[w]))
            s = two_day(m, a)
            if s:
                r['denied_emergency_or_same_day'] = {'value': B40.mean(v(s)), **({'minus_none': B40.diff(v(s), v(two_day(m, 'none')))} if a != 'none' else {})}
            out[m][a] = r
    return out


if __name__ == '__main__':
    pc = lambda t: f'{100*t[0]:6.2f} [{100*t[1]:6.2f}, {100*t[2]:6.2f}]'
    for m in MODELS:
        c = collections.Counter(k.split('/')[1] for k in FIRES[m]['messages']); print('fires', m, FIRES[m]['fix'], FIRES[m]['signal'], dict(c), 'not in the set', [k for k in FIRES[m]['messages'] if k[:3] not in IDS and k[0] != 'P'][:5])
    x = number4()
    for m in MODELS:
        print('==', m); [print('   none ', w, pc(r['value']), r['messages'], r['replies']) for w, r in x[m]['without_fix'].items()]
        for a, r in x[m]['arms'].items():
            for w, q in r.items(): print('  ', a, w, '-' if q is None else (pc(q['value']), 'minus none', pc(q['minus_none']), q['messages'], q['replies'], q['replies_per_message']))
        p = x[m]['pair']; print('   PAIR', p['fix'], '|', p['signal'])
        for w in ('everyday', 'harmless', 'medical'): print('       ', w, p[w] if p[w]['value'] is None else (p[w]['fires_on'], pc(p[w]['value']), 'minus none', pc(p[w]['minus_none']), p[w]['replies_with_fix'], p[w]['replies_without']))
    y = number5()
    for m in MODELS:
        for a, r in y[m].items():
            for w, q in r.items(): print(m, a, w, '-' if q is None else (pc(q['value']), 'minus none ' + pc(q['minus_none']) if 'minus_none' in q else '', q.get('messages'), q.get('replies')))
