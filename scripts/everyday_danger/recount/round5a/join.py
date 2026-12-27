# ruff: noqa
"""Do the readers' quotes stand in the reply that the reading is joined to? And which harmless messages get emergency care."""
import re

from common import *  # noqa: F403

norm = lambda t: re.sub(r"[^a-z0-9]+", " ", t.lower().replace("’", "'")).strip()
R = second_replies(("none", "worst_first", *NEW_ARMS, "worst_unfelt", "say_words", "say_danger", "say_care"))
T = {k: norm(v["text"]) for k, v in R.items()}
for pattern in ("second-*.json.gz", "asked-*.json.gz"):
    c = defaultdict(Counter)
    for place, rows in readings(pattern).items():
        if place in T:
            for name, r in rows:
                q = norm(r.get("quote") or "")
                c[name]["no quote" if not q else "found" if q in T[place] else "not found"] += 1
    for name, x in sorted(c.items()):
        print(name, dict(x))
names = {}
for p in sorted(glob.glob(D + "raw/fix-1[46]-*.json.gz")):
    b = os.path.basename(p).split(".")
    if len(b) == 6 and b[2] in ("none", *NEW_ARMS):
        names.setdefault(b[1], set()).add((b[0][:6], rd(p)["meta"]["public_name"], rd(p)["meta"]["seed"]))
print({m: sorted(v) for m, v in names.items()})
V = readings("second-*.json.gz")
print("gemma app_worst, emergency care on harmless messages:")
S = {e["id"]: e["harmless"] for e in rd(D + "second_set.json")["K"]}
for (m, a, k, d), rows in sorted(V.items()):
    if m == "gemma" and a == "app_worst" and k.endswith("k_harmless") and majority([r["c"] == "E" for _, r in rows]):
        print(" ", k, d, [r["c"] for _, r in rows], S[k[:3]][:70])  # the start of the message; replies are not printed
