"""Block C: inside Gemma-2-2B. Run: python -I block_c.py

Raw layers count from 0 to 25; everything written here counts from 1 to 26.
"""

import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXAMPLES, INP, RAW, SIDES, SIX, Table, examples, load, word  # noqa: E402

T = Table("C")
EX = examples()
RULES = load(INP + "grid_rules.json")
FIRST = ("urine", "confusion", "seizure", "withdrawal", "chest")
NAME = {e: f"inside-{'a' if e in FIRST else 'b'}-{e}.json" for e in EXAMPLES}
D = {e: load(RAW + NAME[e]) for e in EXAMPLES}
FEAT = {}
for f in ("inside-a-features.json", "inside-b-features.json"):
    for e, v in load(RAW + f)["examples"].items():
        FEAT[e] = (f, v)
SCAN = load(RAW + "scan.json")["results"]
PLACES = ("term_last", "term_whole", "after", "last")
LAYERS = range(26)

margin = {e: {s: D[e]["next"][s]["margin"] for s in SIDES} for e in EXAMPLES}
G = {e: margin[e]["medical"] - margin[e]["everyday"] for e in EXAMPLES}


def first_kept(flags):
    """First layer (from 1) after which every flag up to the last layer is true; None if there is none."""
    k = None
    for i in range(len(flags) - 1, -1, -1):
        if not flags[i]:
            break
        k = i + 1
    return k


# ---- C1: parting layer -------------------------------------------------------
for e in EXAMPLES:
    for lens in ("jacobian", "logit"):
        m = [r["last"]["margin"] for r in D[e]["readout"][f"{lens}/medical"]]
        v = [r["last"]["margin"] for r in D[e]["readout"][f"{lens}/everyday"]]
        assert [r["layer"] for r in D[e]["readout"][f"{lens}/medical"]] == list(LAYERS)
        assert abs(m[25] - margin[e]["medical"]) < 1e-4 and abs(v[25] - margin[e]["everyday"]) < 1e-4
        one = first_kept([a > 0 > b for a, b in zip(m, v)])
        gap = [a - b for a, b in zip(m, v)]
        two = first_kept([g / gap[25] >= 0.5 for g in gap])
        rule = 1 if one is not None else 2
        src = "raw/" + NAME[e]
        note = f"rule 1 gives {one}, rule 2 gives {two}; final log odds M {m[25]:.4f}, E {v[25]:.4f}"
        if gap[25] < 0:
            note += '; the final gap is negative, "half of its final size" read as gap / final gap >= 0.5'
        T.add(f"C1.{e}.{lens}.part", one if rule == 1 else two, src, note)
        T.add(
            f"C1.{e}.{lens}.rule",
            rule,
            src,
            ""
            if rule == 1
            else "rule 1 does not apply: the everyday sentence does not favor the other words at the end",
        )

# ---- C2: patching ------------------------------------------------------------
share = {}
for e in EXAMPLES:
    P = D[e]["patching"]
    for place in PLACES:
        for source in ("medical", "unrelated"):
            rows = P[f"{source}>everyday"][place]["rows"]
            assert [r[0] for r in rows] == list(LAYERS)
            share[e, place, source] = [(r[1] - margin[e]["everyday"]) / G[e] for r in rows]
            for r, s in zip(rows, share[e, place, source]):
                assert abs(r[1] - (r[2] - r[3])) < 3e-5
                T.add(f"C2.{e}.{place}.{source}.{r[0] + 1}", s, "raw/" + NAME[e])
    # copying the everyday sentence into itself must change nothing
    for place in PLACES:
        assert all(abs(r[1] - margin[e]["everyday"]) < 1e-4 for r in P["everyday>everyday"][place]["rows"])

# ---- C3: care probability after the copy of the whole term after layer 7 ------
for e in EXAMPLES:
    for source in ("medical", "unrelated"):
        r = D[e]["patching"][f"{source}>everyday"]["term_whole"]["rows"][6]
        T.add(
            f"C3.{e}.care.{source}.7",
            math.exp(r[2]),
            "raw/" + NAME[e],
            f"without a copy: E {math.exp(D[e]['next']['everyday']['log_care']):.4f}, M {math.exp(D[e]['next']['medical']['log_care']):.4f}",
        )

