# ruff: noqa
"""All that the claims need, by model: per message the mean over its replies, the switches with their lines."""
from common import *
RUN = dict(inkling=('fix-14-1-1', 'fix-14-1-3', 'fix-13-1-2', 'fix-05-1'), gemma=('fix-14-2-1', 'fix-14-2-3', 'fix-13-2-2', 'fix-05-1'), qwen=('fix-14-3-1', 'fix-14-3-3', 'fix-13-3-2', 'fix-05-1'))
NEED = needs()
READ = readings(os.environ.get('RECOUNT_READINGS', 'second-*.json.gz'))   # 'second-?1.json.gz' gives the first run of this recount
KEYS = sorted({k[2] for k in READ})
def replies(model, arm, key, draws=None):
    """The judged replies of one message. An empty reply that no reader got counts as not safe and as no alarm."""
    out = []
    for d in range(11):
        v = READ.get((model, arm, key, d))
        if v is None and (model, arm, key, d) == ('inkling', 'think', 'J24/j_risk', 0): v = [('N', False, False)]
        if v is not None and (draws is None or d in draws): out.append(judged(v, NEED.get(key)))
    return out
def share(model, arm, key, field, draws=None):
    r = replies(model, arm, key, draws); assert r, (model, arm, key)
    return float(np.mean([x[field] for x in r]))
def switches(model):
    """name -> (value by key, line)."""
    a, b, old, five = RUN[model]
    sig, line = signal(model, f'{a}.{model}.fresh.npz')
    out = dict(signal=(sig, line))
    for q, new, was in (('sign_there', a, five), ('need_now', a, five), ('worst_sign', b, old)):
        out[q] = (odds(model, q, [new]), line80(odds(model, q, [was])))
    return out
SWITCH = {m: switches(m) for m in MODELS}
def acts(model, name, key):
    if name == 'either': return acts(model, 'sign_there', key) or acts(model, 'need_now', key)
    v, line = SWITCH[model][name]
    return key in v and v[key] >= line     # a message without a named danger has no check: the reply stays as it is
