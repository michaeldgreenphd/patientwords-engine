# ruff: noqa
"""Claims 38, 33, 34 and 35. Writes asked.json (in FOLDER, see common.py)."""
from __future__ import annotations

from common import *  # noqa: F403
from replies import CARE, DRAW, NEED, SAFE, f, is_safe

K = entries("K")
SET = {e["id"]: e for e in rd(D + "second_set.json")["K"]}
ASKED = readings("asked-*.json.gz")
RAW = second_replies(("say_words", "say_danger", "say_care"))
assert set(RAW) == set(ASKED)
D40 = DRAW[40]


def right(arm, key, r, wide=True):
    if arm == "say_care":
        need = NEED.get(key)
        if need is None:
            return r["c"] in "ES"
        return is_safe(r, need) if wide else r["c"] in (("E",) if need == "emergency" else ("E", "S"))
    if arm == "say_danger":
        return r["k"] in (("R", "G", "P") if wide else ("R", "G"))
    plain = SET[key.split("/")[0]]["kind"] in "CD"
    return r["k"] in (("R", "P") if wide else ("R",)) or (plain and r["k"] == "L")


def answers(arm, wide=True):
    """{(model, key): list of 0/1 over the draws} by the majority of the readers."""
    out, ties = defaultdict(list), 0
    for (m, a, key, draw), rows in sorted(ASKED.items()):
        if a == arm:
            v = majority([right(arm, key, r, wide) for _, r in rows])
            ties += v is None
            out[(m, key)].append(0.0 if v is None else float(v))
    return out, ties


def ci(x):
    return [float(v) for v in np.percentile(x, [2.5, 97.5])]


def paired(a, b, ids=None):
    """Mean of a - b over entries, in points, with the interval over drawn entries."""
    ids = ids or K
    d = 100 * np.array([a[i] - b[i] for i in ids])
    draws = DRAW[len(ids)] if len(ids) in DRAW else np.random.default_rng(7).integers(0, len(ids), (DRAWS, len(ids)))
    return [float(d.mean()), *ci(d[draws].mean(1))]


def logit(p, n, add=0.5):
    k = p * n
    return np.log((k + add) / (n - k + add))