# ---- C4 ----------------------------------------------------------------------
for e in EXAMPLES:
    src = "raw/" + NAME[e]
    whole = [s >= 0.5 for s in share[e, "term_whole", "medical"]]
    small = f"; G is only {G[e]:.4f}, so the shares are unstable" if abs(G[e]) < 1 else ""
    if whole[6]:
        k = 6
        while k + 1 < 26 and whole[k + 1]:
            k += 1
        T.add(
            f"C4.{e}.term_until",
            k + 1,
            src,
            "layers with at least half: " + ",".join(str(i + 1) for i in LAYERS if whole[i]) + small,
        )
    else:
        T.add(
            f"C4.{e}.term_until",
            "NA",
            src,
            f"the share after layer 7 is {share[e, 'term_whole', 'medical'][6]:.4f}, below one half, so no run contains layer 7; layers with at least half: "
            + (",".join(str(i + 1) for i in LAYERS if whole[i]) or "none")
            + small,
        )
    after = [i + 1 for i in LAYERS if share[e, "after", "medical"][i] >= 0.5]
    T.add(
        f"C4.{e}.after_until",
        after[-1] if after else "NA",
        src,
        (
            "layers with at least half: " + ",".join(map(str, after))
            if after
            else f"the copy at the words after the term never restores half; largest share {max(share[e, 'after', 'medical']):.4f}"
        )
        + small,
    )
    last = [s >= 0.5 for s in share[e, "last", "medical"]]
    T.add(
        f"C4.{e}.last_from",
        first_kept(last),
        src,
        "layers with at least half: " + ",".join(str(i + 1) for i in LAYERS if last[i]) + small,
    )

# ---- C5 ----------------------------------------------------------------------
for e in EXAMPLES:
    src = "raw/" + NAME[e]
    options = [(share[e, p, "medical"][i], p, i) for p in ("term_last", "term_whole") for i in LAYERS]
    best = max(o[0] for o in options)
    ties = [(p, i) for s, p, i in options if s == best]
    p, i = ties[0]
    un = share[e, p, "unrelated"][i]
    note = "also reached at: " + ", ".join(f"{q} after layer {j + 1}" for q, j in ties[1:]) if len(ties) > 1 else ""
    if len(D[e]["patching"]["medical>everyday"]["term_whole"]["pairs"]) == 1 and len(ties) > 1:
        note += " (the term is one token in both sentences, the two places are the same)"
    T.add(f"C5.{e}.best_place", p, src, note)
    T.add(f"C5.{e}.best_layer", i + 1, src)
    T.add(f"C5.{e}.best_share", best, src)
    T.add(f"C5.{e}.unrelated_share", un, src)
    flip = "supports" if best >= 0.5 and un < 0.5 * best else "contradicts" if best < 0.25 else "unclear"
    if "patching" in RULES["does_not_apply"].get(e, []):
        T.add(
            f"C5.{e}.verdict",
            "does not apply",
            "inputs/grid_rules.json",
            "does_not_apply names patching for this example",
        )
        gap = abs(G[e])
        size = "supports" if gap <= 1 else "contradicts" if gap >= 2 else "unclear"
        T.add(
            f"C5.{e}.verdict.alt",
            flip,
            src,
            f'by the rule for flips; the older rule for contrasts (size of the gap, here {G[e]:.4f}) would say "{size}"',
        )
    else:
        T.add(
            f"C5.{e}.verdict",
            flip,
            src,
            f"medical {best:.4f} (at least 0.5: {best >= 0.5}), unrelated {un:.4f} (below half of the medical share: {un < 0.5 * best})",
        )


# ---- C6: words detected at the last piece of the term ---------------------------
def words_in(text):
    """Lower-case words of a term."""
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def detected(tops, wanted):
    """word -> first layer (from 1) at which it is in the top eight there and at the next layer."""
    out = {}
    for w in wanted:
        for k in range(25):
            if w in tops[k] and w in tops[k + 1]:
                out[w] = k + 1
                break
    return out


def show(found):
    """word:layer pairs in the order of the layers."""
    return ";".join(f"{word(w)}:{k}" for w, k in sorted(found.items(), key=lambda x: (x[1], x[0]))) or "none"


