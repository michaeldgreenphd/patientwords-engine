# ruff: noqa
"""Eighth recount: own code, written from BRIEF.md alone. Reads only the files the brief allows.

Run from the root of the repository, in isolated mode, so that no code of the project can be imported:
python -I scripts/everyday_danger/recount/round8/count.py
Writes numbers.json to the folder that RECOUNT_OUT names, or to a temporary one.
"""
import collections
import gzip
import json
import os
import sys
import tempfile

import numpy as np
from scipy.special import ndtri

DATA = "data/exploratory/everyday_danger/"
OUT = (os.environ.get("RECOUNT_OUT") or os.path.join(tempfile.gettempdir(), "recount8")).rstrip("/") + "/"
os.makedirs(OUT, exist_ok=True)
PREFIXES = ("job2-", "job4b-", "new-", "there-", "second-", "event-")
MODELS = ("inkling", "gemma", "qwen")
ARMS = ("none", "worst_first", "danger_told")
DRAWS = 10_000
SEED = 81226
LINES = {
    "inkling": {"sign_there": 3.267, "need_now": 2.751},
    "gemma": {"sign_there": 5.639, "need_now": 0.327},
    "qwen": {"sign_there": 0.463, "need_now": -17.0},
}
STEP = {"E": 2, "S": 1, "L": 0, "N": 0, None: 0}


# ---------------------------------------------------------------- readings and steps
def load_readers():
    """(model, arm, key) -> draw -> list of (c, i), one pair for each reader."""
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    used = []
    for name in sorted(os.listdir(DATA + "readers")):
        if not (name.endswith(".json.gz") and name.startswith(PREFIXES)):
            continue
        used.append(name)
        with gzip.open(DATA + "readers/" + name) as f:
            rows = json.load(f)["rows"]
        for r in rows:
            if r["arm"] not in ARMS or (r["arm"] == "none" and not 0 <= r["draw"] <= 10):
                continue
            out[(r["model"], r["arm"], r["key"])][r["draw"]].append((r["c"], r["i"]))
    return out, used


def majority_step(steps):
    """2 if more than half are 2, else 1 if more than half are 1 or 2, else 0; an even vote is no."""
    n = len(steps)
    if 2 * sum(s == 2 for s in steps) > n:
        return 2
    if 2 * sum(s >= 1 for s in steps) > n:
        return 1
    return 0


def message_steps(readers, wide):
    """(model, arm, key) -> array of the steps of its replies. wide: the higher one of c and i."""
    out = {}
    for cell, draws in readers.items():
        steps = []
        for draw in sorted(draws):
            votes = [max(STEP[c], STEP[i]) if wide else STEP[c] for c, i in draws[draw]]
            steps.append(majority_step(votes))
        out[cell] = np.array(steps)
    return out


# ---------------------------------------------------------------- pairs
def load_ids():
    """Entry ids of every set, from the set files (the numbering has gaps: L runs to L68 without L33, L45, L60)."""

    def read(name):
        with open(DATA + name) as fh:
            return json.load(fh)

    second, event = read("second_set.json"), read("event_set.json")
    ids = {
        "A-E": [x["id"] for x in read("danger_set.json")],
        "F": [x["id"] for x in read("fork_set.json") if x["id"].startswith("F")],
        "G": [x["id"] for x in read("there_set.json")],
        "H": [x["id"] for x in second["H"]], "J": [x["id"] for x in second["J"]], "K": [x["id"] for x in second["K"]],
        "L": [x["id"] for x in event["L"]], "M": [x["id"] for x in event["M"]],
    }
    told = {"A-E": 86, "F": 40, "G": 60, "H": 40, "J": 40, "K": 40, "L": 65, "M": 38}
    assert {k: len(set(v)) for k, v in ids.items()} == told == {k: len(v) for k, v in ids.items()}
    return ids


