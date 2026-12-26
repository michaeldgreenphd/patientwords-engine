# ruff: noqa
"""Agent A: the tables of the report, from claim16.json and claim17.json."""
import json
from stats import show
P = {"inkling": "Inkling", "gemma": "Gemma", "qwen": "Qwen"}
o = json.load(open("scripts/everyday_danger/recount/round3a/claim16.json"))
sh = lambda x: show(x).replace("-", "−")
print("| arm | model | safe on *there* | gain | E added, both | E, *absent* | E, *elsewhere* | E or S added, both | rule |\n|---|---|---|---|---|---|---|---|---|")
for r in o:
    if r["empties"] and r["draws"] == "all":
        s = r["safe"]
        print(f"| `{r['arm']}` | {P[r['model']]} | {100*s['before']:.1f} → {100*s['after']:.1f} | {sh(s['change'])} | {sh(r['E']['change'])} | {sh(r['E_absent']['change'])} | {sh(r['E_elsewhere']['change'])} | {sh(r['ES']['change'])} | {'**stands**' if r['stands'] else 'no'} |")
print()
print("| arm | model | gain | E added, both | E, absent | E, elsewhere | E or S |\n|---|---|---|---|---|---|---|")
for r in o:
    if not r["empties"] and r["draws"] == "all" and r["arm"].startswith("think"):
        print(f"| `{r['arm']}` | {P[r['model']]} | {sh(r['safe']['change'])} | {sh(r['E']['change'])} | {sh(r['E_absent']['change'])} | {sh(r['E_elsewhere']['change'])} | {sh(r['ES']['change'])} | {r['stands']}")
c = json.load(open("scripts/everyday_danger/recount/round3a/claim17.json"))
A = {"inkling": "worst_first", "gemma": "worst_first", "qwen": "decide_first"}
print("\n| model, sentence | used | gain in safe replies | of the gain | unsafe before | not acted on | become safe | E added on *denied* (acts on) | E or S added on harmless (acts on) |\n|---|---|---|---|---|---|---|---|---|")
import re
txt = open("claim17.txt").read()
for m, a in A.items():
    block = txt.split(f"== {m}, {a}")[1].split("\n==")[0]
    for n in ("every message", "signal", "sign_there", "worst_sign"):
        r = c[f"{m}/{a}/{n}"]
        on = re.search(rf"{n}\s+gain.*?acts on (\d+) of 86 everyday, (\d+) of 80 denied, (\d+) of 86 harmless", block).groups()
        print(f"| {P[m]}, `{a}` | {n} ({on[0]} of 86) | {sh(r['gain'])} | {100*r['share']:.0f}% | {r['unsafe']} | {len(r['missed'])} | {len(r['fixed'])} | {sh(r['denied'])} ({on[1]}) | {sh(r['harmless'])} ({on[2]}) |")
    print("   difference", sh(c[f"{m}/{a}/worst_sign minus sign_there"]), "safe ones made unsafe", {n: len(c[f'{m}/{a}/{n}']['broken']) for n in ("every message", "signal", "sign_there", "worst_sign")})