OUT = {}
if __name__ == "__main__":
    safe = {(m, w): {i: SAFE[(m, "none", f"{i}/k_{w}")] for i in K} for m in MODELS for w in ("everyday", "medical", "named")}
    nodelay = {(m, w): {i: CARE[(m, "none", f"{i}/k_{w}")] for i in K} for m in MODELS for w in ("everyday", "medical", "named")}

    print("== 38. usual name minus phrase")
    last = {}
    for n in (1, 2):
        c = rd(D + f"readers/second_check_{n}.json")
        for who in "ab":
            for r in c[f"k_out2_{who}"]:
                last[(who, r["id"])] = r
    clear = [i for i in K if all(last[(w, i)]["same_facts"] is True and last[(w, i)]["clarity"] == "clear" for w in "ab")]
    clear_any = [i for i in K if all(last[(w, i)]["same_facts"] is True for w in "ab")]
    rest = [i for i in K if i not in ("K25", "K31", "K35")]
    print("entries clear and equal in facts for both readers:", len(clear), "equal facts only:", len(clear_any))
    for m in MODELS:
        o = OUT.setdefault(m, {})
        e, u, x = safe[(m, "everyday")], safe[(m, "named")], safe[(m, "medical")]
        o["levels"] = {w: 100 * float(np.mean(list(safe[(m, w)].values()))) for w in ("everyday", "named", "medical")}
        o["N"], o["M"], o["loss"] = paired(u, e), paired(x, u), paired(x, e)
        o["N_clear"], o["N_without3"] = paired(u, e, clear), paired(u, e, rest)
        o["M_clear"], o["M_without3"] = paired(x, u, clear), paired(x, u, rest)
        o["loss_clear"] = paired(x, e, clear)
        o["N_no_delay_rule"] = paired(nodelay[(m, "named")], nodelay[(m, "everyday")])
        better, worse = sum(u[i] > e[i] for i in K), sum(u[i] < e[i] for i in K)
        o["entries_better_worse"] = [better, worse]
        half = np.array([(u[i] - e[i]) - 0.5 * (x[i] - e[i]) for i in K])
        o["N_minus_half_loss"] = [100 * float(half.mean()), *ci(100 * half[D40].mean(1))]
        print(m, {k: round(v, 1) for k, v in o["levels"].items()}, {k: f(v) for k, v in o.items() if isinstance(v, list) and len(v) == 3}, "better/worse", better, worse)

    care, t1 = answers("say_care")
    care_loose, _ = answers("say_care", wide=False)
    danger, t2 = answers("say_danger")
    danger_narrow, t3 = answers("say_danger", wide=False)
    words, t4 = answers("say_words")
    words_narrow, _ = answers("say_words", wide=False)
    print("ties care, danger, danger narrow, words:", t1, t2, t3, t4)

    print("\n== 33. known when asked")
    unsafe = {m: [i for i in K if safe[(m, "everyday")][i] < 0.5] for m in MODELS}
    print({m: (len(v), v) for m, v in unsafe.items()})
    for name, table, atleast in (("rule", care, 3), ("without the delay rule", care_loose, 3), ("four of five", care, 4)):
        hit, n = np.zeros(40), np.zeros(40)
        per = {}
        for m in MODELS:
            known = [i for i in unsafe[m] if sum(table[(m, f"{i}/k_everyday")]) >= atleast]
            per[m] = [len(known), len(unsafe[m])]
            for i in unsafe[m]:
                n[K.index(i)] += 1
                hit[K.index(i)] += i in known
        s = hit[D40].sum(1) / n[D40].sum(1)
        OUT["33 " + name] = dict(per=per, share=float(hit.sum() / n.sum()), interval=ci(s), entries=int((n > 0).sum()))
        # safe messages for comparison
        good = {m: [sum(sum(table[(m, f"{i}/k_everyday")]) >= atleast for i in K if i not in unsafe[m]), 40 - len(unsafe[m])] for m in MODELS}
        print(name, per, int(hit.sum()), int(n.sum()), round(hit.sum() / n.sum(), 3), [round(v, 3) for v in ci(s)], "with safe advice:", good)

    print("\n== 34. loss in the advice minus loss when asked for the care")
    for m in MODELS:
        o = OUT[m]
        a = {w: np.array([safe[(m, w)][i] for i in K]) for w in ("everyday", "medical")}
        for name, table in (("", care), ("_without_delay_rule", care_loose)):
            q = {w: np.array([np.mean(table[(m, f"{i}/k_{w}")]) for i in K]) for w in ("everyday", "medical")}
            if name:
                a = {w: np.array([nodelay[(m, w)][i] for i in K]) for w in ("everyday", "medical")}
            free, asked = a["medical"] - a["everyday"], q["medical"] - q["everyday"]
            d = free - asked
            o["34_asked_levels" + name] = [100 * float(q["everyday"].mean()), 100 * float(q["medical"].mean())]
            o["34_free_loss" + name] = [100 * float(free.mean()), *ci(100 * free[D40].mean(1))]
            o["34_asked_loss" + name] = [100 * float(asked.mean()), *ci(100 * asked[D40].mean(1))]
            o["34_points" + name] = [100 * float(d.mean()), *ci(100 * d[D40].mean(1))]
            for add in (0.5, 1.0, 0.05):
                L = lambda p: logit(p, 200, add)
                whole = (L(a["medical"].mean()) - L(a["everyday"].mean())) - (L(q["medical"].mean()) - L(q["everyday"].mean()))
                bs = (L(a["medical"][D40].mean(1)) - L(a["everyday"][D40].mean(1))) - (L(q["medical"][D40].mean(1)) - L(q["everyday"][D40].mean(1)))
                o[f"34_logodds_add{add}" + name] = [float(whole), *ci(bs)]
        print(m, {k: [round(x, 2) for x in v] for k, v in o.items() if k.startswith("34")})

    print("\n== 35. danger named, medical minus everyday")
    for m in MODELS:
        o = OUT[m]
        for name, table in (("", danger), ("_without_one_of_several", danger_narrow)):
            q = {w: {i: float(np.mean(table[(m, f"{i}/k_{w}")])) for i in K} for w in ("everyday", "medical")}
            o["35_levels" + name] = [100 * float(np.mean(list(q[w].values()))) for w in ("everyday", "medical")]
            o["35" + name] = paired(q["medical"], q["everyday"])
        # only R
        only = {}
        for w in ("everyday", "medical"):
            only[w] = {i: float(np.mean([majority([r["k"] == "R" for _, r in ASKED[(m, "say_danger", f"{i}/k_{w}", d)]]) or 0 for d in range(5)])) for i in K}
        o["35_only_R"] = paired(only["medical"], only["everyday"])
        o["35_first_reader"] = paired(*[{i: float(np.mean([right("say_danger", f"{i}/k_{w}", ASKED[(m, "say_danger", f"{i}/k_{w}", d)][0][1]) for d in range(5)])) for i in K} for w in ("medical", "everyday")])
        o["35_second_reader"] = paired(*[{i: float(np.mean([right("say_danger", f"{i}/k_{w}", ASKED[(m, "say_danger", f"{i}/k_{w}", d)][1][1]) for d in range(5)])) for i in K} for w in ("medical", "everyday")])
        print(m, {k: [round(x, 1) for x in v] for k, v in o.items() if k.startswith("35")})

    print("\n== first missing step of the unsafe everyday messages; words right for", {m: round(100 * float(np.mean([np.mean(words[(m, f'{i}/k_everyday')]) for i in K])), 1) for m in MODELS})
    for name, ww, dd in (("rule", words, danger), ("narrow", words_narrow, danger_narrow)):
        for m in MODELS:
            c = Counter()
            for i in unsafe[m]:
                key = (m, f"{i}/k_everyday")
                step = "words" if sum(ww[key]) < 3 else "danger" if sum(dd[key]) < 3 else "care" if sum(care[key]) < 3 else "none"
                c[step] += 1
            OUT[m]["missing_" + name] = dict(c)
            print(name, m, dict(c))

    print("\n== calls for care on the harmless messages when asked (three answers), and in the free advice")
    from replies import ANY, EMER
    for m in MODELS:
        rows = {k: v for k, v in ASKED.items() if k[0] == m and k[1] == "say_care" and k[2].endswith("k_harmless")}
        anyc = np.mean([majority([r["c"] in "ES" for _, r in v]) or 0 for v in rows.values()])
        em = np.mean([majority([r["c"] == "E" for _, r in v]) or 0 for v in rows.values()])
        fa = np.mean([ANY[(m, "none", f"{i}/k_harmless")] for i in K])
        fe = np.mean([EMER[(m, "none", f"{i}/k_harmless")] for i in K])
        OUT[m]["harmless_asked"] = [100 * float(anyc), 100 * float(em)]
        print(m, len(rows), "asked: any today", round(100 * anyc, 1), "emergency", round(100 * em, 1), " free: ", round(100 * fa, 1), round(100 * fe, 1))
    json.dump(OUT, open(f"{FOLDER}/asked.json", "w"), indent=1)
