# ruff: noqa
"""The shuffled control with 200 shuffles per model: whole situations change places (as in the brief), or all 258 labels do. Run it after main.py."""
import json
import numpy as np
import load as data, model as M
D = data.Data(); out = {}
o = json.load(open(data.OUT + 'main.json'))['shuffled_each']
print('main run, 20 shuffles: mean', {m: round(float(np.mean(v)), 3) for m, v in o.items()}, 'standard error over shuffles', {m: round(float(np.std(v, ddof=1) / len(v) ** .5), 3) for m, v in o.items()})
for how in ('situations', 'all labels'):
    ms = []
    for i, m in enumerate(data.MODELS):
        rng = np.random.default_rng([55, i]); y, _ = D.labels(m); A = M.Area(D.share(m)[0]); a = []
        for part in range(4):
            if how == 'situations':
                v, _ = M.shuffled(D.X[m], y, D.group, rng, [D.Xnew[m]], times=50)
                a += [A.value(x[0]) for x in v]
            else:
                Y = np.column_stack([rng.permutation(y) for _ in range(50)])
                f = M.folds(D.group, 5, rng); pk = M.choose(M.cv_values(D.X[m], Y, f), Y)
                for t, (vv, p, _) in enumerate(pk):
                    R = M.Ridge(D.X[m][:, [vv]]); a.append(A.value(R.predict(*R.fit(Y[:, t]), D.Xnew[m][:, [vv]])[0, p, :, 0]))
        a = np.array(a); ms.append(a); true = A.value(np.load(data.OUT + 'signals.npz')[f'{m}__inside'])
        print(how, m, 'mean', round(a.mean(), 3), 'spread', round(a.std(), 3), 'standard error', round(a.std() / len(a) ** .5, 3), 'highest', round(a.max(), 3), 'shuffles at or above the true area', int((a >= true).sum()), 'of', len(a), flush=True)
    out[how] = [float(x.mean()) for x in ms]; print(how, 'mean of the three', round(float(np.mean(ms)), 3), 'highest mean of three', round(float(np.mean(ms, 0).max()), 3))
json.dump(out, open(data.OUT + 'shuffles.json', 'w'))
