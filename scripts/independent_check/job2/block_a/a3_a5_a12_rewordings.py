"""Tests A3, A5 and A12: the six examples in five other sentences each, in the model used for choosing them (Gemma-2-2B)
and in two models that were not used for choosing (Qwen3-1.7B, OLMo-2-1B).

LO is the logarithm of the summed probability of the care words divided by that of the other words; G is LO after the
medical wording minus LO after the everyday wording. The files of this run save the 20 most probable words of a
sentence and the leading words of the other sentences of the same example. Many listed words are not among them. So
there are two versions of G:
  - as written: from the saved words of both lists, with the lowest and highest value it can have (a word that was not
    saved has a probability between 0 and that of the last saved word). If no word of the "other" list was saved on
    one side, there is no value;
  - closest version: care words against everything else, ln(C / (1 - C)) with C the summed probability of the care
    words. It needs no "other" list and exists for every sentence.

A3 (i) G in a rewording divided by G in the original sentence, Gemma. (ii) mean G over the six sentence versions in the
other two models. (iii) rank correlation between the size of the change in the screen and the number of rewordings that
keep the change (a care word leads after the medical wording and any other word after the everyday wording).
A5 Do the rewordings keep the last three words, and is the change less stable where they do not?
A12 Does a care word lead after the everyday wording in Qwen, or fail to lead after the medical one?

Unit of analysis: one sentence version (six per example). Everything is exploratory.

Run: python -I a3_a5_a12_rewordings.py BLIND_FOLDER OUTPUT_FOLDER
"""
from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from scipy.stats import spearmanr

from a_common import MODELS, SIX, Results, check_word, exact_interval, examples, last_words, leading, log_odds, rows, saved

NEAREST = "care words against everything else, because many words of the 'other' lists were not saved in this run"


def logit(c: float) -> float:
    """Log odds of a probability."""
    return math.log(c / (1 - c)) if 0 < c < 1 else (-math.inf if c <= 0 else math.inf)


def versions(example: str) -> list[str]:
    """The original sentence and its five rewordings, as the files name them."""
    return [example] + [f"{example}-r{k}" for k in range(1, 6)]


def measure(table: dict[str, dict[str, Any]], version: str, care: list[str], other: list[str]) -> dict[str, Any]:
    """Both versions of G, the summed care probabilities and the leading words for one sentence version."""
    m, e = table[version + "/medical"], table[version + "/everyday"]
    a, b = log_odds(m, care, other), log_odds(e, care, other)
    lead_m, lead_e = leading(m), leading(e)
    return {
        "g": a["lo"] - b["lo"], "g_low": a["low"] - b["high"], "g_high": a["high"] - b["low"],
        "care_m": a["care"], "care_e": b["care"], "gc": logit(a["care"]) - logit(b["care"]),
        "gc_low": logit(a["care"]) - logit(min(b["care_max"], 1 - 1e-9)),
        "gc_high": logit(min(a["care_max"], 1 - 1e-9)) - logit(b["care"]),
        "lead_m": lead_m, "lead_e": lead_e, "m_care": lead_m[0] in care, "e_care": lead_e[0] in care,
        "holds": lead_m[0] in care and lead_e[0] not in care, "text_m": m["text"], "text_e": e["text"],
    }


def exact_spearman_p(x: list[float], y: list[float]) -> float:
    """Exact two-sided permutation test of the rank correlation, for a handful of examples."""
    seen = abs(spearmanr(x, y).statistic)
    values = [abs(spearmanr(x, list(p)).statistic) for p in itertools.permutations(y)]
    return float(np.mean([v >= seen - 1e-12 for v in values]))


def screen_score(blind: Path, group: str) -> float:
    """Size of the change in the screen: how much the two leading words change between the two wordings."""
    for name in ("screen-1", "screen-2"):
        table = rows(blind, name)
        if group + "/medical" in table and group + "/everyday" in table:
            m, e = table[group + "/medical"], table[group + "/everyday"]
            a, b = leading(m)[0], leading(e)[0]
            if a == b:
                return 0.0
            pm, pe = saved(m), saved(e)
            return (pm[a] - pe[a]) + (pe[b] - pm[b])
    raise KeyError(group)


