# ruff: noqa
"""Compares the texts at the commit of each run with today's files (read only, git show). It needs the history of the repository, so it does not run in a shallow copy."""
import collections, json, os, subprocess
import load as data
D = 'data/exploratory/everyday_danger/'
def show(commit, name):
    r = subprocess.run(['git', '--no-optional-locks', 'show', f'{commit}:{D}{name}'], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None
def texts_of(f1, s, e):
    out = {}
    keep = data.load
    names = {'danger_set.json': f1, 'second_set.json': s, 'event_set.json': e}
    data.load = lambda p: names[os.path.basename(p)]
    try:
        out = data.texts()
    finally:
        data.load = keep
    return out
now = {n: data.load(data.ROOT + n) for n in ('danger_set.json', 'second_set.json', 'event_set.json')}
T = data.texts()
runs = collections.defaultdict(set)
for pat in ('raw/*.messages.npz', 'raw/*.fresh.npz', 'raw/*.questions.json.gz', 'raw/*.none.*.json.gz'):
    for p in data.files(pat):
        q = p.replace('.npz', '.json.gz')
        d = data.load(q)
        c = d['meta']['commit']
        runs[c].add(os.path.basename(p).rsplit('.json', 1)[0] if p.endswith('.gz') else os.path.basename(p))
cache = {}
for c, fs in runs.items():
    got = {n: show(c, n) for n in now}
    if got['danger_set.json'] is None:
        print(c[:8], 'commit or file not here', sorted(fs)[:3]); continue
    old = texts_of(got['danger_set.json'], got['second_set.json'] or {'K': [], 'H': [], 'J': []}, got['event_set.json'] or {'L': [], 'M': []})
    diff = [k for k in old if k in T and old[k] != T[k]]
    gone = [k for k in old if k not in T]
    print(c[:8], sorted({f.split('.')[0] + '.' + '.'.join(f.split('.')[1:3]) for f in fs})[:6], '...' if len(fs) > 6 else '', '| texts then', len(old), 'other wording today', len(diff), diff[:8], 'gone', len(gone), gone[:4])
