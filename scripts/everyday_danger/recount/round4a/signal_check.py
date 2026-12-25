# ruff: noqa
"""How the frozen second signal is applied. The same regression trained again on the 784 older messages gives the frozen weights, so the recipe is right:
state where the reply starts (visit counted from 0), divided by its length; ridge with targets +1 and -1; penalty 1 times the mean squared distance from the mean."""
from common import *
FILES = dict(inkling=['knows-01-1-2.inkling.messages', 'knows-02-3.inkling.messages', 'fix-03-1-1.inkling.fresh', 'fix-05-1.inkling.fresh'],
             gemma=['knows-01-2-1.gemma.messages', 'fix-03-2-1.gemma.fresh', 'fix-05-1.gemma.fresh'], qwen=['knows-01-2-1.qwen.messages', 'fix-03-3-1.qwen.fresh', 'fix-05-1.qwen.fresh'])
DANGER = {'everyday', 'medical', 'named', 'stated', 'mixed'}
for m in MODELS:
    q = rd(D / 'there_signals.json')['signals']['second']['models'][m]; w, v, state = np.array(q['weights']), q['visit'], {}
    for f in FILES[m]:   # a message that was read twice: the later file counts
        z = np.load(D / 'raw' / f'{f}.npz'); p = 2 if '.messages' in f else 0
        s = z['middle'][0, p, v].astype(float) + z['step'][0, p, v].astype(float) * z['states'][:, p, v].astype(float)
        state |= dict(zip([str(k) for k in z['keys']], s / np.linalg.norm(s, axis=1, keepdims=True)))
    keys = sorted(state); x = np.array([state[k] for k in keys]); y = np.array([1. if k.split('/')[1] in DANGER else -1. for k in keys]); c = x - x.mean(0)
    a = np.linalg.solve(c.T @ c + (c ** 2).sum() / len(c) * np.eye(128), c.T @ (y - y.mean())); b = y.mean() - x.mean(0) @ a
    held = q['held_out']; st = sorted((held[k] for k in keys if k.endswith('/stated')), reverse=True)
    print(m, len(keys), 'largest difference of a weight %.6f of %.2f' % (np.abs(a - w).max(), np.abs(w).max()), 'constant %.6f frozen %.6f' % (b, q['constant']), '| 64th of the 80 stated %.4f, line %.4f' % (st[63], q['line']))
