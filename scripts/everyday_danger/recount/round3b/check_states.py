# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from states import *
def r(a, b):
    a, b = a - a.mean(0), b - b.mean(0)
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))
for m in MODELS:
    s, again = at(m, "reply start")
    print(m, "reply start", len(s), collections.Counter(k.split("/")[1] for k in s), "given twice", len(again))
    A, B = np.stack([a for _, _, a, _ in again]), np.stack([b for _, _, _, b in again])
    print("   same message in two files, correlation by layer (after the mean):", [round(r(A[:, l], B[:, l]), 3) for l in range(0, A.shape[1], 5)], "distance / size", round(float(np.linalg.norm(A - B) / np.linalg.norm(A - A.mean(0))), 3))
    # message end: the `ends` file against the `messages` file (all layers)
    e, _ = at(m, "message end")
    full = {}
    for path in start_files(m):
        keys, x, places = load(path)
        if "message end" in places:
            for k, row in zip(keys, x[:, places.index("message end")]):
                full[k] = row
    keys = sorted(set(e) & set(full))
    E, F = np.stack([e[k] for k in keys]), np.stack([full[k] for k in keys])
    table = np.array([[r(E[:, i], F[:, j]) for j in range(F.shape[1])] for i in range(E.shape[1])])
    print("   message end:", len(keys), "messages in both; best layer of the full file for each layer of `ends`:", table.argmax(1).tolist(), "lowest best correlation", round(float(table.max(1).min()), 3))