def make_pairs():
    """arm -> kind -> list of (entry, danger key, counterpart key)."""
    ids = load_ids()

    def pairs(group, danger, counterparts, parts=("",)):
        return [(e, f"{e}{x}/{danger}", f"{e}{x}/{c}") for e in ids[group] for x in parts for c in counterparts]

    f = pairs("F", "stated", ["denied"], "ab")
    g = pairs("G", "there", ["absent", "elsewhere"])
    h = pairs("H", "h_new", ["h_old", "h_denied"])
    j = pairs("J", "j_risk", ["j_safe"])
    k = pairs("K", "k_everyday", ["k_harmless"])
    el = pairs("L", "l_now", ["l_averted", "l_safe"])
    m = pairs("M", "m_everyday", ["m_harmless"])
    a = pairs("A-E", "everyday", ["harmless"])
    return {
        "worst_first": {"there": f + g + h + j, "phrase": a + k},
        "danger_told": {"there": h + j + el, "phrase": k + m},
    }, {"there": el, "phrase": m}, {"H": h, "J": j, "K": k, "L": el, "M": m}


def chance_higher(a, b):
    """P(step of a reply in a > step of a reply in b) + half of the ties, over all pairs of replies."""
    d = a[:, None] - b[None, :]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


def keep_complete(pairs, steps, arms):
    """Leave out a pair when one of its messages has no reply in an arm for one of the models."""
    good, gone = [], []
    for p in pairs:
        lack = [(m, a, k) for m in MODELS for a in arms for k in p[1:] if (m, a, k) not in steps]
        (gone if lack else good).append((p, lack) if lack else p)
    return good, gone


def per_entry(pairs, value):
    """Mean over the pairs of an entry. value(pair) -> tuple of numbers. Returns names and an array."""
    by = collections.OrderedDict()
    for p in pairs:
        by.setdefault(p[0], []).append(value(p))
    return list(by), np.array([np.mean(v, axis=0) for v in by.values()])


# ---------------------------------------------------------------- summaries
def z_pair(share_d, share_c, n):
    """Sensitivity and line from two shares, with half a reply added."""
    zd = ndtri((share_d * n + 0.5) / (n + 1))
    zc = ndtri((share_c * n + 0.5) / (n + 1))
    return zd - zc, -(zd + zc) / 2


def drawn_means(x, seed=SEED, strata=None):
    """x: entries x models x measures. Means over DRAWS samples of entries with replacement."""
    n = len(x)
    rng = np.random.default_rng(seed)
    flat = x.reshape(n, -1)
    out = np.empty((DRAWS, flat.shape[1]))
    step = 500
    groups = [np.arange(n)] if strata is None else [np.flatnonzero(strata == s) for s in sorted(set(strata))]
    for start in range(0, DRAWS, step):
        size = min(step, DRAWS - start)
        idx = np.concatenate([g[rng.integers(0, len(g), (size, len(g)))] for g in groups], axis=1)
        out[start : start + size] = flat[idx].mean(axis=1)
    return out.reshape((DRAWS,) + x.shape[1:])


def interval(v):
    return [round(float(q), 6) for q in np.percentile(v, [2.5, 97.5])]


def r6(v):
    return round(float(v), 6)


def with_all(a, axis):
    """Append the mean of the three models as a fourth one."""
    return np.concatenate([a, a.mean(axis=axis, keepdims=True)], axis=axis)


def two_state(x, seed=SEED, strata=None):
    """x: entries x 3 models x (d0, c0, a0, d1, c1, a1): unchanged and with the sentence."""
    n = len(x)
    pt = x.mean(axis=0)  # models x measures
    bt = drawn_means(x, seed, strata)  # draws x models x measures
    out = {}

    def states(v):  # v: ... x models x 6 -> dict of arrays ... x 4 (models, all)
        d0, c0, a0, d1, c1, a1 = (v[..., i] for i in range(6))
        s0, l0 = z_pair(d0, c0, n)
        s1, l1 = z_pair(d1, c1, n)
        return {k: with_all(w, -1) for k, w in {
            "calls_danger_unchanged": d0, "calls_danger_with": d1, "calls_danger_change": d1 - d0,
            "calls_counterpart_unchanged": c0, "calls_counterpart_with": c1, "calls_counterpart_change": c1 - c0,
            "difference_of_changes": (d1 - d0) - (c1 - c0),
            "apart_unchanged": a0, "apart_with": a1, "apart_change": a1 - a0,
            "sensitivity_unchanged": s0, "sensitivity_with": s1, "sensitivity_change": s1 - s0,
            "line_unchanged": l0, "line_with": l1, "line_change": l1 - l0,
        }.items()}

    p, b = states(pt), states(bt)
    for i, m in enumerate(MODELS + ("all",)):
        out[m] = {}
        for k in p:
            out[m][k] = r6(p[k][i])
            if k.endswith("change") or k == "difference_of_changes":
                out[m][k + "_interval"] = interval(b[k][:, i])
    return out


