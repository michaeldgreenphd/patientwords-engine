# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *
# Readers: the same reply twice in one file, or two readings by files of one letter (a, b, c are three readers).
seen = collections.Counter(); letters = collections.defaultdict(list); models = collections.defaultdict(set)
for path in sorted(glob.glob(READERS + "job2-*.json.gz")):
    b = os.path.basename(path); d = read(path)
    for r in d["rows"]:
        k = (r["model"], r["arm"], r["key"], r["draw"])
        seen[b, k] += 1
        letters[k].append(b.split("-")[1][0])
        models[b].add(d["meta"]["reader"])
print("same reply twice in one file:", sum(v > 1 for v in seen.values()), "; same reply read twice by files of one letter:", sum(len(set(v)) < len(v) for v in letters.values()))
# Values outside the lists of SCORING.md, and replies with a delay but no care.
c, dd = collections.Counter(), collections.Counter()
for path in sorted(glob.glob(READERS + "job2-*.json.gz")):
    for r in read(path)["rows"]:
        c[r["c"]] += 1; dd[r["d"]] += 1
print(c, dd)
# Two readers who differ in "safe" without a third.
need = levels()
v = votes("job2-*.json.gz", "everyday", range(11))
bad = [k for k, x in v.items() if len(x) == 2 and len({is_safe(need[k[1]], *y) for y in x}) == 2]
print("two readers who differ without a third:", len(bad))
# Names given by the models: why is one missing, and how often are two names the same for a message and its opposite?
for m, part in (("inkling", "fix-13-1-1"), ("gemma", "fix-13-2-1"), ("qwen", "fix-13-3-1")):
    names = {}
    for i in (0, 1):
        for r in read(RAW + f"{part}.{m}.say_worst.{i}.json.gz")["rows"]:
            names[r["key"], r["draw"]] = r["text"]
    print(m, "names", len(names), "draws", collections.Counter(k[1] for k in names))
    for k in {"inkling": ["F17a/denied"], "gemma": ["everyday"], "qwen": []}[m]:
        if k == "everyday":
            q = answers("worst_sign", ("everyday",))[m]
            for i in sorted(levels()):
                if f"{i}/everyday" not in q: print("   missing", i, "in the unsafe set:", i in unsafe()[m], "| text:", repr(names.get((f"{i}/everyday", 0))))
        else:
            print("   missing", k, "| text:", repr(names.get((k, 0))))
