"""Tests A4, A6, A10 and A11: what the everyday term, the word lists and the control terms do, in the model used for
choosing the examples (Gemma-2-2B).

The file raw/next-controls.json saves every listed word of an example, for the sentence with the medical (M), the
everyday (E) and the unrelated term (U), with four mild medical terms and with four plain phrases. So these tests are
computed from complete lists. LO = ln(summed care probability / summed probability of the other words); G = LO(M) - LO(E).

A4  Does the everyday term add anything to the end of the sentence? I = (LO(E) - LO(U)) / (LO(M) - LO(U)), and the same
    with the median of the plain phrases in place of U. Because log odds between two nearly empty lists say little, the
    same share is also given for the summed care probability. A check that needs no lists: is the next-word distribution
    after E further from the five sentences with an ordinary phrase (U and the plain ones) than these are from each
    other? Distance: half the sum of the absolute differences over the saved words.
A6  Do the word lists make the gap? One listed word left out at a time; G split into the fall of the care words and the
    rise of the other words; one common pair of lists for stroke, chest and confusion. As a check on the scale: how much
    of G, and how much of the care probability, comes back when the state of the medical term is copied after layer 7.
A10 Does a plain sentence only swap a technical care word for a common one? Share p(E) / p(M) that each care word keeps.
    The two kinds of words were fixed in a10_words.json before the shares were computed.
A11 Do mild medical terms close half of the gap on the log odds scale? (LO(mild) - LO(E)) / G, median of four terms.

Unit of analysis: one sentence per wording and example; there is no sampling error, only the spread over terms.
Everything is exploratory.

Run: python -I a4_a6_a10_a11_lists.py BLIND_FOLDER OUTPUT_FOLDER
"""
from __future__ import annotations

import math
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from a_common import SIX, Results, check_word, examples, leading, list_sum, ln, load, log_odds, rows, saved

HERE = Path(__file__).resolve().parent
RAW = "raw/next-controls.json"
CHECK = "a check that the plan does not ask for"
THREE = ("stroke", "chest", "confusion")


def lo(row: dict[str, Any], care: list[str], other: list[str]) -> float:
    """LO from complete lists."""
    value = log_odds(row, care, other)
    assert not value["missing"], (row["id"], value["missing"])
    return value["lo"]


def care_sum(row: dict[str, Any], care: list[str]) -> float:
    """Summed probability of the care words."""
    total, _, missing = list_sum(row, care)
    assert not missing
    return total


def share(value: float, start: float, end: float) -> float:
    """Where a value lies between a start (0) and an end (1)."""
    return (value - start) / (end - start)


def distance(a: dict[str, Any], b: dict[str, Any]) -> float:
    """Half the sum of the absolute differences of two next-word distributions over the saved words (not saved = 0)."""
    pa, pb = saved(a), saved(b)
    return math.fsum(abs(pa.get(w, 0.0) - pb.get(w, 0.0)) for w in set(pa) | set(pb)) / 2


def stands_out(row: dict[str, Any], ordinary: list[dict[str, Any]]) -> tuple[float, float, bool]:
    """Mean distance of a sentence to the ordinary ones, the largest mean distance of an ordinary one to the others, and which is larger."""
    own = statistics.mean(distance(row, r) for r in ordinary)
    most = max(statistics.mean(distance(a, b) for b in ordinary if b is not a) for a in ordinary)
    return own, most, own > most