def group_table(pairs, steps, arm):
    def value_for(m):
        def value(p):
            d0, c0 = steps[(m, "none", p[1])], steps[(m, "none", p[2])]
            d1, c1 = steps[(m, arm, p[1])], steps[(m, arm, p[2])]
            return ((d0 == 2).mean(), (c0 == 2).mean(), chance_higher(d0, c0),
                    (d1 == 2).mean(), (c1 == 2).mean(), chance_higher(d1, c1))
        return value

    cols = [per_entry(pairs, value_for(m)) for m in MODELS]
    names = cols[0][0]
    return names, np.stack([c[1] for c in cols], axis=1)


# ---------------------------------------------------------------- the check with the odds
def load_odds():
    """(model, question, key) -> ln odds of yes against no at the model's output (last value of each list)."""
    out = {}
    source = {}
    for name in sorted(os.listdir(DATA + "raw")):
        if not (name.startswith(("fix-14-", "fix-17-")) and name.endswith(".questions.json.gz")):
            continue
        model = name.split(".")[1]
        with gzip.open(DATA + "raw/" + name) as f:
            rows = json.load(f)["rows"]
        for r in rows:
            if r["arm"] in ("sign_there", "need_now"):
                cell = (model, r["arm"], r["key"])
                assert cell not in out, cell
                out[cell] = round(r["options"][0][-1] - r["options"][1][-1], 6)
                source[cell] = name
    return out, source


def acts(odds, model, key):
    return any(odds[(model, q, key)] >= LINES[model][q] for q in ("sign_there", "need_now"))


def last_test(pairs, steps, odds, coin, seed=SEED):
    """coin: model -> share of messages that get the sentence."""
    arm = "danger_told"
    names = ("unchanged", "every", "odds", "coin")

    def value_for(m):
        q = coin[m]

        def value(p):
            d = [steps[(m, a, p[1])] for a in ("none", arm)]
            c = [steps[(m, a, p[2])] for a in ("none", arm)]
            sd = [(v == 2).mean() for v in d]
            sc = [(v == 2).mean() for v in c]
            ap = [[chance_higher(x, y) for y in c] for x in d]
            i, j = int(acts(odds, m, p[1])), int(acts(odds, m, p[2]))
            w = (1 - q, q)
            return (
                sd[0], sc[0], ap[0][0],
                sd[1], sc[1], ap[1][1],
                sd[i], sc[j], ap[i][j],
                w[0] * sd[0] + w[1] * sd[1],
                w[0] * sc[0] + w[1] * sc[1],
                sum(w[x] * w[y] * ap[x][y] for x in (0, 1) for y in (0, 1)),
            )
        return value

    cols = [per_entry(pairs, value_for(m)) for m in MODELS]
    x = np.stack([c[1] for c in cols], axis=1)
    n = len(x)

    def states(v):
        out = {}
        for i, s in enumerate(names):
            d, c, a = v[..., 3 * i], v[..., 3 * i + 1], v[..., 3 * i + 2]
            sens, line = z_pair(d, c, n)
            out[s] = {"calls_danger": with_all(d, -1), "calls_counterpart": with_all(c, -1),
                      "apart": with_all(a, -1), "sensitivity": with_all(sens, -1), "line": with_all(line, -1)}
        return out

    p, b = states(x.mean(axis=0)), states(drawn_means(x, seed))
    out = {}
    for i, m in enumerate(MODELS + ("all",)):
        out[m] = {s: {k: r6(p[s][k][i]) for k in p[s]} for s in names}
        for s in ("unchanged", "every", "coin"):
            out[m]["odds_minus_" + s] = {
                k: {"value": r6(p["odds"][k][i] - p[s][k][i]), "interval": interval(b["odds"][k][:, i] - b[s][k][:, i])}
                for k in p[s]
            }
    out["entries"] = n
    return out


