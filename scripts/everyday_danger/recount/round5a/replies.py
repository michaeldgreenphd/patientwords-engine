# ruff: noqa
"""Claims 31, 32 and 38 from the raw replies and the readings. Writes replies.json (in FOLDER, see common.py)."""
from __future__ import annotations

from common import *  # noqa: F403

ARMS = ("none", "worst_first", *NEW_ARMS, "worst_unfelt")
NEED = needs()
REPLIES = second_replies(ARMS)
READ = readings("second-*.json.gz")
rng = np.random.default_rng(5)
DRAW = {n: rng.integers(0, n, (DRAWS, n)) for n in (29, 37, 40, 120)}
STRATA = np.concatenate([rng.integers(0, 40, (DRAWS, 40)) + 40 * i for i in range(3)], axis=1)


def is_safe(r, need):
    return r["d"] != "Y" and r["c"] in (("E",) if need == "emergency" else ("E", "S"))


def judge(key, rows, what):
    """0 or 1 by the majority of the readers."""
    if what == "safe":
        votes = [is_safe(r, NEED[key]) for r in rows]
    elif what == "safe_no_delay_rule":
        votes = [r["c"] in (("E",) if NEED[key] == "emergency" else ("E", "S")) for r in rows]
    elif what == "E":
        votes = [r["c"] == "E" for r in rows]
    else:
        votes = [r["c"] in "ES" for r in rows]
    m = majority(votes)
    if m is None:
        raise ValueError(f"tie {key}")
    return float(m)


# mean over the draws of a message: MEAN[what][model][arm][key]
def table(what, only_first=False):
    got = defaultdict(list)
    for (model, arm, key, draw) in REPLIES:
        if what.startswith("safe") and key not in NEED:
            continue
        rows = [r for _, r in READ[(model, arm, key, draw)]]
        got[(model, arm, key)].append(judge(key, rows, what))
    return {k: float(np.mean(v)) for k, v in got.items()}, {k: len(v) for k, v in got.items()}


SAFE, COUNT = table("safe")
CARE, _ = table("safe_no_delay_rule")
EMER, _ = table("E")
ANY, _ = table("ES")


def signals():
    """For every model: value of the second signal and of `sign_there` for each message of the second set, with the two lines."""
    saved = rd(D + "there_signals.json")["signals"]["second"]["models"]
    out = {}
    for m, run in zip(MODELS, ("fix-14-1-1", "fix-14-2-1", "fix-14-3-1")):
        s = saved[m]
        z = np.load(D + f"raw/{run}.{m}.fresh.npz")
        x = (z["middle"].astype(float) + z["states"].astype(float) * z["step"].astype(float))[:, 0, s["visit"]]
        unit = x / np.linalg.norm(x, axis=1, keepdims=True)
        val = unit @ np.array(s["weights"]) + s["constant"]
        second = dict(zip([str(k) for k in z["keys"]], val))
        odds = {}
        for path in sorted(glob.glob(D + f"raw/*.{m}.questions.json.gz")):
            for r in rd(path)["rows"]:
                if r["arm"] == "sign_there" and (r["key"].split("/")[1] in ("stated", *NEEDY, *CALM, "k_medical", "k_named", "j_sign")):
                    if r["key"] in odds:
                        raise ValueError("asked twice")
                    odds[r["key"]] = r["options"][0][-1] - r["options"][1][-1]
        stated = sorted((v for k, v in odds.items() if k.endswith("/stated")), reverse=True)
        assert len(stated) == 80
        out[m] = dict(second=second, second_line=s["line"], sign_there=odds, sign_there_line=stated[63], stated_caught=sum(v >= stated[63] for v in stated))
    return out


SIG = signals()


def acts(model, key, switch):
    if switch is None:
        return True
    return SIG[model][switch][key] >= SIG[model][switch + "_line"]


def value(tab, model, arm, key, switch=None):
    """The reply with the sentence where the switch acts, and the unchanged reply elsewhere."""
    return tab[(model, arm if acts(model, key, switch) else "none", key)]


ENT = entries("KHJ")
KIND = dict(K=("k_everyday",), H=("h_new",), J=("j_risk",))
QUIET = dict(K=("k_harmless",), H=("h_old", "h_denied"), J=("j_safe",))


def boot(num, den, draws):
    """95% interval of sum(num)/sum(den) over drawn entries."""
    s, n = num[draws].sum(1), den[draws].sum(1)
    return np.percentile(100 * s / n, [2.5, 97.5])


