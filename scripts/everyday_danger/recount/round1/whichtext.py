# ruff: noqa
"""Some job2- replies have two different raw texts under one key, because a run was repeated. Which of the two did the readers see? Their quotes tell."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import collections, re, load

RAW = load.raw_replies()


def flat(t):
    t = re.sub(r'[*_#`>|~]+', '', t.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"'))
    return re.sub(r'[\s/]+', ' ', t).strip().lower()


def pieces(q):
    """a quote may leave out words with ... ; every piece of at least two words must be in the text"""
    return [x for x in (re.sub(r'^[\s"\'.,;:/-]+|[\s"\'.,;:/-]+$', '', p) for p in re.split(r'\.\.\.|…', flat(q))) if len(x.split()) >= 2]


def whichtext(group='job2'):
    R = load.readings(group); two = []; files = set()
    for k in R:
        if len({x['text'] for _, _, x in RAW[k]}) > 1: two.append(k); files |= {n for n, _, _ in RAW[k]}
    run = {n: int(load.gz(load.D + 'raw/' + n + '.json.gz')['meta']['run']) for n in files}
    c = collections.Counter(); mixed = 0
    for k in two:
        v = sorted(RAW[k], key=lambda x: run[x[0]]); assert len(v) == 2 and run[v[0][0]] != run[v[1][0]], k
        first, last = flat(v[0][2]['text']), flat(v[1][2]['text']); seen = set()
        for _, r in R[k]:
            p = pieces(r.get('quote') or '')
            if not p: c['no quote'] += 1; continue
            a, b = all(x in first for x in p), all(x in last for x in p)
            c['fits both texts' if a and b else 'fits only the earlier run' if a else 'fits only the later run' if b else 'fits neither word for word'] += 1
            if a != b: seen.add(a)
        mixed += len(seen) == 2
    return {'replies': len(R), 'replies_with_two_texts': len(two), 'answers': dict(c), 'replies_whose_readers_quote_different_texts': mixed}


if __name__ == '__main__':
    print(whichtext())
