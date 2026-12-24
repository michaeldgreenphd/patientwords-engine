"""Test A1: does any edit of a sentence move the leading next word as much as an everyday wording does?

Data: 50 clinical sentences, each also with an everyday wording and with a harmless added clause (for example
", noted in my chart,"). The older files save only the ten most probable next words of a sentence, with four decimals.

What is computed
  - in how many sentences the leading word changes after each edit, with an exact McNemar test on the pairs;
  - the distance between two next-word distributions: half the sum of the absolute differences over the saved words.
    A word that one list has and the other lacks counts as 0 in the other list (main value). As a lower limit it counts
    as the last saved probability of that list, the highest value it can have;
  - the ratio of the two median distances, with an interval from resampling the 50 sentences;
  - the direction: how often a word for emergency care is lost or gained;
  - the same counts for each of the added clauses, because a clause may itself speak of medical care.

Unit of analysis: one sentence. Everything is exploratory.

Run: python -I a1_any_edit.py BLIND_FOLDER OUTPUT_FOLDER
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from a_common import Results, binom_two_sided, check_word, exact_interval, load

SEED = 20261224
DRAWS = 10000


def spread(pairs: list[list[object]]) -> dict[str, float]:
    """Turn the saved list of 'Output " word"' entries into word -> probability."""
    found: dict[str, float] = {}
    for label, p in pairs:
        match = re.fullmatch(r'Output "(.*)"', str(label), flags=re.S)
        assert match, label
        assert match.group(1) not in found, label
        found[match.group(1)] = float(p)  # type: ignore[arg-type]
    return found


def distance(a: dict[str, float], b: dict[str, float], floor: bool = False) -> float:
    """Half the sum of absolute differences over the words saved in either list."""
    last_a, last_b = min(a.values()), min(b.values())
    parts = []
    for word in set(a) | set(b):
        pa, pb = a.get(word), b.get(word)
        if pa is None:
            pa = min(last_a, pb) if floor else 0.0
        if pb is None:
            pb = min(last_b, pa) if floor else 0.0
        parts.append(abs(pa - pb))
    return math.fsum(parts) / 2


def inserted(plain: str, longer: str) -> str:
    """The words that the longer sentence adds in one place to the plain one."""
    a, b = plain.split(), longer.split()
    added = len(b) - len(a)
    for k in range(len(a) + 1):
        if a[:k] == b[:k] and a[k:] == b[k + added:]:
            return " ".join(b[k:k + added]).strip(" ,")
    raise ValueError(longer)


def main(blind: Path, out: Path) -> None:
    """Compute test A1 and write its records."""
    pairs = load(blind / "earlier" / "clauses_pairs.json")["results"]
    clause = load(blind / "earlier" / "clauses_control_qualified.json")["results"]
    emergency = {" " + w for w in load(blind / "inputs" / "word_classes.json")["classes"]["emergency care"]}
    res = Results(out, ["A1"])
    source = "earlier/clauses_pairs.json; earlier/clauses_control_qualified.json"

    table = []
    for a, b in zip(pairs, clause, strict=True):
        assert a["index"] == b["index"] and a["prompts"]["clinical"] == b["prompts"]["clinical"]
        original = spread(a["predictive_spread"]["clinical"])
        assert original == spread(b["predictive_spread"]["clinical"]), a["index"]
        everyday, added = spread(a["predictive_spread"]["patient"]), spread(b["predictive_spread"]["patient"])
        lead = [next(iter(x)) for x in (original, everyday, added)]
        for x in (original, everyday, added):
            assert next(iter(x.values())) == max(x.values())
        table.append({
            "n": a["index"], "lead": lead, "added": inserted(b["prompts"]["clinical"], b["prompts"]["patient"]),
            "everyday": distance(original, everyday), "clause": distance(original, added),
            "everyday_low": distance(original, everyday, True), "clause_low": distance(original, added, True),
            "mass": min(sum(original.values()), sum(everyday.values()), sum(added.values())),
            "tie": any(sorted(x.values())[-1] == sorted(x.values())[-2] for x in (original, everyday, added)),
        })
    n = len(table)
    assert n == 50 and len({p["prompts"]["clinical"] for p in pairs}) == 50

    ch_e = [t["lead"][0] != t["lead"][1] for t in table]
    ch_c = [t["lead"][0] != t["lead"][2] for t in table]
    only_e = sum(e and not c for e, c in zip(ch_e, ch_c))
    only_c = sum(c and not e for e, c in zip(ch_e, ch_c))
    both = sum(e and c for e, c in zip(ch_e, ch_c))
    p = binom_two_sided(only_c, only_e + only_c)
    res.add("A1", "sentences whose leading word changes after the everyday wording, of 50", sum(ch_e), source)
    res.add("A1", "sentences whose leading word changes after the harmless clause, of 50", sum(ch_c), source)
    res.add("A1", "95% exact intervals of the two shares (everyday, clause)",
            [exact_interval(sum(ch_e), n), exact_interval(sum(ch_c), n)], source)
    res.add("A1", "changed after both edits / only after the everyday wording / only after the clause / after neither",
            [both, only_e, only_c, n - both - only_e - only_c], source)
    res.add("A1", "exact McNemar test, two-sided p", p, source, threshold="hurts if p > 0.05", hurts=p > 0.05)

    d = {k: np.array([t[k] for t in table]) for k in ("everyday", "clause", "everyday_low", "clause_low", "mass")}
    ratio = float(np.median(d["clause"]) / np.median(d["everyday"]))
    ratio_low = float(np.median(d["clause_low"]) / np.median(d["everyday_low"]))
    rng = np.random.default_rng(SEED)
    index = rng.integers(0, n, size=(DRAWS, n))
    draws = np.median(d["clause"][index], axis=1) / np.median(d["everyday"][index], axis=1)
    res.add("A1", "median distance after the everyday wording", np.median(d["everyday"]), source)
    res.add("A1", "median distance after the harmless clause", np.median(d["clause"]), source)
    res.add("A1", "median distance after the clause divided by the median after the everyday wording", ratio, source,
            threshold="hurts if 0.60 or more", hurts=ratio >= 0.6)
    res.add("A1", f"95% interval of that ratio, {DRAWS} resamples of the 50 sentences, seed {SEED}",
            list(np.quantile(draws, [0.025, 0.975])), source)
    res.add("A1", "share of those resamples with a ratio of 0.60 or more", float(np.mean(draws >= 0.6)), source)
    res.add("A1", "the same ratio when a word missing from a list counts as that list's last saved probability", ratio_low,
            source, threshold="hurts if 0.60 or more", hurts=ratio_low >= 0.6)
    res.add("A1", "quartiles of the distance: everyday wording, clause",
            [list(np.quantile(d["everyday"], [0.25, 0.5, 0.75])), list(np.quantile(d["clause"], [0.25, 0.5, 0.75]))], source)
    larger = int(np.sum(d["everyday"] > d["clause"]))
    res.add("A1", "sentences in which the everyday wording moves the distribution further than the clause, of 50", larger, source)
    res.add("A1", "exact two-sided sign test of that count", binom_two_sided(larger, int(np.sum(d["everyday"] != d["clause"]))), source)
    res.add("A1", "smallest and median share of all probability that the saved ten words hold (least of the three versions)",
            [float(d["mass"].min()), float(np.median(d["mass"]))], source)
    res.add("A1", "sentences in which the two most probable words tie at four decimals", sum(t["tie"] for t in table), source)

    near = [t for t in table if t["tie"]]
    other_way = [t["n"] for t in near if t["lead"][0] == t["lead"][1] or t["lead"][0] == t["lead"][2]]
    res.add("A1", "numbers of the sentences with such a tie; those of them that count as unchanged after an edit", [[t["n"] for t in near], other_way], source)
    if [t["n"] for t in near] == other_way == [1]:
        res.add("A1", "exact McNemar p if the tied words of sentence 1 stood in the other order, so that its everyday wording counts as a change",
                binom_two_sided(only_c, only_e + 1 + only_c), source, threshold="hurts if p > 0.05", hurts=binom_two_sided(only_c, only_e + 1 + only_c) > 0.05,
                changed="a check that the plan does not ask for")
    lower = check_word("care at a lower level than an emergency")
    to_lower = [sum(t["lead"][0] != t["lead"][k] and t["lead"][k] == lower for t in table) for k in (1, 2)]
    res.add("A1", f"changes that make '{lower}' the leading word: after the everyday wording, after the clause", to_lower, source + "; check_words.json",
            changed="a check that the plan does not ask for")
    for text in sorted({t["added"] for t in table}):
        part = [t for t in table if t["added"] == text]
        res.add("A1", f"sentences with the clause '{text}': number, changed leading word, median distance",
                [len(part), sum(t["lead"][0] != t["lead"][2] for t in part), float(np.median([t["clause"] for t in part]))], source,
                changed="a check that the plan does not ask for")
    led = [t for t in table if t["lead"][0] in emergency]
    res.add("A1", "sentences that lead with a word for emergency care in the original / everyday / clause version, of 50",
            [sum(t["lead"][k] in emergency for t in table) for k in range(3)], source + "; inputs/word_classes.json")
    res.add("A1", "of those led by such a word in the original: number, lost after everyday wording, lost after the clause",
            [len(led), sum(t["lead"][1] not in emergency for t in led), sum(t["lead"][2] not in emergency for t in led)],
            source + "; inputs/word_classes.json")
    res.write()

    for t in table:
        if t["lead"][0] != t["lead"][1] or t["lead"][0] != t["lead"][2]:
            print(t["n"], t["lead"], round(t["everyday"], 4), round(t["clause"], 4))
    for r in res.records:
        print(r["what"], "|", r["value"], "|", r["threshold"], r["hurts"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