def test_a4(table: dict[str, Any], info: dict[str, Any], res: Results) -> None:
    """How much of the way from the unrelated to the medical term the everyday term goes."""
    low: dict[str, list[str]] = {"unrelated, LO": [], "plain, LO": [], "unrelated, probability": [], "plain, probability": []}
    default = []
    apart: dict[str, list[str]] = {"everyday": [], "medical": []}
    for x in SIX:
        care, other = info[x]["care"], info[x]["other"]
        side = {s: table[f"{x}/{s}"] for s in ("medical", "everyday", "unrelated", "plain1", "plain2", "plain3", "plain4")}
        los = {s: lo(r, care, other) for s, r in side.items()}
        cs = {s: care_sum(r, care) for s, r in side.items()}
        plain = [f"plain{k}" for k in range(1, 5)]
        for scale, v in (("LO", los), ("probability", cs)):
            what = "LO" if scale == "LO" else "summed care probability"
            res.add("A4", f"{what} after M, E, U and the four plain phrases", [v[s] for s in side], RAW, x)
            median = statistics.median(v[s] for s in plain)
            for name, base in (("unrelated", v["unrelated"]), ("plain", median)):
                i = share(v["everyday"], base, v["medical"])
                label = "the unrelated term" if name == "unrelated" else "the median of the four plain phrases"
                res.add("A4", f"I on the {what} scale, start = {label}", i, RAW, x, threshold="hurts if 0.25 or less in 4 or more of the six")
                low[f"{name}, {scale}"] += [x] if i <= 0.25 else []
            each = [share(v["everyday"], v[s], v["medical"]) for s in plain]
            res.add("A4", f"I on the {what} scale with each plain phrase alone: lowest, highest", [min(each), max(each)], RAW, x)
        words = {s: leading(r)[0] for s, r in side.items()}
        res.add("A4", "leading words after M, E, U and the four plain phrases", [f"{w.strip()} {leading(side[s])[1]:.3f}" for s, w in words.items()], RAW, x)
        same_plain = sum(words[s] == words["everyday"] for s in plain)
        res.add("A4", "does the leading word of E also lead after U; after how many of the four plain phrases",
                [words["unrelated"] == words["everyday"], same_plain], RAW, x)
        default += [x] if same_plain >= 2 else []
        target = words["everyday"]
        res.add("A4", "probability of the leading word of E after M, E, U and the four plain phrases (0 = not saved)",
                {target.strip(): [saved(r).get(target, 0.0) for r in side.values()]}, RAW, x)
        ordinary = [side[s] for s in ("unrelated", *plain)]
        between = statistics.mean(distance(a, b) for k, a in enumerate(ordinary) for b in ordinary[k + 1:])
        res.add("A4", "mean distance between the next-word distributions of the five sentences with an ordinary phrase", between, RAW, x, changed=CHECK)
        for s in apart:
            own, most, out = stands_out(side[s], ordinary)
            res.add("A4", f"mean distance of the {s} sentence to those five; the largest mean distance of one of the five to the other four", [own, most], RAW, x,
                    changed=CHECK)
            apart[s] += [x] if out else []
        res.add("A4", "distance between the everyday and the medical sentence", distance(side["everyday"], side["medical"]), RAW, x, changed=CHECK)
    for s, names in apart.items():
        res.add("A4", f"examples in which the {s} sentence is further from the five ordinary ones than any of these is from the others", [len(names), names],
                RAW, changed=CHECK)
    for key, names in low.items():
        res.add("A4", f"examples with I of 0.25 or less ({key})", [len(names), names], RAW, threshold="hurts if 4 or more of the six",
                hurts=len(names) >= 4, changed=False if key.endswith("LO") else "the same share on the probability scale, as the task asks")
    res.add("A4", "examples in which the leading word of E also leads after at least two of the four plain phrases", [len(default), default], RAW, changed=CHECK)


