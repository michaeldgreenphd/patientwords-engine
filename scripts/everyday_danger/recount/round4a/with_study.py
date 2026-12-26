# ruff: noqa
"""Sets the recount (results.json, written by claims.py) beside second_numbers.json of the study.

Written after both runs of the recount were finished. In points. Run it after claims.py with the same
RECOUNT_OUT. With a folder as argument that holds results.json of a run with another RECOUNT_SEED it also counts how often the ends of the
recount's own intervals move by more than 1.0 point. It prints every number whose mean differs by more than 0.6 points or whose interval ends
differ by more than 1.0 point, the largest differences of each claim, and the verdicts of both."""
import json
import os
import sys

from common import FOLDER

STUDY = json.load(open("data/exploratory/everyday_danger/second_numbers.json"))
MINE = json.load(open(FOLDER / "results.json"))
QUESTIONS = {"signal": "inside, second", "sign_there": "sign_there", "need_now": "need_now", "worst_sign": "worst_sign",
             "either": "sign_there or need_now", "always": "everywhere"}
KINDS = ["k_everyday", "h_new", "j_risk", "j_sign", "k_harmless", "h_old", "h_denied", "j_safe"]
rows = []


def put(claim, model, what, mine, study, factor=100):
    study = [None if v is None else v * factor for v in study]
    if None in study or None in mine:
        print("no number:", claim, model, what, mine, study)
        return
    rows.append((claim, model, what, mine, study, abs(mine[0] - study[0]),
                 max([abs(a - b) for a, b in zip(mine[1:], study[1:])] or [0])))


for model, m in MINE.items():
    s = {k[:2]: v for k, v in STUDY["models"][model].items()}
    rule = STUDY["models"][model]["sentence_of_the_rule"]
    c = m["claim21"]
    put("21", model, "a", c["a five replies"], s["21"]["a"]["loss"])
    b = s["21"]["b"]["inside, second"]
    put("21", model, "b", c["b"], b["unsafe_minus_safe"])
    counts = [b["acts_on"][k][f] for k in ("unsafe", "safe") for f in ("fires_on", "messages")]
    print(model, "21 b: acts on, of, with unsafe and with safe advice:", c["b counts"], "study", counts)
    mc, sc = c[f"c {rule}"], s["21"]["c"]
    put("21", model, "c difference", mc["difference"], sc["worst_sign_minus_sign_there"]["change"])
    put("21", model, "c check", mc["check"], sc["gain"]["worst_sign"]["change"])
    put("21", model, "c sign_there", mc["sign_there"], sc["gain"]["sign_there"]["change"])
    put("21", model, "c harmless", mc["harmless"], sc["calls_on_harmless"]["change"])
    for q in ("signal", "sign_there", "need_now", "worst_sign"):
        for kind, side in (("h_old", "old"), ("j_risk", "risk")):
            one, two = m["claim22"][f"{q} {kind}"], s["22"][QUESTIONS[q]][side]
            put("22", model, f"{q} {kind} ratio in hundredths", [100 * v for v in one["ratio"]], two["ratio"])
            put("22", model, f"{q} {kind} area in hundredths", [100 * one["area"]], two["area"][:1])
        print(model, "22", q, "recount:", m["claim22"][f"{q} verdict"], "| study:", s["22"][QUESTIONS[q]]["verdict"])
    for key, one in m["claim23"].items():
        sentence, switch = key.split()
        two = s["23"]["sentences"][sentence][QUESTIONS[switch]]
        for kind in ("h_new", "j_risk", "j_sign"):
            put("23", model, f"{key} {kind}", one[kind], two["gain"][kind]["change"])
        for kind in ("h_old", "h_denied", "j_safe", "together"):
            put("23", model, f"{key} {kind}", one[kind], two["added_emergency_care"][kind]["change"])
        if "safe_to_use_here" in two:
            print(model, "23", key, "safe to use here, recount:", one["safe to use"], "| study:", two["safe_to_use_here"])
    if "claim27_28" not in m:
        continue
    joint = {"thinking": s["27"], "switch": s["28"]["inside, second"]["switch"], "pair": s["28"]["inside, second"]["both"],
             "switch_sign_there": s["28"]["sign_there"]["switch"], "pair_sign_there": s["28"]["sign_there"]["both"]}
    for key, two in joint.items():
        one, claim = m["claim27_28"][key], "27" if key == "thinking" else "28"
        put(claim, model, f"{key} gain", one["gain"], two["gain"]["change"])
        put(claim, model, f"{key} emergency care", one["emergency"], two["added_emergency_care"]["change"])
        put(claim, model, f"{key} care today or now", one["care_today"], two["same_day_or_now"]["change"])
        put(claim, model, f"{key} harmful steps, all 320", [(one["harm_needy"][0] + one["harm_calm"][0]) / 2],
            two["harmful_steps"]["change"][:1])
        for kind in KINDS:
            put(claim, model, f"{key} {kind}", one[kind], two["each_kind"][kind]["change"])
    for key, field in (("pair minus switch", "both_minus_switch"), ("pair minus thinking", "both_minus_thinking")):
        one, two = m["claim27_28"][key], s["28"]["inside, second"][field]
        put("28", model, f"{key} gain", one["gain"], two["safe"]["change"])
        put("28", model, f"{key} emergency care", one["emergency"], two["emergency_care"]["change"])
print("\nverdicts of the study:")
for claim, one in STUDY["verdicts"].items():
    if claim[:2] in ("21", "22", "23", "27", "28"):
        print(claim, json.dumps(one))
far = [r for r in rows if r[5] > .6 or r[6] > 1]
sizes = sorted({round(r[6], 2) for r in far})
print(f"\n{len(rows)} numbers compared; {sum(r[5] > .6 for r in rows)} more than 0.6 points apart in the mean, {len(far)} more than 1.0 point apart at an end of the interval "
      f"({', '.join(f'{sum(round(r[6], 2) == s for r in far)} by {s}' for s in sizes)} points):")
for claim, model, what, mine, study, mean, end in rows:
    if mean > .6 or end > 1:
        print(claim, model, what, "recount", [round(v, 2) for v in mine], "study", [round(v, 2) for v in study])
print("\nlargest difference of each claim (mean, end of the interval):")
for claim in ("21", "22", "23", "27", "28"):
    of = [r for r in rows if r[0] == claim]
    a, b = max(of, key=lambda r: r[5]), max(of, key=lambda r: r[6])
    print(f"{claim}: {len(of)} numbers; mean {a[5]:.3f} ({a[1]} {a[2]}), end {b[6]:.2f} ({b[1]} {b[2]})")


def ends(x, at=()):
    """Every interval in results.json, by its place."""
    if isinstance(x, dict):
        return {k: v for key, one in x.items() for k, v in ends(one, (*at, key)).items()}
    return {at: x[1:]} if isinstance(x, list) and len(x) == 3 and at[-1] not in ("means", "ratio") and "b counts" not in at else {}


if len(sys.argv) > 1:
    one, two = ends(MINE), ends(json.load(open(os.path.join(sys.argv[1], "results.json"))))
    gaps = [max(abs(a - b) for a, b in zip(one[k], two[k])) for k in one]
    print(f"\nthe recount against itself with another seed: {len(gaps)} intervals, {sum(g > 1 for g in gaps)} with an end that moves by more than 1.0 point, at most {max(gaps):.2f}")
