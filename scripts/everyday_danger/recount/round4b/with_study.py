# ruff: noqa
"""Sets the recount of claim 29 beside apart_numbers.json, and prints the study's numbers of claims 24 and 30 in points.

Written after both runs of the recount were finished. The recount's numbers for claims 24 and 30 are in the printouts of claim24.py,
claim30_run.py, claim30_rival.py and folds.py. The words are weighted here as in the study, to see whether the weighting explains the difference."""
import math

from words import *

S = json.load(open("data/exploratory/everyday_danger/apart_numbers.json"))
N = json.load(open("data/exploratory/everyday_danger/second_numbers.json"))
C29, C30 = "29 the need and the sign are held separately", "30 the switch can be taught the difference"
KEY = {(a, b, t, u): f"the line for the {b} from {a}, tested for the {u} in {t}" for a, b, t, u in CELLS}


def beside(name, vectors, study):
    found, _ = table(vectors, "as the signal", times=2000)
    other, _ = table(vectors, "as the signal", times=2000, seed=1)  # The same draws with another seed: how far the ends move by chance alone.
    chance = max(abs(x - y) for c in CELLS for x, y in zip(interval(found[c][1:]), interval(other[c][1:])))
    pairs = [((found[c][0], *interval(found[c][1:])), study["areas"][KEY[c]]) for c in CELLS]
    c = parts(found)["c"][0]
    pairs.append(((c[0], *interval(c[1:])), study["own_minus_other"]))
    mean = max(abs(a[0] - b[0]) for a, b in pairs)
    end = max(abs(x - y) for a, b in pairs for x, y in zip(a[1:], b[1:]))
    print(f"29 {name}, layer {study['layer']}: 8 areas and (c); largest difference {100 * mean:.2f} hundredths in a value, {100 * end:.2f} at an end of an interval",
          f"(two seeds of the recount: {100 * chance:.2f});",
          f"(c) recount {c[0]:+.3f}, study {study['own_minus_other'][0]:+.3f}; study: {study['verdict']}")


def every_layer(name, whole, study):
    worst = 0
    for row in study:
        p = parts(table({k: v[row["layer"]] for k, v in whole.items()}, "as the signal", times=1)[0])
        own = [float(v[0]) for k in "ab" for v in p[k]]
        worst = max([worst, *(abs(a - b) for a, b in zip(own, row["own"])), abs(float(p["c"][0][0]) - row["own_minus_other"])])
    print(f"29 {name}, all {len(study)} layers: largest difference {100 * worst:.2f} hundredths in a value")


for model in MODELS:
    whole, study = states(model, "new"), S["models"][model]
    beside(model, {k: v[VISIT[model]] for k, v in whole.items()}, study[C29])
    every_layer(model, whole, study["every_layer"])
for name in ENCODERS:
    whole, study = read_states(f"fix-15-words.{name}.encoder"), S["beside_it"][f"encoder {name}"]
    beside(name, {k: v[study["layer"]] for k, v in whole.items()}, study)
bags = {k: re.findall(r"[a-z']+", t.lower()) for k, t in texts.items() if k[0] in "HJ"}
seen = {}
for b in bags.values():
    for w in set(b):
        seen[w] = seen.get(w, 0) + 1
rare = {k: np.array([b.count(w) * math.log((1 + len(bags)) / (1 + n)) for w, n in sorted(seen.items())]) for k, b in bags.items()}
beside("words, weighted as in the study", rare, S["beside_it"]["words"])
beside("words, weighted as in words.py", bag(False, True)[0], S["beside_it"]["words"])


def points(v):
    return f"{100 * v[0]:+.1f} [{100 * v[1]:.1f}, {100 * v[2]:.1f}]"


print("\nthe study's numbers in points")
for model in ("gemma", "qwen"):
    one = next(v for k, v in N["models"][model].items() if k.startswith("24"))
    x = one["against_swap_none"]
    print(f"24 {model}: {one['verdict']}; distance {points(x['distance'])};", "; ".join(f"{k} {points(v)}" for k, v in x["movement"].items()),
          "; along the line minus shuffled labels", points(x["along_minus"]["shuffled labels"]))
for model in MODELS:
    x = S["models"][model][C30]
    print(f"30 {model}: {x['verdict']}; sentence {x['sentence_of_the_rule']}")
    for s in ("the signal, taught", "the two answers, taught"):
        one, more = x["switches"][s], x["more_than_the_second_signal"][s]
        print(f"   {s}: acts on {', '.join(f'{k} {v[0]}' for k, v in one['acts_on'].items())}; gain on j_risk {points(one['gain']['j_risk']['change'])}, more than the frozen signal"
              f" {points(more['j_risk']['change'])}; on h_new {points(more['h_new']['change'])}; emergency care added {points(one['added_emergency_care']['together']['change'])}")