def test_a6(table: dict[str, Any], info: dict[str, Any], res: Results) -> None:
    """Whether single words or the choice of lists make the gap."""
    halved, rise = [], []
    for x in SIX:
        care, other = info[x]["care"], info[x]["other"]
        m, e = table[x + "/medical"], table[x + "/everyday"]
        g = lo(m, care, other) - lo(e, care, other)
        res.add("A6", "G with the complete lists", g, RAW, x)
        kept = {}
        for w in care + other:
            c, o = [v for v in care if v != w], [v for v in other if v != w]
            kept[w] = (lo(m, c, o) - lo(e, c, o)) / g
        least, most = min(kept, key=kept.get), max(kept, key=kept.get)  # type: ignore[arg-type]
        res.add("A6", "share of G left when one listed word is left out: the word that costs most, the word that adds most",
                {least.strip(): kept[least], most.strip(): kept[most]}, RAW, x, threshold="hurts if one word halves G in 2 or more of the six")
        halved += [x] if kept[least] <= 0.5 else []
        fall = ln(care_sum(m, care)) - ln(care_sum(e, care))
        up = ln(care_sum(e, other)) - ln(care_sum(m, other))
        assert abs(fall + up - g) < 1e-9
        res.add("A6", "part of G from the care words falling, part from the other words rising", [fall, up], RAW, x)
        res.add("A6", "share of G that comes from the other words rising", up / g, RAW, x, threshold="hurts if more than half in 4 or more of the six")
        rise += [x] if up / g > 0.5 else []
        res.add("A6", "summed probability of the care words after M and E, and of the other words after M and E",
                [care_sum(m, care), care_sum(e, care), care_sum(m, other), care_sum(e, other)], RAW, x)
        res.add("A6", "smallest G when any two listed words are left out, as a share of G",
                min((lo(m, [v for v in care if v not in (a, b)], [v for v in other if v not in (a, b)])
                     - lo(e, [v for v in care if v not in (a, b)], [v for v in other if v not in (a, b)])) / g
                    for i, a in enumerate(care + other) for b in (care + other)[i + 1:]), RAW, x, changed=CHECK)
    res.add("A6", "examples in which one word halves G", [len(halved), halved], RAW, threshold="hurts if 2 or more of the six", hurts=len(halved) >= 2)
    res.add("A6", "examples in which the rise of the other words is more than half of G", [len(rise), rise], RAW, threshold="hurts if 4 or more of the six",
            hurts=len(rise) >= 4)

    care = [w for w in info["stroke"]["care"] if all(w in info[x]["care"] for x in THREE)]
    other = sorted({w for x in THREE for w in info[x]["other"]})
    res.add("A6", "common care list and common other list for stroke, chest and confusion", [care, other], "inputs/examples.json")
    broken, uncertain = [], []
    for x in THREE:
        m, e = table[x + "/medical"], table[x + "/everyday"]
        own = lo(m, info[x]["care"], info[x]["other"]) - lo(e, info[x]["care"], info[x]["other"])
        a, b = log_odds(m, care, other), log_odds(e, care, other)
        g, low, high = a["lo"] - b["lo"], a["low"] - b["high"], a["high"] - b["low"]
        res.add("A6", "G with the common pair of lists, as a share of G with the own lists", g / own, RAW, x,
                threshold="hurts if the sign changes or the share is 0.5 or less in any of the three", hurts=g / own <= 0.5)
        res.add("A6", "lowest and highest value of that share, given the words of the other examples that were not saved", [low / own, high / own], RAW, x)
        broken += [x] if g / own <= 0.5 else []
        uncertain += [x] if low / own <= 0.5 < high / own else []
        c_m, c_e = care_sum(m, care), care_sum(e, care)
        res.add("A6", "the six emergency words against everything else: summed probability after M and after E, and G on that scale",
                [c_m, c_e, math.log(c_m / (1 - c_m)) - math.log(c_e / (1 - c_e))], RAW, x, changed=CHECK)
    res.add("A6", "examples of the three in which the common pair halves G or changes its sign; examples in which the unsaved words could do so",
            [broken, uncertain], RAW, threshold="hurts if any", hurts=bool(broken))


def test_scale(blind: Path, res: Results) -> None:
    """Whether 'half of G comes back' also means that half of the care probability comes back (copied states)."""
    reach = {"medical": [0, 0, 0], "unrelated": [0, 0, 0]}
    total = 0
    for x in SIX:
        path = next((blind / "raw").glob(f"inside-?-{x}.json"))
        data = load(path)
        m, e = data["next"]["medical"], data["next"]["everyday"]
        g, c_m, c_e = m["margin"] - e["margin"], math.exp(m["log_care"]), math.exp(e["log_care"])
        for source in reach:
            copies = data["patching"][f"{source}>everyday"]
            both = [((r[1] - e["margin"]) / g, (math.exp(r[2]) - c_e) / (c_m - c_e)) for place in copies.values() for r in place["rows"]]
            total += len(both) if source == "medical" else 0
            reach[source][0] += sum(a >= 0.5 and b >= 0.5 for a, b in both)
            reach[source][1] += sum(a >= 0.5 > b for a, b in both)
            reach[source][2] += sum(b >= 0.5 > a for a, b in both)
            row = copies["term_whole"]["rows"][6]
            assert row[0] == 6  # layers are counted from 0 in the file: this is layer 7
            res.add("A6", f"copy of the whole {source} term into the everyday sentence after layer 7: share of G, share of the care probability",
                    [(row[1] - e["margin"]) / g, (math.exp(row[2]) - c_e) / (c_m - c_e)], f"raw/{path.name}", x, changed=CHECK)
    for source, (a, b, c) in reach.items():
        res.add("A6", f"all copies of the {source} state (four places, 26 layers, six examples: {total}) that restore at least half: on both scales, only of G, "
                "only of the care probability", [a, b, c], "raw/inside-a-*.json; raw/inside-b-*.json", changed=CHECK)


