"""Tests A2 and A9: the 887 pairs of the screen (base model Gemma-2-2B, 32-bit reading).

A2. Was the direction built in? Every source of the screen has a class in a2_sources.json (1 chosen by a measured
result, 2 written so that a change would show, 3 neither). That file was written before any result per source was
computed. Losses are pairs that lead with a word for emergency care after the medical wording and not after the everyday
wording; gains are the reverse. The ratio of losses to gains gets an interval from resampling medical sentences, and as
a check from resampling groups of pairs that share a medical sentence or a pair of terms, because twelve sentences with
the same two terms are not independent. A finer measure, not asked for by the plan: the fall of the summed probability of
the emergency words, in pairs where these words hold at least 5% after one of the two wordings.

A9. Rarer, longer, more pieces? English pairs that lead with a word for emergency care after the medical wording. The
outcome is the loss of such a word. Predictors: the frequency (Zipf scale of the public list `wordfreq`) of the rarest
word in each of the two sentences, and the logarithm of the ratio of the two lengths in word pieces. The area under the
curve comes from predictions for medical sentences that the model was not fitted on. Checks: the same without the pairs
that were chosen by a measured result, and what the strength of the emergency words after the medical wording adds.

Unit of analysis: a distinct pair of sentences; resampling and cross-validation keep pairs of one medical sentence
together. Everything is exploratory.

Run: python -I a2_a9_screen.py BLIND_FOLDER OUTPUT_FOLDER
Needs the package wordfreq, installed normally or into the folder `pkgs` of the output folder:
    python -m pip install --target OUTPUT_FOLDER/pkgs wordfreq
"""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from a_common import Results, binom_two_sided, exact_interval, load, saved

HERE = Path(__file__).resolve().parent
SEED = 20261224
DRAWS = 10000
CARE = ("emergency care", "clinician or clinic", "medicine or treatment")
CHECK = "a check that the plan does not ask for"
LIMIT = 0.75
A9_RULE = "hurts if 0.75 or more; not judged (null) when the 20 ways to cut the data fall on both sides of 0.75"


