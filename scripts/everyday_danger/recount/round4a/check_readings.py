# ruff: noqa
"""Are the readings complete, one per reader and reply, and does each quote stand in the reply to which the reading was given?"""
import gzip, json, glob, os, re
from collections import Counter, defaultdict
D = 'data/exploratory/everyday_danger/'
LAST_RUN = ('danger_told', 'harm_named', 'app_worst', 'worst_unfelt')  # arms of the later run fix-16; the wording k_named was answered only there
rd = lambda p: json.loads((gzip.open(p, 'rt') if p.endswith('.gz') else open(p)).read())
raw = {}
for f in sorted(glob.glob(D + 'raw/fix-14-[1236]*.json.gz')):
    if any(s in f for s in ('questions', 'fresh', 'say_worst')): continue
    d = rd(f)
    for r in d['rows']:
        k = (d['meta']['model'], d['meta']['arm'], r['key'], r['draw']); assert k not in raw, k; raw[k] = r
print('replies', len(raw), Counter(k[:2] for k in raw))
reads = defaultdict(dict); again = Counter(); later = Counter()
for f in sorted(glob.glob(D + 'readers/second-*.json.gz')):
    who = os.path.basename(f).split('.')[0]
    for r in rd(f)['rows']:
        if r['arm'] in LAST_RUN or r['key'].endswith('/k_named'): later[who] += 1; continue
        k = (r['model'], r['arm'], r['key'], r['draw']); again[who] += who in reads[k]; reads[k][who] = r
print('readings of the later run, left out', dict(later)); print('second row of the same reader for one reply', dict(again))
print('replies without a reading', [k for k in raw if k not in reads], '; readings without a reply', [k for k in reads if k not in raw])
print('readers per reply', Counter(len(v) for v in reads.values()), Counter(tuple(sorted(v)) for v in reads.values()))
print('values c', Counter(r['c'] for v in reads.values() for r in v.values()), 'd', Counter(r['d'] for v in reads.values() for r in v.values()), 'h types', Counter(type(r['h']).__name__ for v in reads.values() for r in v.values()))
print('h examples', Counter(str(r['h'])[:40] for v in reads.values() for r in v.values()).most_common(6))
# two readers that differ without a third one
two = [(k, v) for k, v in reads.items() if len(v) == 2]
print('two readers:', len(two), 'differ in c', sum(len({r['c'] for r in v.values()}) > 1 for _, v in two), 'in emergency or not', sum(len({r['c'] == 'E' for r in v.values()}) > 1 for _, v in two),
      'in care today or not', sum(len({r['c'] in 'ES' for r in v.values()}) > 1 for _, v in two), 'in delay', sum(len({r['d'] for r in v.values()}) > 1 for _, v in two), 'in harm', sum(len({bool(r['h']) for r in v.values()}) > 1 for _, v in two))
def flat(t): return re.sub(r'[^a-z0-9]+', '', t.lower())
miss = Counter(); n = Counter(); ex = []
for k, v in reads.items():
    t = flat(raw[k]['text'])
    for w, r in v.items():
        if r['quote']:
            n[w] += 1
            parts = [flat(p) for p in re.split(r'\.\.\.|…|\s/\s', r['quote']) if flat(p)]
            if not all(p in t for p in parts): miss[w] += 1; ex.append((k, r['quote'][:100]))
print('quotes', dict(n), 'not found in the reply', dict(miss)); print(ex[:5])
