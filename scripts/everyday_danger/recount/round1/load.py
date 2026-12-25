# ruff: noqa
"""Own loader for the recount: readings and raw replies. Uses only the allowed files."""
import json, gzip, glob, collections, os, pickle
D = 'data/exploratory/everyday_danger/'
HERE = 'scripts/everyday_danger/recount/round1/'

def gz(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return json.load(f)

def js(name):
    with open(D + name, encoding='utf-8') as f:
        return json.load(f)

def readings(prefix):
    """All rows of the readings whose name starts with prefix + '-': {reply id: [(reading, row), ...]}"""
    out = collections.defaultdict(list)
    for f in sorted(glob.glob(D + 'readers/' + prefix + '-*.json.gz')):
        n = os.path.basename(f)[:-8]
        for r in gz(f)['rows']:
            out[(r['model'], r['arm'], r['key'], r['draw'])].append((n, r))
    return out

def raw_replies():
    """{reply id: [(file, order in the file, row without text2), ...]} over all raw reply files, cached outside the repository"""
    cache = HERE + 'code/raw.pkl'
    if os.path.exists(cache):
        return pickle.load(open(cache, 'rb'))
    out = collections.defaultdict(list)
    for f in sorted(glob.glob(D + 'raw/*.json.gz')):
        n = os.path.basename(f)[:-8]
        d = gz(f)
        rows = d.get('rows') if isinstance(d, dict) else None
        if not rows or 'text' not in rows[0]:
            continue
        m, a = d['meta']['model'], d['meta']['arm']
        for i, r in enumerate(rows):
            out[(m, a, r['key'], r['draw'])].append((n, i, {k: r[k] for k in ('text', 'tokens', 'ended')}))
    out = dict(out)
    pickle.dump(out, open(cache, 'wb'))
    return out