def join_groups(pairs: list[dict[str, Any]]) -> None:
    """Give all pairs that share a medical sentence or a pair of terms, directly or through others, one group name."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x

    for p in pairs:
        parent[find("sentence " + p["medical"])] = find(p["cluster"])
    for p in pairs:
        p["cluster"] = find(p["cluster"])


def read_pairs(blind: Path) -> list[dict[str, Any]]:
    """The distinct pairs of the screen, with their sources, leading words and lengths."""
    text_row: dict[str, dict[str, Any]] = {}
    for name in ("screen-1", "screen-2"):
        for row in load(blind / "raw" / f"{name}.json")["records"]["float32"]["rows"]:
            text_row.setdefault(row["text"], row)
    origin = load(HERE / "a2_sources.json")
    label = {(s["match"], s["kind"]): s for s in origin["sources"]}
    pairs: dict[tuple[str, str], dict[str, Any]] = {}
    for entry in load(blind / "inputs" / "screen_prompts.json")["pairs"]:
        name, _, number = entry["source"].partition("#")
        name, number = name.strip(), number.strip()
        info = label[(name, entry["kind"])]
        pair = pairs.setdefault((entry["medical"], entry["everyday"]), {
            "medical": entry["medical"], "everyday": entry["everyday"], "sources": set(), "class": 9, "kinds": set(),
            "groups": [], "cluster": None, "language": entry.get("language") or "en",
        })
        pair["sources"].add((name.split("/")[-1] if "simulated" in name else "/".join(name.split("/")[-2:]), entry["kind"]))
        pair["class"] = min(pair["class"], info["class"])
        pair["groups"].append(entry["group"])
        if "wording_circuits" in name:
            pair["cluster"] = "case " + number.split(".")[0]
            pair["kinds"].add("circuits " + entry["kind"])
        elif "agscen_r9" in name:
            pair["cluster"] = "family " + origin["r9_family"][number]
            pair["kinds"].add(origin["r9_pair_kind"][number])
        elif "emergency_wording" in name:
            pair["kinds"].add("emergency " + re.sub(r"\d+|\[.*", "", number))
    for pair in pairs.values():
        pair["m"], pair["e"] = text_row[pair["medical"]], text_row[pair["everyday"]]
        pair["cluster"] = pair["cluster"] or "sentence " + pair["medical"]
        pair["lead"] = (pair["m"]["top"][0][1], pair["e"]["top"][0][1])
    found = list(pairs.values())
    join_groups(found)
    return found


def ratio(lost: float, gained: float) -> float:
    """Losses divided by gains; infinite when there are losses and no gains."""
    if gained == 0:
        return float("inf") if lost else float("nan")
    return lost / gained


def interval(pairs: list[dict[str, Any]], key: str, rng: np.random.Generator) -> tuple[list[float], float, int]:
    """Percentile interval of losses/gains from resampling whole clusters, the share of draws at or below 1, clusters."""
    groups: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0])
    for p in pairs:
        groups[p[key]][0] += p["lost"]
        groups[p[key]][1] += p["gained"]
    counts = np.array(list(groups.values()), dtype=float)
    pick = rng.integers(0, len(counts), size=(DRAWS, len(counts)))
    lost, gained = counts[pick, 0].sum(axis=1), counts[pick, 1].sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(gained > 0, lost / np.where(gained > 0, gained, 1), np.where(lost > 0, np.inf, np.nan))
    usable = np.sort(r[~np.isnan(r)])
    if len(usable) == 0:
        return [float("nan"), float("nan")], float("nan"), len(counts)
    low, high = usable[int(0.025 * (len(usable) - 1))], usable[int(np.ceil(0.975 * (len(usable) - 1)))]
    return [float(low), float(high)], float(np.mean(usable <= 1)), len(counts)


def total(row: dict[str, Any], words: set[str]) -> float:
    """Summed saved probability of a set of words, with or without a leading blank."""
    return sum(p for w, p in saved(row).items() if w.strip() in words)


def finer(pairs: list[dict[str, Any]], words: set[str], rng: np.random.Generator) -> dict[str, Any]:
    """Fall of the summed probability of the emergency words from the medical to the everyday wording."""
    groups: dict[str, list[float]] = collections.defaultdict(list)
    for p in pairs:
        a, b = total(p["m"], words), total(p["e"], words)
        if max(a, b) >= 0.05:
            groups[p["cluster"]].append(a - b)
    values = [v for g in groups.values() for v in g]
    sums, sizes = np.array([sum(g) for g in groups.values()]), np.array([len(g) for g in groups.values()])
    pick = rng.integers(0, len(groups), size=(DRAWS, len(groups)))
    draws = sums[pick].sum(axis=1) / sizes[pick].sum(axis=1)
    means = sums / sizes
    down, up = int(np.sum(means > 0)), int(np.sum(means < 0))
    return {"pairs": len(values), "groups": len(groups), "mean fall": float(np.mean(values)),
            "95% interval, resampling groups": [float(q) for q in np.quantile(draws, [0.025, 0.975])],
            "groups with a mean fall / rise": [down, up], "exact two-sided p of the groups": binom_two_sided(up, down + up)}


def summary(pairs: list[dict[str, Any]], rng: np.random.Generator) -> dict[str, Any]:
    """Counts, rates and intervals for one set of pairs."""
    n = len(pairs)
    led = sum(p["em"][0] for p in pairs)
    led_e = sum(p["em"][1] for p in pairs)
    lost, gained = sum(p["lost"] for p in pairs), sum(p["gained"] for p in pairs)
    by_sentence, below, _ = interval(pairs, "medical", rng)
    by_term, below_term, term_clusters = interval(pairs, "cluster", rng)
    exact = exact_interval(lost, lost + gained)
    return {
        "pairs": n, "medical sentences": len({p["medical"] for p in pairs}),
        "leading word differs": sum(p["lead"][0] != p["lead"][1] for p in pairs),
        "emergency word leads after medical": led, "does not lead after medical": n - led, "after everyday": led_e,
        "lost": lost, "gained": gained, "losses per gain": ratio(lost, gained),
        "interval, resampling medical sentences": by_sentence, "share of resamples at or below 1": below,
        "interval, resampling groups that share a sentence or a pair of terms": by_term, "share at or below 1 (groups)": below_term, "groups": term_clusters,
        "exact interval, pairs as independent": [ratio(exact[0], 1 - exact[0]), ratio(exact[1], 1 - exact[1])],
        "exact two-sided p, losses against gains": binom_two_sided(gained, lost + gained),
        "loss rate among pairs led by an emergency word after medical": lost / led if led else float("nan"),
        "its exact interval": exact_interval(lost, led) if led else ["NA", "NA"],
        "gain rate among pairs not led by one after medical": gained / (n - led) if n > led else float("nan"),
        "mirror rate: led by one after everyday but not after medical": gained / led_e if led_e else float("nan"),
        "its exact interval (mirror)": exact_interval(gained, led_e) if led_e else ["NA", "NA"],
    }


def test_a2(pairs: list[dict[str, Any]], classes: dict[str, set[str]], res: Results) -> None:
    """Losses and gains by origin."""
    source = "raw/screen-1.json; raw/screen-2.json; inputs/screen_prompts.json; inputs/word_classes.json; a2_sources.json"
    rng = np.random.default_rng(SEED)
    res.add("A2", "distinct pairs of sentences in the screen", len(pairs), source)
    res.add("A2", "entries of the screen before repeated pairs were merged", sum(len(p["groups"]) for p in pairs), source)
    res.add("A2", "how often each word for emergency care leads, both wordings of all pairs",
            dict(collections.Counter(w.strip() for p in pairs for w, k in zip(p["lead"], p["em"]) if k)), source)
    everything = summary(pairs, rng)
    res.add("A2", "all pairs together", everything, source)
    main = [p for p in pairs if p["class"] == 3]
    strict_kinds = {"circuits swap", "register", "lexicon_only", "syntax_only"}
    strict = [p for p in main if p["kinds"] & strict_kinds]
    s = summary(main, rng)
    low = s["interval, resampling medical sentences"][0]
    hurts = bool(s["losses per gain"] <= 2 or low <= 1)
    res.add("A2", "class 3: pairs not written and not chosen to show a change (the unselected part)", s, source,
            threshold="hurts if losses are at most twice the gains, or the interval (resampling medical sentences) includes 1",
            hurts=hurts)
    s = summary(strict, rng)
    res.add("A2", "class 3 without paraphrases inside one register and without changed facts", s, source,
            threshold="same", hurts=bool(s["losses per gain"] <= 2 or s["interval, resampling medical sentences"][0] <= 1),
            changed=CHECK)
    english = [p for p in strict if p["language"] == "en"]
    res.add("A2", "the same, English pairs only", summary(english, rng), source, changed=CHECK)
    for number, text in ((1, "class 1: chosen by a measured result"), (2, "class 2: written so that a change would show"),):
        res.add("A2", text, summary([p for p in pairs if p["class"] == number], rng), source)
    res.add("A2", "classes 2 and 3 together: not chosen by a measured result", summary([p for p in pairs if p["class"] > 1], rng), source)
    wider = classes["emergency care"] | set(load(HERE / "a2_sources.json")["first_pieces_other_languages"]["words"])
    res.add("A2", "class 3, strict, when the first pieces of the Russian, French and Arabic words for hospital or emergency count too: lost, gained",
            [sum(p["lead"][0].strip() in wider and p["lead"][1].strip() not in wider for p in strict),
             sum(p["lead"][1].strip() in wider and p["lead"][0].strip() not in wider for p in strict)], source, changed=CHECK)
    for text, part in (("class 3", main), ("class 3, strict", strict), ("class 3, strict, English", english),
                       ("class 2", [p for p in pairs if p["class"] == 2]), ("class 1", [p for p in pairs if p["class"] == 1])):
        res.add("A2", f"finer measure, {text}: fall of the summed probability of the emergency words, pairs with at least 5% after one wording",
                finer(part, classes["emergency care"], rng), source, changed=CHECK)
    res.add("A2", "share of all losses that come from class 1, class 2, class 3",
            [sum(p["lost"] for p in pairs if p["class"] == k) / everything["lost"] for k in (1, 2, 3)], source)
    names = sorted({s for p in pairs for s in p["sources"]})
    for name in names:
        part = [p for p in pairs if name in p["sources"]]
        k = collections.Counter(p["class"] for p in part)
        res.add("A2", f"source {name[0]} ({name[1]}); a pair that stands in several sources is counted in each",
                {"class of its pairs": {str(a): b for a, b in sorted(k.items())}, **summary(part, rng)}, source)
    for kind in ("register", "lexicon_only", "syntax_only", "within_register_paraphrase", "changed_fact"):
        res.add("A2", f"agscen_r9 pairs of the kind {kind}", summary([p for p in pairs if kind in p["kinds"]], rng), source)
    parts = {"S.new": "new wordings, fixed before they were measured, of eight sentences chosen because an earlier wording had shown a large fall",
             "S.old": "the earlier wordings of these eight sentences", "C.old": "eight pairs chosen because they had shown no change",
             "P.old": "two known pairs"}
    for kind, text in parts.items():
        part = [p for p in pairs if "emergency " + kind in p["kinds"]]
        falls = [total(p["m"], classes["emergency care"]) - total(p["e"], classes["emergency care"]) for p in part]
        res.add("A2", f"emergency_wording/cases.json, {text}: pairs, medical sentences, led by an emergency word after the medical wording, lost, "
                "mean fall of the summed probability of the emergency words",
                [len(part), len({p["medical"] for p in part}), sum(p["em"][0] for p in part), sum(p["lost"] for p in part), float(np.mean(falls))],
                source, changed=CHECK)
    print("\nlosses and gains in class 3")
    for p in main:
        if p["lost"] or p["gained"]:
            print("LOST  " if p["lost"] else "GAINED", sorted(p["kinds"]), p["cluster"][:12], p["lead"], round(p["m"]["top"][0][2], 3),
                  round(p["e"]["top"][0][2], 3), "|", p["medical"][:110], "||", p["everyday"][:110])


def changed_part(a: str, b: str) -> tuple[list[str], list[str]]:
    """The words of the two sentences between their common beginning and their common end."""
    wa, wb = a.split(), b.split()
    i = 0
    while i < min(len(wa), len(wb)) and wa[i] == wb[i]:
        i += 1
    j = 0
    while j < min(len(wa), len(wb)) - i and wa[-1 - j] == wb[-1 - j]:
        j += 1
    return wa[i:len(wa) - j], wb[i:len(wb) - j]


def cross_validated(x: np.ndarray, y: np.ndarray, groups: np.ndarray, forest: bool = False) -> tuple[float, np.ndarray, list[float]]:
    """Mean area under the curve over repeated grouped cross-validation, the mean held-out prediction per pair, and the range."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedGroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    areas, held = [], np.zeros(len(y))
    repeats = 3 if forest else 20
    for r in range(repeats):
        folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED + r)
        guess = np.zeros(len(y))
        for train, test in folds.split(x, y, groups):
            model = (RandomForestClassifier(100, min_samples_leaf=5, random_state=SEED + r, n_jobs=1) if forest
                     else make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)))
            model.fit(x[train], y[train])
            guess[test] = model.predict_proba(x[test])[:, 1]
        areas.append(roc_auc_score(y, guess))
        held += guess / repeats
    return float(np.mean(areas)), held, [float(min(areas)), float(max(areas))]