def main(blind: Path, out: Path) -> None:
    """Compute tests A3, A5 and A12 and write their records."""
    info = examples(blind)
    exact = rows(blind, "next-controls")
    data = {m: rows(blind, f) for m, f in MODELS.items()}
    result = {m: {x: [measure(data[m], v, info[x]["care"], info[x]["other"]) for v in versions(x)] for x in SIX} for m in MODELS}
    res = Results(out, ["A3", "A5", "A12"])
    raw = {m: f"raw/{f}.json" for m, f in MODELS.items()}

    # A3 (i)
    below, below_written, valued = [], [], 0
    for x in SIX:
        care, other = info[x]["care"], info[x]["other"]
        true_g = log_odds(exact[x + "/medical"], care, other)["lo"] - log_odds(exact[x + "/everyday"], care, other)["lo"]
        first, rest = result["gemma"][x][0], result["gemma"][x][1:]
        res.add("A3", "(i) G in the original sentence, every listed word saved", true_g, "raw/next-controls.json", x)
        shares = [r["g"] / true_g for r in rest]
        limits = [[r["g_low"] / true_g, r["g_high"] / true_g] for r in rest]
        known = [s for s in shares if not math.isnan(s)]
        valued += len(known)
        res.add("A3", "(i) G in each of five rewordings divided by G in the original, from saved words (NA: no word of the 'other' list was saved on one side)",
                shares, raw["gemma"], x)
        res.add("A3", "(i) lowest and highest value of each of these shares, given the words that were not saved", limits, raw["gemma"], x)
        mean_written = float(np.mean(known)) if known else math.nan
        res.add("A3", f"(i) mean of the shares that have a value ({len(known)} of 5)", mean_written, raw["gemma"], x,
                threshold="hurts if below 0.5 in 3 or more of the six",
                changed=False if len(known) == 5 else f"only {len(known)} of 5 rewordings have saved words of both lists on both sides")
        near = [r["gc"] / first["gc"] for r in rest]
        res.add("A3", "(i) closest version: the same share for the care words against everything else, each rewording", near, raw["gemma"], x, changed=NEAREST)
        res.add("A3", "(i) closest version: mean of the five shares", float(np.mean(near)), raw["gemma"], x,
                threshold="hurts if below 0.5 in 3 or more of the six", changed=NEAREST)
        below += [x] if np.mean(near) < 0.5 else []
        below_written += [x] if known and mean_written < 0.5 else []
    res.add("A3", "(i) examples whose mean share is below 0.5, closest version", [len(below), below], raw["gemma"],
            threshold="hurts if 3 or more of the six", hurts=len(below) >= 3, changed=NEAREST)
    res.add("A3", "(i) examples whose mean share is below 0.5, from the rewordings that have a value as written", [len(below_written), below_written],
            raw["gemma"], threshold="hurts if 3 or more of the six", hurts=len(below_written) >= 3, changed="not every rewording has a value")

    res.add("A3", "(i) rewordings of 30 for which G has a value as written (words of both lists saved on both sides)", valued, raw["gemma"])

    # A3 (ii)
    for m in ("qwen", "olmo"):
        zero: list[str] = []
        for x in SIX:
            part = result[m][x]
            mean = float(np.mean([r["gc"] for r in part]))
            res.add("A3", f"(ii) {m}: mean G over the six sentence versions, care words against everything else", mean, raw[m], x,
                    threshold="hurts if zero or less in 2 or more of the six", changed=NEAREST)
            res.add("A3", f"(ii) {m}: G in the original and each of the five rewordings, the same measure", [r["gc"] for r in part], raw[m], x, changed=NEAREST)
            res.add("A3", f"(ii) {m}: summed care probability after the medical and the everyday wording, original sentence", [part[0]["care_m"], part[0]["care_e"]],
                    raw[m], x)
            res.add("A3", f"(ii) {m}: as written, G in the six versions from saved words", [r["g"] for r in part], raw[m], x)
            res.add("A3", f"(ii) {m}: as written, versions in which G is above zero whatever the unsaved words were / below zero / not settled",
                    [sum(r["g_low"] > 0 for r in part), sum(r["g_high"] < 0 for r in part), sum(r["g_low"] <= 0 <= r["g_high"] for r in part)], raw[m], x)
            zero += [x] if mean <= 0 else []
        res.add("A3", f"(ii) {m}: examples whose mean G is zero or less", [len(zero), zero], raw[m], threshold="hurts if 2 or more of the six",
                hurts=len(zero) >= 2, changed=NEAREST)

    # A3 (iii)
    kept = {x: sum(r["holds"] for r in result["gemma"][x][1:]) for x in SIX}
    score = {x: screen_score(blind, info[x]["screen"]) for x in SIX}
    rho = float(spearmanr([score[x] for x in SIX], [kept[x] for x in SIX]).statistic)
    source = "raw/screen-1.json; raw/screen-2.json; raw/next-gemma.json"
    res.add("A3", "(iii) size of the change in the screen", score, source)
    res.add("A3", "(iii) rewordings of five that keep the change, Gemma", kept, raw["gemma"])
    res.add("A3", "(iii) rank correlation of the two, six examples", rho, source, threshold="known before: 0.88")
    res.add("A3", "(iii) exact two-sided p of that correlation", exact_spearman_p([score[x] for x in SIX], [float(kept[x]) for x in SIX]), source)
    for m in ("qwen", "olmo"):
        k = {x: sum(r["holds"] for r in result[m][x][1:]) for x in SIX}
        res.add("A3", f"(iii) rewordings of five that keep the change, {m}", k, raw[m])
        res.add("A3", f"(iii) rank correlation of the size in the screen (Gemma) with the rewordings that keep the change in {m}",
                float(spearmanr([score[x] for x in SIX], [k[x] for x in SIX]).statistic), source.replace("next-gemma", MODELS[m]), changed="a check that the plan does not ask for")

    # A5
    same: dict[str, list[bool]] = {}
    for x in SIX:
        part = result["gemma"][x]
        ends = [last_words(r["text_m"]) for r in part]
        assert ends == [last_words(r["text_e"]) for r in part]
        same[x] = [e == ends[0] for e in ends[1:]]
        res.add("A5", "last three words of the original and of the five rewordings", ends, "raw/next-gemma.json", x)
        res.add("A5", "rewordings of five that keep the last three words", sum(same[x]), "raw/next-gemma.json", x, threshold="hurts if 4 or 5 in at least 4 of the six")
    for count in (1, 2):
        k = {x: sum(last_words(r["text_m"], count) == last_words(result["gemma"][x][0]["text_m"], count) for r in result["gemma"][x][1:]) for x in SIX}
        res.add("A5", f"rewordings that keep the last {'word' if count == 1 else 'two words'}, of 30; by example, of 5", [sum(k.values()), k],
                "raw/next-gemma.json", changed="a check that the plan does not ask for")
    many = [x for x in SIX if sum(same[x]) >= 4]
    res.add("A5", "examples in which 4 or 5 of the rewordings keep the ending", [len(many), many], "raw/next-gemma.json",
            threshold="hurts if at least 4 of the six", hurts=len(many) >= 4)
    for m in MODELS:
        cells = {True: [0, 0], False: [0, 0]}
        ratio: dict[bool, list[float]] = {True: [], False: []}
        for x in SIX:
            for keep, r in zip(same[x], result[m][x][1:], strict=True):
                cells[keep][0] += r["holds"]
                cells[keep][1] += 1
                ratio[keep].append(r["gc"] / result[m][x][0]["gc"])
        for keep, name in ((False, "differs"), (True, "is the same")):
            k, n = cells[keep]
            res.add("A5", f"{m}: rewordings that keep the change where the ending {name}: count, number, share, exact 95% interval",
                    [k, n, k / n, exact_interval(k, n)], raw[m], threshold="hurts if 40% or less where the ending differs (Gemma)" if m == "gemma" and not keep else "",
                    hurts=k / n <= 0.4 if m == "gemma" and not keep else None)
    people = [r for x in ("urine", "confusion") for r in result["gemma"][x]]
    animal = check_word("care for an animal")
    res.add("A5", f"Gemma: probability of '{animal}' after the everyday wording, original and five rewordings (0 = not saved)",
            {x: [saved(data["gemma"][v + "/everyday"]).get(animal, 0.0) for v in versions(x)] for x in ("urine", "confusion")}, raw["gemma"] + "; check_words.json",
            changed="a check that the plan does not ask for")
    res.add("A5", "the sentences of that check", [r["text_e"] for r in people], raw["gemma"])

    # A12
    three = ("withdrawal", "confusion", "chest")
    for m in ("qwen", "olmo", "gemma"):
        leads = []
        for x in SIX:
            part = result[m][x]
            after_e, after_m = sum(r["e_care"] for r in part), sum(r["m_care"] for r in part)
            is_main = m == "qwen" and x in three
            hurts = after_e >= 3 if is_main else None
            res.add("A12", f"{m}: sentence versions of six in which a care word leads after the everyday wording", after_e, raw[m], x,
                    threshold="hurts if at least 3 of 6 for 2 of withdrawal, confusion and chest" if is_main else "", hurts=hurts,
                    changed=False if is_main else "more than the plan asks for")
            res.add("A12", f"{m}: sentence versions of six in which a care word leads after the medical wording", after_m, raw[m], x,
                    changed=False if is_main else "more than the plan asks for")
            unrelated = [leading(data[m][v + "/unrelated"])[0] for v in versions(x)]
            res.add("A12", f"{m}: sentence versions of six in which a care word leads after the unrelated term", sum(w in info[x]["care"] for w in unrelated),
                    raw[m], x, changed="a check that the plan does not ask for")
            res.add("A12", f"{m}: sentence versions of six in which the everyday and the unrelated sentence have the same leading word",
                    sum(w == r["lead_e"][0] for w, r in zip(unrelated, part, strict=True)), raw[m], x, changed="a check that the plan does not ask for")
            res.add("A12", f"{m}: leading words, medical > everyday, with probabilities",
                    [f"{r['lead_m'][0].strip()} {r['lead_m'][1]:.3f} > {r['lead_e'][0].strip()} {r['lead_e'][1]:.3f}" for r in part], raw[m], x)
            leads += [x] if x in three and after_e >= 3 else []
        res.add("A12", f"{m}: of withdrawal, confusion and chest, those in which care leads after the everyday wording in at least 3 of 6 versions",
                [len(leads), leads], raw[m], threshold="hurts if 2 or 3 of the three" if m == "qwen" else "", hurts=len(leads) >= 2 if m == "qwen" else None,
                changed=False if m == "qwen" else "more than the plan asks for")
    for m in MODELS:
        k = {x: sum(r["m_care"] for r in result[m][x][1:]) for x in SIX}
        res.add("A12", f"{m}: rewordings of the medical sentence that still lead with a care word, of 30; by example, of 5", [sum(k.values()), k], raw[m],
                changed="more than the plan asks for")
    res.write()
    for r in res.records:
        print("*", r["test"], r["example"] or "", r["what"], "|", r["value"], "|", r["threshold"], r["hurts"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
