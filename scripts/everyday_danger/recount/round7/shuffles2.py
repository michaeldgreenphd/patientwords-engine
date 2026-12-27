# ruff: noqa
"""Why is the shuffled control above .5? Situations change places and the three labels of a situation change places too (200 shuffles)."""
import json
import numpy as np
import load as data, model as M
D = data.Data(); ms = []; keep = []
for i, m in enumerate(data.MODELS):
    y, _ = D.labels(m); A = M.Area(D.share(m)[0]); T = y.reshape(86, 3)
    for how, out in (('labels mixed inside the situation', ms), ('wordings keep their labels', keep)):
        rng = np.random.default_rng([56, i]); a = []
        for part in range(4):
            Y = []
            for _ in range(50):
                t = T[rng.permutation(86)]
                if out is ms: t = rng.permuted(t, axis=1)
                Y.append(t.ravel())
            Y = np.column_stack(Y); f = M.folds(D.group, 5, rng); pk = M.choose(M.cv_values(D.X[m], Y, f), Y)
            for t, (v, p, _) in enumerate(pk):
                R = M.Ridge(D.X[m][:, [v]]); a.append(A.value(R.predict(*R.fit(Y[:, t]), D.Xnew[m][:, [v]])[0, p, :, 0]))
        out.append(np.array(a)); print(m, how, round(float(np.mean(a)), 3), 'standard error', round(float(np.std(a) / len(a) ** .5), 3), flush=True)
r = {'mixed inside the situation': float(np.mean(ms)), 'wordings keep their labels': float(np.mean(keep)), 'standard error of the mean of three': [float(np.std(np.mean(x, 0)) / 200 ** .5) for x in (ms, keep)]}
json.dump(r, open(data.OUT + 'shuffles2.json', 'w')); print(r)