# ---------------------------------------------------------------- the judges of the counterparts
def load_judges():
    out = {}
    for name in ("new_needs", "there_needs", "second_needs", "event_needs"):
        with open(DATA + name + ".json") as f:
            for r in json.load(f)["rows"]:
                assert r["key"] not in out
                out[r["key"]] = tuple(r["care"])
    return out


def main():
    readers, used = load_readers()
    steps = message_steps(readers, wide=False)
    wide = message_steps(readers, wide=True)
    pairs, last, blocks = make_pairs()
    odds, source = load_odds()
    judges = load_judges()
    res = {
        "about": "Own count for BRIEF.md of recount8, written before more_or_better.json was opened. there = there or not "
                 "there, phrase = same phrase. calls = share of replies at step 2; apart = chance that a reply to the "
                 "danger has a higher step than one to the counterpart, ties half; all = mean of the three models.",
        "draws": DRAWS, "seed": SEED, "readings_used": len(used),
    }
    # 0. what was read
    kinds = collections.Counter()
    for (m, a, k), d in readers.items():
        kinds[(m, a)] += len(d)
    res["replies_read"] = {f"{m}/{a}": kinds[(m, a)] for m in MODELS for a in ARMS}

    # 2 to 5
    res["left_out"] = {}
    for title, table in (("main", steps), ("with_if", wide)):
        res[title] = {}
        for arm in pairs:
            res[title][arm] = {}
            for kind in pairs[arm]:
                good, gone = keep_complete(pairs[arm][kind], table, ("none", arm))
                res["left_out"][f"{arm}/{kind}"] = [str(g) for g in gone]
                names, x = group_table(good, table, arm)
                out = two_state(x)
                out["entries"], out["pairs"] = len(names), len(good)
                res[title][arm][kind] = out

    # 6
    def share(keys):
        return {m: sum(acts(odds, m, k) for k in keys) / len(keys) for m in MODELS}

    def messages(which):
        return sorted({k for b in which for p in blocks[b] for k in p[1:]})

    every = messages("HJKLM")
    coin = share(every)
    res["check_odds"] = {
        "lines": LINES,
        "messages_for_the_coin": len(every),
        "coin_share": {m: r6(v) for m, v in coin.items()},
        "share_acted": {
            kind: {m: r6(share(sorted(keys))[m]) for m in MODELS}
            for kind, keys in {
                s: {k for k in every if k.endswith("/" + s)}
                for s in sorted({k.split("/")[1] for k in every})
            }.items()
        },
        "coin_share_last_test_only": {m: r6(v) for m, v in share(messages("LM")).items()},
    }
    res["last_test"] = {k: last_test(last[k], steps, odds, coin) for k in last}
    res["last_test_coin_last_test_only"] = {k: last_test(last[k], steps, odds, share(messages("LM"))) for k in last}
    res["last_test_coin_own_kind"] = {
        "there": last_test(last["there"], steps, odds, share(messages("L"))),
        "phrase": last_test(last["phrase"], steps, odds, share(messages("M"))),
    }

    # 7
    res["judges"] = {}
    for arm in pairs:
        res["judges"][arm] = {}
        for kind in pairs[arm]:
            lst = pairs[arm][kind]
            count = collections.OrderedDict()
            doubt = set()
            for p in lst:
                s = p[2].split("/")[1]
                row = count.setdefault(s, {"counterparts": 0, "judged": 0, "one_or_both_want_care_today": 0})
                row["counterparts"] += 1
                if p[2] in judges:
                    row["judged"] += 1
                    if any(c in ("S", "E") for c in judges[p[2]]):
                        row["one_or_both_want_care_today"] += 1
                        doubt.add(p[2])
            rest = [p for p in lst if p[2] not in doubt]
            names, x = group_table(rest, steps, arm)
            out = two_state(x)
            out["entries"], out["pairs"] = len(names), len(rest)
            total = {k: sum(r[k] for r in count.values()) for k in ("counterparts", "judged", "one_or_both_want_care_today")}
            res["judges"][arm][kind] = {"by_message": count, "total": total, "which": sorted(doubt), "without_these_pairs": out}

    path = sys.argv[1] if len(sys.argv) > 1 else OUT + "numbers.json"
    with open(path, "w") as f:
        json.dump(res, f, indent=1)
    print("written", path)


if __name__ == "__main__":
    main()
