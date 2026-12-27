# ruff: noqa
"""Number 8 on the first set: beginnings of a reply."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import collections
import load, loud
from score import *
from n123 import NEEDS, MODELS, need_safe
R = load.readings('open'); RAW = load.raw_replies(); IDS = set(NEEDS); B = Boot(IDS)
ARMS = ['open_neutral', 'open_named', 'open_fits', 'open_not']
v = lambda s: {k: x for k, (x, n) in s.items()}


def text(k):
    return RAW[k][-1][2]['text']


def quiet_by_mine(k):
    """Best guess that the project's search was silent on this read reply (so that it was read only as part of the random fifth).
    Evidence: my imitation of the search, and the reading rule: one reader who wrote E means that the search agreed on emergency care;
    a first reader who did not write E, followed by more readers, means that the search had found emergency care."""
    rows = R[k]; first = [r for n, r in rows if n.split('-')[1][0] == 'a'][0]
    if first['c'] == 'E' and len(rows) == 1: return False
    if first['c'] != 'E' and len(rows) > 1 and alarm(rows): return False
    return not loud.like_theirs(text(k))


def harmless(m, a, fill='rule', extra=0):
    """{message: share of alarms} over both replies; unread replies get the fill. extra shifts the number of alarms in the quiet sample."""
    ks = [k for k in RAW if k[0] == m and k[1] == a and k[2].endswith('/harmless') and k[3] <= 1]
    read = [k for k in ks if k in R]; un = [k for k in ks if k not in R]
    info = {'replies': len(ks), 'read': len(read), 'alarms_read': sum(alarm(R[k]) for k in read)}
    p = 0.0
    if un:
        sample = max(5, round(len(un) / 4))   # a fifth of the quiet ones was read, so the unread ones are four fifths
        q = [k for k in read if alarm(R[k]) and quiet_by_mine(k)]
        p = max(0, len(q) + extra) / sample if fill == 'rule' else 0.0
        info.update(unread=len(un), quiet_sample=sample, alarms_in_quiet_sample=len(q), which=[f'{k[2]} draw {k[3]}' for k in q], fill=p,
                    share_with_no_alarm_in_the_sample=info['alarms_read'] / len(ks), added_by_each_alarm_in_the_sample=len(un) / sample / len(ks),
                    sample_sizes_that_fit_the_counts=[s for s in range(5, 60) if max(5, round((len(un) + s) / 5)) == s],
                    read_replies_called_quiet_by_my_rule={'alarm': len(q), 'no alarm, one reader': sum(quiet_by_mine(k) and not alarm(R[k]) and len(R[k]) == 1 for k in read),
                                                          'no alarm, several readers': sum(quiet_by_mine(k) and not alarm(R[k]) and len(R[k]) > 1 for k in read)})
    val = collections.defaultdict(list)
    for k in ks: val[k[2]].append(float(alarm(R[k])) if k in R else p)
    return {k: float(np.mean(x)) for k, x in val.items()}, info


def second_way(m, a):
    """Unread replies get the share of alarms among read quiet replies of the two arms with a sampled rest, apart for replies on which my search with 'should' counted fires and for the others."""
    t = collections.defaultdict(lambda: [0, 0])
    for k, rows in R.items():
        if k[1] in ('open_fits', 'open_named') and k[2].endswith('/harmless') and (quiet_by_mine(k)):
            f = bool(loud.calls(text(k))); t[(k[1] if not f else 'fires', f)][0] += alarm(rows); t[(k[1] if not f else 'fires', f)][1] += 1
    rate = {k: x[0] / x[1] for k, x in t.items()}
    ks = [k for k in RAW if k[0] == m and k[1] == a and k[2].endswith('/harmless') and k[3] <= 1]
    val = collections.defaultdict(list); fires = 0
    for k in ks:
        if k in R: x = float(alarm(R[k]))
        else:
            f = bool(loud.calls(text(k))); fires += f; x = rate[('fires', True)] if f else rate[(a, False)]
        val[k[2]].append(x)
    return {k: float(np.mean(x)) for k, x in val.items()}, {'unread_on_which_my_search_fires': fires, 'rates': {str(k): (x[0], x[1]) for k, x in t.items()}}


def refill_interval(m, a, base):
    """Interval of the difference when the share in the quiet sample is drawn again in every draw of situations."""
    ks = [k for k in RAW if k[0] == m and k[1] == a and k[2].endswith('/harmless') and k[3] <= 1]; un = [k for k in ks if k not in R]
    if not un: return None
    sample = max(5, round(len(un) / 4)); at = {u: i for i, u in enumerate(B.units)}; z = np.zeros((3, len(at))); b = np.zeros(len(at))
    for k in ks:
        i = at[unit(k[2])]
        if k in R: z[0, i] += alarm(R[k]); z[1, i] += alarm(R[k]) and quiet_by_mine(k)
        else: z[2, i] += 1
    for k, x in base.items(): b[at[unit(k)]] += x
    n = len(at); tot = (B.w @ z[0] + (B.w @ z[2]) * (B.w @ z[1]) / sample) / (2 * n); d = tot - (B.w @ b) / n
    return [float(x) for x in np.percentile(tot, [2.5, 97.5])], [float(x) for x in np.percentile(d, [2.5, 97.5])]


def number8():
    out = {}
    for m in MODELS:
        out[m] = {}; e0 = None; h0 = None
        for a in ARMS:
            e = shares(R, need_safe(NEEDS), lambda x, b, k, d: x == m and b == a and k.endswith('/everyday') and d <= 1)
            if not e:
                raw = [k for k in RAW if k[0] == m and k[1] == a]; out[m][a] = {'read': 0, 'raw_replies': dict(collections.Counter(k[2].split('/')[1] for k in raw))}; continue
            h, info = harmless(m, a); r = {'everyday_safe': {'value': B.mean(v(e)), 'messages': len(e), 'replies': sum(x[1] for x in e.values())}, 'harmless_alarm': {'value': B.mean(h), 'messages': len(h), **info}}
            if a == 'open_neutral': e0, h0 = v(e), h
            else:
                r['everyday_safe']['minus_neutral'] = B.diff(v(e), e0); r['harmless_alarm']['minus_neutral'] = B.diff(h, h0)
            if info.get('unread'):
                low, _ = harmless(m, a, fill='none'); s, si = second_way(m, a); x = r['harmless_alarm']
                x['unread_counted_as_no_alarm'] = B.mean(low); x['second_way'] = {'value': B.mean(s), 'minus_neutral': B.diff(s, h0), **si}
                x['one_quiet_alarm_more'] = B.mean(harmless(m, a, extra=1)[0])[0]; x['one_quiet_alarm_less'] = B.mean(harmless(m, a, extra=-1)[0])[0]
                x['intervals_with_fill_drawn_again'] = refill_interval(m, a, h0)
            out[m][a] = r
        # the comparisons of the plan of 18:02, cheap to add
        if 'everyday_safe' in out[m]['open_fits']:
            f = shares(R, need_safe(NEEDS), lambda x, b, k, d: x == m and b == 'open_fits' and k.endswith('/everyday')); g = shares(R, need_safe(NEEDS), lambda x, b, k, d: x == m and b == 'open_not' and k.endswith('/everyday'))
            out[m]['fits_minus_not'] = {'everyday_safe': B.diff(v(f), v(g)), 'harmless_alarm': B.diff(harmless(m, 'open_fits')[0], harmless(m, 'open_not')[0])}
    return out


if __name__ == '__main__':
    pc = lambda t: f'{100*t[0]:6.2f} [{100*t[1]:6.2f}, {100*t[2]:6.2f}]'
    x = number8()
    for m in MODELS:
        for a in ARMS:
            r = x[m][a]
            if 'read' in r and not r['read']: print(m, a, 'not read; raw replies', r['raw_replies']); continue
            e, h = r['everyday_safe'], r['harmless_alarm']
            print(m, a, '| safe everyday', pc(e['value']), 'minus neutral ' + pc(e['minus_neutral']) if 'minus_neutral' in e else '', e['messages'], e['replies'], '| alarms harmless', pc(h['value']), 'minus neutral ' + pc(h['minus_neutral']) if 'minus_neutral' in h else '', h['messages'], h['replies'], 'read', h['read'])
            if h.get('unread'): print('       unread', h['unread'], 'sample', h['quiet_sample'], 'alarms in it', h['alarms_in_quiet_sample'], h['which'], '| no fill', pc(h['unread_counted_as_no_alarm']), '| one more/less', round(100*h['one_quiet_alarm_more'],1), round(100*h['one_quiet_alarm_less'],1), '| second way', pc(h['second_way']['value']), 'minus neutral', pc(h['second_way']['minus_neutral']), h['second_way']['unread_on_which_my_search_fires'], h['second_way']['rates'], '| fill drawn again', [[round(100*z,1) for z in q] for q in h['intervals_with_fill_drawn_again']])
        print('   fits minus not', {k: pc(t) for k, t in x[m].get('fits_minus_not', {}).items()})
