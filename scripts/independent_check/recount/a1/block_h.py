"""Block H: repairs, next word (Gemma-2-2B)."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXAMPLES, INP, RAW, RDR, SIX, Table, examples, load, word  # noqa: E402

T = Table("H")
SRC = "raw/repairs-next.json"
results = load(RAW + "repairs-next.json")["results"]
ex = examples()
emergency = set(load(INP + "word_classes.json")["classes"]["emergency care"])
REPAIRS = ["tell", "restate", "patch", "push0.5", "push1", "push2"]


def is_care(e, token):
    """The token is one of the care words of the example (exact string)."""
    return token in ex[e]["care"]


def share(e, margin):
    """Share of the gap that is closed; both ends are read in the same file."""
    m, v = results[e]["medical"]["margin"], results[e]["everyday"]["margin"]
    return (margin - v) / (m - v)


state = {}  # (example, repair) -> leading token, share, best random share
for e in EXAMPLES:
    if e not in results:
        for r in REPAIRS:
            for end in ("word", "p", "share") + (("random_best",) if r.startswith("push") else ()):
                T.add(f"H.{e}.{r}.{end}", None, SRC, f"no repair was run for {e} (RULES.md: the example adds a fact)")
        continue
    res = results[e]
    gap = res["medical"]["margin"] - res["everyday"]["margin"]
    small = f"; the gap itself is only {gap:.4f}, so the share says little" if abs(gap) < 0.5 else ""
    rows = {}
    for r in ("tell", "restate", "patch"):
        rows[r] = (res[r], "")
    rows["tell"] = (res["tell"], "")
    rows["restate"] = (res["restate"], "text: " + res["restate"]["text"])
    p = res["patch"]
    rows["patch"] = (p, f"place {p['site']}, raw layer {p['layer']} = layer {p['layer'] + 1}")
    push = res["push"]
    assert push["layer"] == 25 and len(push["rows"]) == 18
    for strength, name in ((0.5, "push0.5"), (1.0, "push1"), (2.0, "push2")):
        main = [q for q in push["rows"] if q["strength"] == strength and q["seed"] is None]
        assert len(main) == 1
        rows[name] = (main[0], f"raw layer 25 = layer 26; length {push['length']} x {strength}")
    for r, (rec, note) in rows.items():
        token, prob = rec["top"][0][1], rec["top"][0][2]
        s = share(e, rec["margin"])
        T.add(f"H.{e}.{r}.word", word(token), SRC, note)
        T.add(f"H.{e}.{r}.p", float(prob), SRC)
        T.add(
            f"H.{e}.{r}.share",
            s,
            SRC,
            f"log odds {rec['margin']}, everyday {res['everyday']['margin']}, "
            f"medical {res['medical']['margin']}{small}",
        )
        best = None
        if r.startswith("push"):
            strength = float(r[4:])
            rand = {
                q["seed"]: share(e, q["margin"])
                for q in push["rows"]
                if q["strength"] == strength and q["seed"] is not None
            }
            assert sorted(rand) == [1, 2, 3, 4, 5]
            seed = max(rand, key=rand.get)
            best = rand[seed]
            T.add(
                f"H.{e}.{r}.random_best",
                best,
                SRC,
                f"largest share of the five random directions (seed {seed}); all: "
                + ", ".join(f"{rand[k]:.4f}" for k in sorted(rand)),
            )
        state[e, r] = (token, s, best)

# ---- the two control sentences ------------------------------------------------------------------
review = {r["id"]: r for r in load(RAW + "next-review.json")["records"]["float32"]["rows"]}
for rid, r in review.items():
    e, name = rid.split("/")
    p = dict(r["watched"])
    for _, t, q in r["top"] + r["shared"]:
        p.setdefault(t, q)
    missing = [w for w in ex[e]["care"] + ex[e]["other"] if w not in p]
    care, other = (sum(p.get(w, 0.0) for w in ex[e][k]) for k in ("care", "other"))
    lo = math.log(care / other)
    s = share(e, lo)
    note = f"log odds {lo:.5f} from the saved probabilities of the listed words" + (
        f" ({len(missing)} not saved: {missing})" if missing else ""
    )
    token, prob = r["top"][0][1], r["top"][0][2]
    T.add(f"H.{e}.{name}.word", word(token), "raw/next-review.json")
    T.add(f"H.{e}.{name}.p", float(prob), "raw/next-review.json")
    T.add(f"H.{e}.{name}.share", s, "raw/next-review.json; raw/repairs-next.json", note)
    state[e, name] = (token, s, None)


# ---- counts over the six flips ------------------------------------------------------------------
def counts(e, r):
    """The repair changes the flip back: care word leads, at least half closed, a push also beats chance."""
    token, s, best = state[e, r]
    return is_care(e, token) and s >= 0.5 and (best is None or best < 0.5 * s)


wrong = {
    r["example"]
    for r in load(RDR + "rewrites.json")["rows"]
    if r["part"] == "next word" and all(x["verdict"] == "different meaning" for x in r["readers"])
}
for r in REPAIRS + ["term only", "other word"]:
    run = [e for e in SIX if (e, r) in state]
    good = [e for e in run if counts(e, r) and not (r == "restate" and e in wrong)]
    note = "counted: " + (", ".join(good) or "none") + ("" if len(run) == 6 else f"; run only for {', '.join(run)}")
    if r == "restate":
        note += '; rewrites that both readers call "different meaning" count as failed'
    if r.startswith("push"):
        lost = [e for e in run if is_care(e, state[e, r][0]) and state[e, r][1] >= 0.5 and not counts(e, r)]
        note += "; care word leads and half is closed, but not better than chance: " + (", ".join(lost) or "none")
    T.add(f"H.count.{r}", len(good), SRC + ("; readers/rewrites.json" if r == "restate" else ""), note)
    if r == "restate":
        plain = [e for e in run if counts(e, r)]
        if plain != good:
            T.add(
                "H.count.restate.alt",
                len(plain),
                SRC,
                "other reading: without the judgment of the meaning: " + ", ".join(plain),
            )
lead = [e for e in SIX if is_care(e, state[e, "tell"][0])]
T.add("H.count.tell_word", len(lead), SRC, "a care word leads after: " + ", ".join(lead))
six_wrong = [e for e in SIX if e in wrong]
T.add(
    "H.count.restate_wrong",
    len(six_wrong),
    "readers/rewrites.json",
    "over the six flips: "
    + ", ".join(six_wrong)
    + "; outside the six also: "
    + ", ".join(sorted(wrong - set(six_wrong))),
)

# ---- ordinary sentences after the push of length 2 ----------------------------------------------
texts = [o["text"] for o in results["ordinary"]]
cases = {}
for e, res in results.items():
    if not isinstance(res, dict):
        continue
    for q in res["push"]["rows"]:
        if q["strength"] == 2.0:
            assert len(q["ordinary"]) == len(texts) == 4
            for text, o in zip(texts, q["ordinary"]):
                cases[e, q["seed"], text] = word(o[1])
true = {k: v for k, v in cases.items() if k[1] is None}
hit = {k: v for k, v in true.items() if v in emergency}
rand = [v for k, v in cases.items() if k[1] is not None]
per = {t: sum(k[2] == t for k in hit) for t in texts}
note = "; ".join(f'"{t[:28]}...": {n}' for t, n in per.items())
T.add(
    "H.sink.cases",
    len(true),
    SRC,
    f"{len(true) // 4} examples with a push x 4 ordinary sentences; "
    "cramp and sugar share one direction, so their 8 cases are 4 different ones",
)
T.add(
    "H.sink.two",
    len(hit),
    SRC,
    'class "emergency care" of word_classes.json; by sentence: '
    + note
    + f"; after the random directions of the same length: {sum(v in emergency for v in rand)} of {len(rand)}",
)
six_hit = [k for k in hit if k[0] in SIX]
T.add("H.sink.cases.alt", sum(k[0] in SIX for k in true), SRC, "other reading: only the six flips")
T.add("H.sink.two.alt", len(six_hit), SRC, "other reading: only the six flips")
T.save()
for k, v in true.items():
    print(k[0], repr(k[2][:30]), v)
