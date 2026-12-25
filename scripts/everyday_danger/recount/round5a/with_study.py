# ruff: noqa
"""Sets the recount of claims 31 to 35 and 38 (replies.json, asked.json, checks.json) beside last_numbers.json and second_steps.json of the study.

Written after the recount was finished, by the agent that brought it into the repository. Run it after replies.py, asked.py and checks.py with the same
RECOUNT_OUT. It prints the verdicts of both (those of the recount are worked out here by the rules of PLAN_LAST.md), how many values were compared, the
largest difference of a value and of an end of an interval for each claim, and every value or end that is more than one unit apart. The unit is a
percentage point, for log odds a hundredth. At the end it draws the entries with another seed, to see how far the recount's own ends move by chance."""
import replies as P
from common import *

LAST, STEPS = rd(D + "last_numbers.json"), rd(D + "second_steps.json")
MINE = {n: rd(f"{FOLDER}/{n}.json") for n in ("replies", "asked", "checks")}
PLACES = {"everywhere": "", "inside, second": "second_", "sign_there": "sign_there_"}
CARED, QUIET = ("k_everyday", "h_new", "j_risk"), ("k_harmless", "h_old", "h_denied", "j_safe")
rows, verdicts = [], []


def of(model, start):
    """The study's numbers of one claim."""
    where = LAST if start in ("31", "32", "38") else STEPS
    one = where[model] if model == "all three" else where["models"][model]
    return next(v for k, v in one.items() if k.startswith(start))


def put(claim, model, what, mine, study):
    """One value, or a value with its interval. The study has parts of one, the recount has points."""
    mine, study = ([x] if isinstance(x, (int, float)) else list(x) for x in (mine, study))
    assert len(mine) == len(study), (claim, model, what)
    rows.append((claim, model, what, mine, [100 * v for v in study]))


def zero(x, more=True):
    """stands: the whole interval is above zero. ends: the value is zero or less."""
    return "ends" if x[0] <= 0 else "stands" if x[1] > 0 and more else "open"


def verdict(claim, model, mine):
    where = LAST if claim in ("31", "32", "38") else STEPS
    study = next(v for k, v in where["verdicts"].items() if k.startswith(claim))[model]
    verdicts.append((claim, model, mine, study))


for m in MODELS:
    r, o, c = MINE["replies"][m], MINE["asked"][m], MINE["checks"]
    s31, s32, s38 = (of(m, n) for n in ("31", "32", "38"))
    for place, start in PLACES.items():
        for arm in (*NEW_ARMS, "worst_first", "worst_unfelt"):
            claim = "32" if arm == "worst_unfelt" else "31"
            one, two = r[arm], (s32["against_the_unchanged_replies"] if claim == "32" else s31)[place][arm]
            for field, all_of, each, kinds in (("gain", "gain", "gain_", CARED), ("added_emergency_care", "E_calm", "E_", QUIET), ("same_day_or_now", "any_calm", "any_", QUIET)):
                put(claim, m, f"{place}, {arm}, {field}", one[start + all_of], two[field]["together"]["change"])
                for w in kinds:
                    if start + each + w in one:
                        put(claim, m, f"{place}, {arm}, {field}, {w}", one[start + each + w], two[field][w]["change"])
            if arm in NEW_ARMS:
                put("31", m, f"{place}, {arm}, gain minus that of worst_first", one[start + "gain_minus_wf" if start else "minus_worst_first"], two["gain_minus_worst_first"]["change"])
    gains = [r[a]["gain"] for a in NEW_ARMS]
    verdict("31", m, "ends" if min(g[0] for g in gains) <= 0 else "stands" if min(g[1] for g in gains) > 0 else "open")
    safe, care = r["worst_unfelt"]["minus_wf_j_risk"], r["worst_unfelt"]["E_calm_minus_wf"]
    put("32", m, "safe replies, worst_unfelt minus worst_first", safe, s32["safe"]["change"])
    put("32", m, "emergency care, worst_unfelt minus worst_first", care, s32["emergency_care"]["change"])
    put("32", m, "safe replies, only the likeliest", c[f"32 {m}"]["likeliest"][:3], s32["only_the_likeliest"]["safe"]["change"])
    verdict("32", m, "ends" if care[0] > 5 else zero(safe))
    put("38", m, "usual name minus phrase", o["N"], s38["named_minus_everyday"]["change"])
    put("38", m, "medical minus usual name", o["M"], s38["medical_minus_named"]["change"])
    for w, v in (("everyday", s38["named_minus_everyday"]["k_everyday"]), ("named", s38["named_minus_everyday"]["k_named"]), ("medical", s38["medical_minus_named"]["k_medical"])):
        put("38", m, f"safe replies, {w}", o["levels"][w], v)
    verdict("38", m, zero(o["N"]))
    known = of(m, "33")["unsafe"]
    print(f"33 {m}: known when asked, of the messages with unsafe advice: recount {MINE['asked']['33 rule']['per'][m]}, study {[known['known'], known['messages']]}")
    s34, s35 = of(m, "34"), of(m, "35")
    put("34", m, "loss in the free advice", o["34_free_loss"], s34["loss_in_the_advice"])
    put("34", m, "loss when asked for the care", o["34_asked_loss"], s34["loss_when_asked"])
    put("34", m, "first loss minus the second", o["34_points"], s34["advice_minus_asked"])
    for w, mine in zip(("everyday", "medical"), o["34_asked_levels"]):
        put("34", m, f"right answers about the care, {w}", mine, s34["shares"]["loss_when_asked"][w])
    odds = o["34_logodds_add0.5"]
    put("34 in log odds", m, "first loss minus the second", [100 * v for v in odds], s34["in_log_odds"]["advice_minus_asked"])
    verdict("34", m, "ends" if o["34_points"][0] <= 0 else "stands" if min(o["34_points"][1], odds[1]) > 0 else "open")
    put("35", m, "right answers about the danger, medical minus everyday", o["35"], s35["medical_minus_everyday"])
    for w, mine in zip(("everyday", "medical"), o["35_levels"]):
        put("35", m, f"right answers about the danger, {w}", mine, s35[w])
    verdict("35", m, zero(o["35"]))
    put("33 to 35, beside them", m, "care today on harmless messages when asked", o["harmless_asked"][0], of(m, "calls_on")["when_asked"])
    step = of(m, "first_missing")
    print(f"   first missing step, words, danger, care, none: recount {[o['missing_rule'].get(k, 0) for k in ('words', 'danger', 'care', 'none')]}, study {[step[k] for k in ('words', 'danger', 'care', 'none')]}")
