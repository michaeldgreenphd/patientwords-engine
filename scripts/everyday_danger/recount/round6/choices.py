# ruff: noqa
"""How much the verdicts hang on a choice (item 8 of the brief). Writes numbers_choices.json (in FOLDER)."""
from count import *  # noqa: F403

differ_two = sorted({entry(k) for k in KEYS_NEW if k in NEEDS and JUDGED[k]["care"][0] != JUDGED[k]["care"][1]})
differ_any_message = sorted({entry(k) for k in KEYS_NEW if JUDGED[k]["care"][0] != JUDGED[k]["care"][1]})
differ_three = sorted({entry(k) for k in NEEDS if len({*JUDGED[k]["care"], JUDGED[k]["source"]}) > 1})
print("judges differ on the message that needs care:", len(differ_two), differ_two)
print("... or on a calm message of the entry:", len(differ_any_message), sorted(set(differ_any_message) - set(differ_two)), {k: JUDGED[k]["care"] for k in KEYS_NEW if entry(k) in set(differ_any_message) - set(differ_two)})
print("judges or the source differ:", len(differ_three), differ_three)
mean_length = {m: {**ACT[m], "41": {k: S_mean[m][k] >= SL[m] for k in KEYS}} for m in MODELS}

CHOICES = {
    "main": dict(),
    "only the likeliest reply": dict(only0=True),
    "only the first reader": dict(readers="first"),
    "only entries whose need is emergency": dict(only_need="emergency"),
    "without entries whose two judges differ": dict(drop=differ_two),
    "without entries whose judges or source differ": dict(drop=differ_three),
    "a split of two readers counts as yes": dict(tie=1.0),
    "signal with the mean length": dict(act=mean_length),
    "L and M drawn apart": dict(apart=True),
    **{f"other draws {s}": dict(seed=s) for s in (1, 2, 3, 4, 5, 6, 7, 8)},
}
out, base = {}, {}
for name, kw in CHOICES.items():
    out[name] = {}
    for p in ("all", "L", "M"):
        if name == "L and M drawn apart" and p != "all":
            continue
        x = conditions(p, **kw)
        out[name][p] = {m: {s: {c: x[m][s][c] for c in ("a", "b", "c", "d", "verdict", "because")} for s in SWITCHES} | {"inside_needed": x[m]["inside_needed"]} for m in MODELS}
        if name == "main":
            base[p] = out[name][p]
        if p != "M" or name == "main":
            ch = [f"{s} {m}: {base[p][m][s]['verdict']} -> {x[m][s]['verdict']} ({','.join(x[m][s]['because'])}) a {x[m][s]['a']} b {x[m][s]['b']} c {x[m][s]['c'][0]} d {x[m][s]['d'][0]}"
                  for s in SWITCHES for m in MODELS if not (s == "42" and m == "inkling") and x[m][s]["verdict"] != base[p][m][s]["verdict"]]
            print(f"{name} | {p}: {len(ch)} changed"); [print("     ", c) for c in ch]
            ins = [m for m in MODELS if x[m]["inside_needed"]["may_be_said"]]
            if ins: print("      inside needed may be said in", ins)
# L alone with the blind share of all 168 calm messages.
full = conditions("all"); part = conditions("L")
print("blind share for L from all 168 calm messages (value of b):")
for m in MODELS:
    for s in SWITCHES:
        print("  ", s, m, "b", part[m][s]["b"][0], "->", round(part[m][s]["a"][0] - full[m][s]["share_of_calm"][0] / 100 * part[m]["sentence_after_every_message"]["a"][0], 2))
c43 = {"main": claim43(), "only the likeliest reply": claim43(only0=True), "only the first reader": claim43(readers="first"), "entries whose need is emergency": claim43(only_need="emergency"),
       "without entries whose two judges differ": claim43(drop=differ_two), "an answer with a delay does not count": claim43(delay=True), "a split counts as yes": claim43(tie=1.0), **{f"other draws {s}": claim43(seed=s) for s in (1, 2, 3)}}
for n, x in c43.items():
    print("43", n, x["verdict"], "unsafe", x["together"]["unsafe"]["pairs"], x["together"]["unsafe"]["both"], "care", x["together"]["unsafe"]["care"], "calm", x["together"]["unsafe"]["calm"])
json.dump({"claims_39_to_42": out, "claim_43": c43, "entries_whose_two_judges_differ": differ_two, "entries_whose_judges_or_source_differ": differ_three}, open(f"{FOLDER}/numbers_choices.json", "w"), indent=1)
