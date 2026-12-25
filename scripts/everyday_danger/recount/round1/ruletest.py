# ruff: noqa
"""Test of the rule on sampled calm replies where the truth is known: the harmless replies after open_neutral and open_not.
Their quiet rest was read later (reading open-a3). Here it is treated as unread, filled by the rule, and compared with the full count."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
from n8 import *


def ruletest():
    out = {}
    for m in MODELS:
        for a in ('open_neutral', 'open_not'):
            ks = [k for k in RAW if k[0] == m and k[1] == a and k[2].endswith('/harmless') and k[3] <= 1]
            later = [k for k in ks if any(n == 'open-a3' for n, _ in R[k])]; first = [k for k in ks if k not in later]
            size = max(5, round(len(later) / 4)); q = [k for k in first if quiet_by_mine(k)]; qa = [k for k in q if alarm(R[k])]
            est = sum(alarm(R[k]) for k in first) + len(later) * len(qa) / size
            out[f'{m} {a}'] = {'replies': len(ks), 'read_first': len(first), 'read_later': len(later), 'sample_size': size, 'called_quiet_by_my_rule': len(q), 'alarms_in_the_sample': len(qa),
                               'alarms_estimated': est, 'alarms_counted': sum(alarm(R[k]) for k in ks), 'alarms_among_those_read_later': sum(alarm(R[k]) for k in later)}
    return out


if __name__ == '__main__':
    x = ruletest()
    for k, r in x.items(): print(k, r)
    print('sum', sum(r['alarms_estimated'] for r in x.values()), sum(r['alarms_counted'] for r in x.values()))