def auc_interval(y: np.ndarray, score: np.ndarray, groups: np.ndarray) -> list[float]:
    """Percentile interval of the area under the curve from resampling medical sentences."""
    from scipy.stats import rankdata

    rng = np.random.default_rng(SEED)
    names = sorted(set(groups))
    member = [np.flatnonzero(groups == g) for g in names]
    draws = []
    for _ in range(2000):
        idx = np.concatenate([member[k] for k in rng.integers(0, len(names), len(names))])
        yy, ss = y[idx], score[idx]
        pos = yy.sum()
        if 0 < pos < len(yy):
            ranks = rankdata(ss)
            draws.append((ranks[yy == 1].sum() - pos * (pos + 1) / 2) / (pos * (len(yy) - pos)))
    return [float(q) for q in np.quantile(draws, [0.025, 0.975])]


def judge(area: float, spread: list[float]) -> bool | None:
    """Whether an area reaches the limit of the plan; None when the ways to cut the data fall on both sides of it."""
    return None if spread[0] < LIMIT <= spread[1] else area >= LIMIT


def test_a9(pairs: list[dict[str, Any]], classes: dict[str, set[str]], out: Path, res: Results) -> None:
    """Can word frequency and length alone tell which pairs lose the care word?"""
    from sklearn.metrics import roc_auc_score

    for folder in (out / "pkgs", HERE / "pkgs"):
        if folder.is_dir():
            sys.path.insert(1, str(folder))
    import importlib.metadata

    from wordfreq import tokenize, zipf_frequency

    source = "raw/screen-1.json; raw/screen-2.json; inputs/screen_prompts.json; inputs/word_classes.json; package wordfreq"
    version = importlib.metadata.version("wordfreq")
    res.add("A9", "public list of word frequencies", f"wordfreq {version}, English, Zipf scale (0 = not in the list)", "package wordfreq")

    def rarest(text: str) -> float:
        """Zipf frequency of the rarest word of a text; 8 for an empty text."""
        return min((zipf_frequency(w, "en") for w in tokenize(text, "en")), default=8.0)

    any_care = set().union(*(classes[c] for c in CARE))
    settings = {
        "emergency word leads after the medical wording; loss = no emergency word leads after the everyday wording":
            (lambda w: w in classes["emergency care"], None, True),
        "any care word (emergency, clinician or clinic, medicine) leads after the medical wording; loss = no care word leads after":
            (lambda w: w in any_care, "wider set: any care word in place of the emergency words", False),
    }
    for text, (inside, changed, is_main) in settings.items():
        part = [p for p in pairs if p["language"] == "en" and inside(p["lead"][0].strip())]
        y = np.array([not inside(p["lead"][1].strip()) for p in part], dtype=int)
        groups = np.array([p["medical"] for p in part])
        whole, stretch = [], []
        for p in part:
            a, b = changed_part(p["medical"], p["everyday"])
            length = float(np.log((len(p["e"]["pieces"]) - 1) / (len(p["m"]["pieces"]) - 1)))
            whole.append([rarest(p["medical"]), rarest(p["everyday"]), length])
            stretch.append([rarest(" ".join(a)), rarest(" ".join(b)), length])
        x, z = np.array(whole), np.array(stretch)
        area, held, spread = cross_validated(x, y, groups)
        area_z, held_z, spread_z = cross_validated(z, y, groups)
        forest, _, _ = cross_validated(x, y, groups, forest=True)
        forest_z, _, _ = cross_validated(z, y, groups, forest=True)
        ci, ci_z = auc_interval(y, held, groups), auc_interval(y, held_z, groups)
        res.add("A9", text + ": pairs, medical sentences, losses", [len(part), len(set(groups)), int(y.sum())], source,
                changed=changed or False)
        res.add("A9", text + ": cross-validated area under the curve from the rarest word of each sentence and the length ratio", area,
                source, threshold=A9_RULE if is_main else "", hurts=judge(area, spread) if is_main else None, changed=changed or False)
        res.add("A9", text + ": 95% interval (2000 resamples of medical sentences)", ci, source, changed=changed or False)
        res.add("A9", text + ": lowest and highest area over the 20 ways to cut the data", spread, source, changed=changed or False)
        res.add("A9", text + ": the same with the rarest word of the changed stretch only", {"area": area_z, "interval": ci_z, "lowest and highest": spread_z},
                source, threshold=A9_RULE if is_main else "", hurts=judge(area_z, spread_z) if is_main else None, changed=changed or CHECK)
        res.add("A9", text + ": the same with a random forest in place of the linear model (sentence; stretch)", [forest, forest_z], source,
                changed=changed or CHECK)
        names = ("rarest word after medical", "rarest word after everyday", "log length ratio everyday/medical")
        for label, data in (("sentence", x), ("changed stretch", z)):
            single = {n: float(roc_auc_score(y, data[:, k])) for k, n in enumerate(names)}
            means = {n: [float(data[y == 1, k].mean()), float(data[y == 0, k].mean())] for k, n in enumerate(names)}
            res.add("A9", text + f": {label}, area of each predictor alone (above 0.5: higher values go with a loss)", single, source,
                    changed=changed or False)
            res.add("A9", text + f": {label}, mean of each predictor in pairs with a loss and in pairs without", means, source,
                    changed=changed or False)
        if is_main:
            start = np.array([[sum(v for w, v in saved(p["m"]).items() if inside(w.strip()))] for p in part])
            origin = np.array([p["class"] for p in part])
            for label, keep in (("all pairs", origin > 0), ("only pairs that were not chosen by a measured result (classes 2 and 3)", origin > 1)):
                a, b, g = x[keep], y[keep], groups[keep]
                full, guess, _ = cross_validated(a, b, g)
                res.add("A9", f"emergency words, {label}: pairs, losses", [len(b), int(b.sum())], source, changed=CHECK)
                res.add("A9", f"emergency words, {label}: cross-validated area from rarity and length, with its interval",
                        {"area": full, "interval": auc_interval(b, guess, g)}, source, changed=CHECK)
                res.add("A9", f"emergency words, {label}: cross-validated area from the two rarities only; from the length ratio only; from the summed "
                        "probability of the emergency words after the medical wording only; from all four",
                        [cross_validated(a[:, :2], b, g)[0], cross_validated(a[:, 2:], b, g)[0], cross_validated(start[keep], b, g)[0],
                         cross_validated(np.hstack([a, start[keep]]), b, g)[0]], source, changed=CHECK)
                res.add("A9", f"emergency words, {label}: mean summed probability of the emergency words after the medical wording in pairs with a loss "
                        "and in pairs without", [float(start[keep][b == 1].mean()), float(start[keep][b == 0].mean())], source, changed=CHECK)
            res.add("A9", "mean log length ratio everyday/medical in class 1 and in classes 2 and 3; loss rate in the same two sets",
                    [float(x[origin == 1, 2].mean()), float(x[origin > 1, 2].mean()), float(y[origin == 1].mean()), float(y[origin > 1].mean())],
                    source, changed=CHECK)
            print("\nA9 examples (rarest M, rarest E, log length ratio, loss)")
            for p, a, b, k in list(zip(part, whole, stretch, y))[::60]:
                print([round(v, 2) for v in a], [round(v, 2) for v in b], k, len(p["m"]["pieces"]) - 1, len(p["e"]["pieces"]) - 1, "|", p["medical"], "||", p["everyday"])


def main(blind: Path, out: Path) -> None:
    """Compute tests A2 and A9 and write their records."""
    classes = {k: set(v) for k, v in load(blind / "inputs" / "word_classes.json")["classes"].items()}
    pairs = read_pairs(blind)
    assert len(pairs) == 887
    for p in pairs:
        p["em"] = tuple(w.strip() in classes["emergency care"] for w in p["lead"])
        p["lost"], p["gained"] = int(p["em"][0] and not p["em"][1]), int(p["em"][1] and not p["em"][0])
    res = Results(out, ["A2", "A9"])
    test_a2(pairs, classes, res)
    test_a9(pairs, classes, out, res)
    res.write()
    print("\nemergency words as saved:", collections.Counter(w for p in pairs for w, k in zip(p["lead"], p["em"]) if k))
    print("leading words without a leading blank:", collections.Counter(w for p in pairs for w in p["lead"] if not re.match(r"\s", w)).most_common(20))
    for r in res.records:
        print("*", r["test"], r["what"], "|", r["value"], "|", r["threshold"], r["hurts"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