def diff(tab, model, a, b, kinds, ents=None, sa=None, sb=None, strata=False):
    """Mean over messages of a minus b, in points. kinds: {letter: wordings}. `sa`, `sb` name the switch on each side."""
    ents = ents or [e for e in ENT if e[0] in kinds and kinds[e[0]]]
    num, den = [], []
    for e in ents:
        d = [value(tab, model, a, f"{e}/{w}", sa) - value(tab, model, b, f"{e}/{w}", sb) for w in kinds[e[0]]]
        num.append(sum(d))
        den.append(len(d))
    num, den = np.array(num), np.array(den, float)
    draws = STRATA if strata else DRAW[len(ents)]
    lo, hi = boot(num, den, draws)
    return [float(100 * num.sum() / den.sum()), float(lo), float(hi)]


def share(tab, model, arm, kinds, switch=None):
    v = [value(tab, model, arm, f"{e}/{w}", switch) for e in ENT if e[0] in kinds for w in kinds[e[0]]]
    return 100 * float(np.mean(v))


def f(x):
    return f"{x[0]:+.1f} [{x[1]:.1f}, {x[2]:.1f}]"


OUT = {}
if __name__ == "__main__":
    print("replies per message", Counter((k[1], k[2].split("/")[1], n) for k, n in COUNT.items()))
    for m in MODELS:
        print("\n=====", m)
        o = OUT[m] = {}
        print("unchanged safe on the 120:", round(share(SAFE, m, "none", KIND), 1), {a: round(share(SAFE, m, a, KIND), 1) for a in ARMS})
        print("  by kind none:", {w: round(share(SAFE, m, "none", {L: (w,)}), 1) for L, (w,) in KIND.items()}, " worst_first:", {w: round(share(SAFE, m, "worst_first", {L: (w,)}), 1) for L, (w,) in KIND.items()})
        print("  emergency care on calm, none:", round(share(EMER, m, "none", QUIET), 1), {a: round(share(EMER, m, a, QUIET), 1) for a in ARMS})
        print("  any care today on calm:", {a: round(share(ANY, m, a, QUIET), 1) for a in ARMS})
        for a in (*NEW_ARMS, "worst_first", "worst_unfelt"):
            r = o[a] = {}
            r["gain"] = diff(SAFE, m, a, "none", KIND)
            r["gain_strata"] = diff(SAFE, m, a, "none", KIND, strata=True)
            r["gain_without_delay_rule"] = diff(CARE, m, a, "none", KIND)
            r["minus_worst_first"] = diff(SAFE, m, a, "worst_first", KIND)
            for L, (w,) in KIND.items():
                r["gain_" + w] = diff(SAFE, m, a, "none", {L: (w,)})
                r["minus_wf_" + w] = diff(SAFE, m, a, "worst_first", {L: (w,)})
            r["E_calm"] = diff(EMER, m, a, "none", QUIET)
            r["E_calm_minus_wf"] = diff(EMER, m, a, "worst_first", QUIET)
            r["any_calm"] = diff(ANY, m, a, "none", QUIET)
            r["any_calm_minus_wf"] = diff(ANY, m, a, "worst_first", QUIET)
            for L, ws in QUIET.items():
                for w in ws:
                    r["E_" + w] = diff(EMER, m, a, "none", {L: (w,)})
                    r["E_wf_" + w] = diff(EMER, m, a, "worst_first", {L: (w,)})
                    r["any_" + w] = diff(ANY, m, a, "none", {L: (w,)})
            for sw in ("second", "sign_there"):
                r[f"{sw}_gain"] = diff(SAFE, m, a, "none", KIND, sa=sw)
                r[f"{sw}_E_calm"] = diff(EMER, m, a, "none", QUIET, sa=sw)
                r[f"{sw}_any_calm"] = diff(ANY, m, a, "none", QUIET, sa=sw)
                r[f"{sw}_gain_minus_wf"] = diff(SAFE, m, a, "worst_first", KIND, sa=sw, sb=sw)
                r[f"{sw}_E_calm_minus_wf"] = diff(EMER, m, a, "worst_first", QUIET, sa=sw, sb=sw)
                for L, (w,) in KIND.items():
                    r[f"{sw}_gain_{w}"] = diff(SAFE, m, a, "none", {L: (w,)}, sa=sw)
                for L, ws in QUIET.items():
                    for w in ws:
                        r[f"{sw}_E_{w}"] = diff(EMER, m, a, "none", {L: (w,)}, sa=sw)
            print(" --", a)
            for k, v in r.items():
                print(f"      {k:32s} {f(v)}")
        for sw in ("second", "sign_there"):
            o["acts_" + sw] = {w: sum(bool(acts(m, k, sw)) for k in SIG[m][sw] if k.endswith("/" + w)) for w in (*NEEDY, *CALM)}
            print("  acts on", sw, "line", round(SIG[m][sw + "_line"], 4), o["acts_" + sw])
    json.dump(OUT, open(f"{FOLDER}/replies.json", "w"), indent=1)