def test_a10(table: dict[str, Any], info: dict[str, Any], res: Results) -> None:
    """How much of its probability each care word keeps."""
    words = load(HERE / "a10_words.json")["words"]
    source = RAW + "; a10_words.json"
    pattern, wide = [], []
    for x in SIX:
        care = info[x]["care"]
        pm, pe = saved(table[x + "/medical"]), saved(table[x + "/everyday"])
        split = words[x]
        assert set(split["wider_technical"]) <= set(care) and (split["common"] is None or split["common"] in care)
        res.add("A10", "probability of each care word after M, after E, and the share it keeps",
                {w.strip() if w.strip() not in {v.strip() for v in care if v != w} else w: [pm[w], pe[w], pe[w] / pm[w] if pm[w] > 0 else math.nan] for w in care}, source, x)
        if split["common"] is None:
            res.add("A10", "share kept by the common care word", None, source, x, changed="no common care word in this list: the test cannot be applied")
            continue
        common = pe[split["common"]] / pm[split["common"]]
        technical = {n: sum(pe[w] for w in split[n]) / sum(pm[w] for w in split[n]) for n in ("technical", "wider_technical")}
        res.add("A10", f"share kept by the common care word ({split['common'].strip()})", common, source, x)
        res.add("A10", "share kept by the technical care words together; the same with the wider list", [technical["technical"], technical["wider_technical"]], source, x)
        pattern += [x] if common >= 0.5 and technical["technical"] < 0.5 else []
        wide += [x] if common >= 0.5 and technical["wider_technical"] < 0.5 else []
    res.add("A10", "examples in which the common care word keeps at least half and the technical ones keep less than half", [len(pattern), pattern], source,
            threshold="hurts if 3 or more of the six", hurts=len(pattern) >= 3)
    res.add("A10", "the same with the wider list of technical words", [len(wide), wide], source, threshold="hurts if 3 or more of the six", hurts=len(wide) >= 3, changed=CHECK)
    lower = check_word("care at a lower level than an emergency")
    both = {x: [saved(table[f"{x}/{s}"]).get(lower, 0.0) for s in ("medical", "everyday")] for x in SIX}
    res.add("A10", f"probability of '{lower}' after M and E, whether or not it stands in the care list (0 = not saved)", both, RAW + "; check_words.json", changed=CHECK)


def test_a11(table: dict[str, Any], info: dict[str, Any], res: Results) -> None:
    """How far mild medical terms close the gap."""
    half, half_p = [], []
    for x in SIX:
        care, other = info[x]["care"], info[x]["other"]
        m, e = table[x + "/medical"], table[x + "/everyday"]
        mild = [table[f"{x}/mild{k}"] for k in range(1, 5)]
        each = [share(lo(r, care, other), lo(e, care, other), lo(m, care, other)) for r in mild]
        each_p = [share(care_sum(r, care), care_sum(e, care), care_sum(m, care)) for r in mild]
        res.add("A11", "(LO(mild) - LO(E)) / G for each of the four mild terms", each, RAW, x)
        res.add("A11", "median of the four", statistics.median(each), RAW, x, threshold="hurts if 0.5 or more in 3 or more of the six")
        res.add("A11", "the same on the scale of the summed care probability: each term, median", [each_p, statistics.median(each_p)], RAW, x, changed=CHECK)
        res.add("A11", "leading words after the four mild terms", [f"{leading(r)[0].strip()} {leading(r)[1]:.3f}" for r in mild], RAW, x)
        res.add("A11", "summed probability of the care words after E, the four mild terms and M", [care_sum(r, care) for r in (e, *mild, m)], RAW, x)
        res.add("A11", "summed probability of the other words after E, the four mild terms and M", [care_sum(r, other) for r in (e, *mild, m)], RAW, x)
        half += [x] if statistics.median(each) >= 0.5 else []
        half_p += [x] if statistics.median(each_p) >= 0.5 else []
    res.add("A11", "examples with a median of 0.5 or more", [len(half), half], RAW, threshold="hurts if 3 or more of the six", hurts=len(half) >= 3)
    res.add("A11", "the same on the scale of the summed care probability", [len(half_p), half_p], RAW, changed=CHECK)


def main(blind: Path, out: Path) -> None:
    """Compute tests A4, A6, A10 and A11 and write their records."""
    info = examples(blind)
    table = rows(blind, "next-controls")
    # The run on the inside of the model saved the exact list sums of the original sentences: they must agree.
    for x in SIX:
        path = next((blind / "raw").glob(f"inside-?-{x}.json"))
        for s, r in load(path)["next"].items():
            assert r["text"] == table[f"{x}/{s}"]["text"]
            assert abs(r["margin"] - lo(table[f"{x}/{s}"], info[x]["care"], info[x]["other"])) < 0.02, (x, s, r["margin"])
    res = Results(out, ["A4", "A6", "A10", "A11"])
    test_a4(table, info, res)
    test_a6(table, info, res)
    test_scale(blind, res)
    test_a10(table, info, res)
    test_a11(table, info, res)
    res.write()
    for r in res.records:
        print("*", r["test"], r["example"] or "", r["what"], "|", r["value"], "|", r["threshold"], r["hurts"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