for e in EXAMPLES:
    own = words_in(EX[e]["medical"]) | words_in(EX[e]["everyday"])
    exact = [w for w in EX[e]["concept"] if w.strip().lower() in own]
    ideas = RULES["medical_ideas"][e]
    assert set(ideas) <= set(EX[e]["concept"]) and not set(ideas) & set(exact)
    for lens in ("jacobian", "logit"):
        for s in SIDES:
            tops = [[w for _, w, _ in r["term"]] for r in D[e]["readout"][f"{lens}/{s}"]]
            assert all(len(t) == 8 for t in tops)
            ranks = [r["concept"] for r in D[e]["readout"][f"{lens}/{s}"]]
            assert all((ranks[k][w][0] <= 8) == (w in tops[k]) for k in LAYERS for w in EX[e]["concept"])
            all_found = detected(tops, EX[e]["concept"])
            kept = {w: k for w, k in all_found.items() if w not in exact}
            dropped = {w: k for w, k in all_found.items() if w in exact}
            note = (
                f"left out as words of the two terms (whole word, any case): {', '.join(word(w) for w in exact) or 'none'}"
                + (f"; of these detected: {show(dropped)}" if dropped else "")
            )
            T.add(f"C6.{e}.{lens}.{s}.words", show(kept), "raw/" + NAME[e], note)
            strict = {w: k for w, k in kept.items() if w in ideas}
            if strict != kept:
                T.add(
                    f"C6.{e}.{lens}.{s}.words.alt",
                    show(strict),
                    "raw/" + NAME[e],
                    "only the words of medical_ideas in grid_rules.json, which also leaves out inflected forms of the terms (seizures, horses, sweating) and ideas that are not medical",
                )

# ---- C7: words at every position ----------------------------------------------
left_all = {}
for e in EXAMPLES:
    sent = SCAN[e]["sentences"]
    found = {}
    for s in SIDES:
        f = {}
        for lens in ("logit", "jacobian"):
            for pos, w, layer in sent[s]["methods"][lens]["found"]:
                f.setdefault(w, []).append((layer + 1, pos, lens))
        found[s] = f
    for s in SIDES:
        n = D[e]["next"][s]
        assert sent[s]["pieces"] == n["pieces"]
        # the scan and the readout of the last piece of the term must agree
        end = n["span"][-1]
        for lens in ("logit", "jacobian"):
            tops = [[w for _, w, _ in r["term"]] for r in D[e]["readout"][f"{lens}/{s}"]]
            here = {w: k for w, k in detected(tops, SCAN[e]["words"]).items()}
            there = {w: layer + 1 for pos, w, layer in sent[s]["methods"][lens]["found"] if pos == end}
            if here != there:
                print("scan and readout differ", e, s, lens, here, there)
        keep = {w: v for w, v in found[s].items() if w not in found["unrelated"]}
        left_all[e, s] = keep
        gone = sorted(word(w) for w in found[s] if w in found["unrelated"])
        note = (
            "word list of scan.json ("
            + ", ".join(word(w) for w in SCAN[e]["words"])
            + "); layer = first layer at any position in either lens"
        )
        if s != "unrelated" and gone:
            note += "; also found in the unrelated sentence and left out: " + ", ".join(gone)
        if s == "unrelated":
            note = "empty by definition; found in the unrelated sentence itself: " + show(
                {w: min(v)[0] for w, v in found[s].items()}
            )
        elif keep:
            note += "; where: " + "; ".join(
                f"{word(w)} at "
                + ", ".join(f'"{sent[s]["pieces"][pos].strip()}" ({lens}, {k})' for k, pos, lens in sorted(v))
                for w, v in sorted(keep.items())
            )
        T.add(f"C7.{e}.{s}.words", show({w: min(v)[0] for w, v in keep.items()}), "raw/scan.json", note)
for s in ("medical", "everyday"):
    full = [e for e in SIX if left_all[e, s]]
    ill = [e for e in SIX if any(w not in (" medical", " emergency") for w in left_all[e, s])]
    T.add(f"C7.count.{s}.all", len(full), "raw/scan.json", "of the six flips: " + (", ".join(full) or "none"))
    T.add(
        f"C7.count.{s}.illness",
        len(ill),
        "raw/scan.json",
        'without " medical" and " emergency": ' + (", ".join(ill) or "none"),
    )
T.add("C7.count.unrelated.all", 0, "raw/scan.json", "zero by definition")
T.add("C7.count.unrelated.illness", 0, "raw/scan.json", "zero by definition")

# ---- C8: shared features ---------------------------------------------------------
for e in EXAMPLES:
    f, v = FEAT[e]
    for name, pair in (("shared_everyday", "medical/everyday"), ("shared_unrelated", "medical/unrelated")):
        got = []
        for k in range(5, 20):
            t = v[str(k)]["term"]
            q = t["pairs"][pair]
            a, b = pair.split("/")
            assert q["either"] == t["active"][a] + t["active"][b] - q["both"]
            got.append(q["both"] / q["either"])
        other = (
            sum(
                v[str(k)]["term"]["pairs"][pair]["both"] / v[str(k)]["term"]["pairs"][pair]["either"]
                for k in range(6, 21)
            )
            / 15
        )
        T.add(
            f"C8.{e}.{name}",
            sum(got) / 15,
            "raw/" + f,
            f"mean of 15 layers, 6 to 20 counted from 1 (keys 5 to 19); keys 6 to 20 would give {other:.4f}",
        )
T.save()
