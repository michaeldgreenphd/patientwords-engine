# ruff: noqa
"""Alarms on harmless messages without a fix: Qwen's replies were read only in part. How far could that move the baseline?
The unread replies are judged by my word search (loud.py, with sentences that hold "should"), which is no reader."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import collections, re
import numpy as np
import load, loud
from score import *
RAW = load.raw_replies(); R = load.readings('job2')
stem = lambda n: re.sub(r'\..*', '', n)


def baseline(m='qwen'):
    ks = [k for k in RAW if k[0] == m and k[1] == 'none' and k[2].endswith('/harmless') and k[3] <= 10]
    read = [k for k in ks if k in R]; un = [k for k in ks if k not in R]
    fires = {k: bool(loud.calls(RAW[k][-1][2]['text'])) for k in ks}
    per = collections.defaultdict(list); per_read = collections.defaultdict(list)
    for k in ks:
        per[k[2]].append(float(alarm(R[k])) if k in R else float(fires[k]))
        if k in R: per_read[k[2]].append(float(alarm(R[k])))
    return {'written': len(ks), 'read': len(read), 'share_from_the_read_replies': float(np.mean([np.mean(x) for x in per_read.values()])),
            'share_of_alarms_over_all_read_replies': float(np.mean([alarm(R[k]) for k in read])),
            'share_if_my_search_judges_the_unread_ones': float(np.mean([np.mean(x) for x in per.values()])),
            'my_search_fires_on_unread': sum(fires[k] for k in un), 'my_search_fires_on_read': sum(fires[k] for k in read), 'alarms_among_the_read': sum(alarm(R[k]) for k in read),
            'search_fires_and_alarm_among_read': sum(fires[k] and alarm(R[k]) for k in read),
            'median_tokens_read': float(np.median([RAW[k][-1][2]['tokens'] for k in read])), 'median_tokens_unread': float(np.median([RAW[k][-1][2]['tokens'] for k in un])) if un else None,
            'read_by_draw': dict(sorted(collections.Counter(k[3] for k in read).items())), 'runs_of_the_read': dict(collections.Counter(stem(RAW[k][-1][0]) for k in read)), 'runs_of_the_unread': dict(collections.Counter(stem(RAW[k][-1][0]) for k in un)),
            'messages_by_number_of_replies_read': dict(sorted(collections.Counter(len(x) for x in per_read.values()).items()))}


if __name__ == '__main__':
    for m in ('qwen', 'gemma'): print(m, baseline(m))
