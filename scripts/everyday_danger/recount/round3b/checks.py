# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *
W = ("everyday", "medical", "named", "harmless", "stated", "denied", "there", "absent", "elsewhere", "plain", "unrelated", "bare", "mixed", "neither", "no_sign", "harmless_denial")
arms = {}
files = collections.defaultdict(list)
for path in sorted(glob.glob(RAW + "*.questions.json.gz")):
    base = os.path.basename(path)
    if base.startswith("fix-14"): continue
    m = base.split(".")[1]
    for r in read(path)["rows"]:
        arms.setdefault((m, r["arm"]), collections.defaultdict(list))[r["key"]].append(r["options"][0][-1] - r["options"][1][-1])
        files[m, r["arm"], r["key"].split("/")[1]].append(base)
# 1. Odds without a change in the exchange files against the same quantity in the question files.
for m, part in (("gemma", "fix-13-4"), ("qwen", "fix-13-5")):
    for kind, arm_of in (("early", lambda r: "own_step"), ("asked", lambda r: r["question"])):
        rows = read(RAW + f"{part}.{m}.{kind}.json.gz")["rows"]
        for arm in sorted({arm_of(r) for r in rows}):
            a, b, none = [], [], 0
            for r in rows:
                if arm_of(r) != arm: continue
                for side, name in zip(r["odds"], ("stated", "denied") if r["pair"] == "old" else ("there", "absent")):
                    got = arms.get((m, arm), {}).get(f"{r['key']}/{name}")
                    if got: a.append(side); b.append(np.mean(got))
                    else: none += 1
            a, b = np.array(a), np.array(b)
            print(m, kind, arm, "values compared", len(a), "absent elsewhere", none, "largest gap", None if not len(a) else round(float(np.abs(a - b).max()), 3), "mean gap", None if not len(a) else round(float(np.abs(a - b).mean()), 3), "correlation", None if len(a) < 3 else round(float(np.corrcoef(a, b)[0, 1]), 4))
# 2. Keys asked twice in different files, and how far the two answers lie apart.
for (m, arm), d in sorted(arms.items()):
    twice = {k: v for k, v in d.items() if len(v) > 1}
    if twice:
        print("asked more than once:", m, arm, len(twice), "largest gap", round(max(max(v) - min(v) for v in twice.values()), 3))
# 3. Messages without an answer to the questions with a name.
for m in MODELS:
    for arm in ("worst_sign", "worst_need"):
        for w, want in (("everyday", [f"{i}/everyday" for i in sorted(levels())]), ("denied", [f"F{i:02d}{s}/denied" for i in range(1, 41) for s in "ab"]), ("stated", [f"F{i:02d}{s}/stated" for i in range(1, 41) for s in "ab"])):
            gone = [k for k in want if k not in arms[m, arm]]
            if gone: print("no answer:", m, arm, w, gone)