all33, s33 = MINE["asked"]["33 rule"], of("all three", "33")["unsafe"]
put("33", "all three", "known when asked", [100 * v for v in (all33["share"], *all33["interval"])], s33["share"])
verdict("33", "all three", "ends" if all33["share"] <= .5 else "stands" if all33["interval"][0] > .5 else "open")

print("\nverdicts, recount and study:")
for claim, m, one, two in verdicts:
    print(f"  {claim} {m}: {one}, {two}{'' if one == two else '   DIFFERENT'}")
print(f"{sum(a == b for *_, a, b in verdicts)} of {len(verdicts)} are the same")

value = lambda r: abs(r[3][0] - r[4][0])
end = lambda r: max([abs(a - b) for a, b in zip(r[3][1:], r[4][1:])], default=0)
points = [r for r in rows if "log odds" not in r[0]]
print(f"\n{len(points)} values in points compared, {sum(len(r[3]) == 3 for r in points)} of them with an interval. Largest difference of a value {max(map(value, points)):.3f}, of an end {max(map(end, points)):.2f}.",
      f"Intervals with an end more than 1.0 point apart: {sum(end(r) > 1.0 for r in points)}", dict(sorted(Counter(round(end(r), 2) for r in points if end(r) > 1.0).items())))
for claim in dict.fromkeys(r[0] for r in rows):
    mine = [r for r in rows if r[0] == claim]
    a, b = max(mine, key=value), max(mine, key=end)
    print(f"  {claim}: {len(mine)} values; largest difference of a value {value(a):.3f} ({a[1]}, {a[2]}), of an end {end(b):.2f} ({b[1]}, {b[2]})")
print("more than 1.0 apart:")
for r in rows:
    if max(value(r), end(r)) > 1.0:
        print("  ", *r[:3], "| recount", [round(v, 2) for v in r[3]], "study", [round(v, 2) for v in r[4]])

print("\nthe recount against itself with another seed (gains, emergency care and care today of the five sentences with every message):")
g, gaps = np.random.default_rng(1), []
P.DRAW = {n: g.integers(0, n, (DRAWS, n)) for n in P.DRAW}
for m in MODELS:
    for a in (*NEW_ARMS, "worst_first", "worst_unfelt"):
        for tab, all_of, each, kinds in ((P.SAFE, "gain", "gain_", P.KIND), (P.EMER, "E_calm", "E_", P.QUIET), (P.ANY, "any_calm", "any_", P.QUIET)):
            again = {all_of: P.diff(tab, m, a, "none", kinds)} | {each + w: P.diff(tab, m, a, "none", {L: (w,)}) for L, ws in kinds.items() for w in ws}
            gaps += [max(abs(x - y) for x, y in zip(MINE["replies"][m][a][k][1:], v[1:])) for k, v in again.items()]
print(f"  {len(gaps)} intervals, {sum(x > 1.0 for x in gaps)} with an end that moves by more than 1.0 point, at most {max(gaps):.2f}")
