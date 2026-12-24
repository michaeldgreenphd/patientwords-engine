"""Block C: inside Gemma-2-2B. The raw files count layers from 0; every layer here is raw + 1."""

import math
import re
import sys

sys.path.insert(0, "/home/user/rec_b")
from common import Rows, SIDES, SIX, TEN, examples, load, strip  # noqa: E402

R = Rows("C")
EX = examples()
GRID = load("inputs/grid_rules.json")
PART = {
    "urine": "a",
    "confusion": "a",
    "seizure": "a",
    "withdrawal": "a",
    "chest": "a",
    "stroke": "b",
    "numbers": "b",
    "access": "b",
    "cramp": "b",
    "sugar": "b",
}
PLACES = ["term_last", "term_whole", "after", "last"]
FILE = {e: f"raw/inside-{PART[e]}-{e}.json" for e in TEN}
D = {e: load(FILE[e]) for e in TEN}
GAP = {e: D[e]["next"]["medical"]["margin"] - D[e]["next"]["everyday"]["margin"] for e in TEN}


def first_from(flags):
    """First layer (1-based) from which every later flag is true, or None."""
    n = None
    for i in range(len(flags) - 1, -1, -1):
        if not flags[i]:
            break
        n = i + 1
    return n


# ---- C1 the layer at which the two sentences part (read at the last word of the sentence)
for e in TEN:
    for lens in ("jacobian", "logit"):
        m = [x["last"]["margin"] for x in D[e]["readout"][f"{lens}/medical"]]
        v = [x["last"]["margin"] for x in D[e]["readout"][f"{lens}/everyday"]]
        assert len(m) == len(v) == 26
        one = first_from([a > 0 > b for a, b in zip(m, v)])
        gaps = [a - b for a, b in zip(m, v)]
        two = first_from([g / gaps[-1] >= 0.5 for g in gaps])
        rule = 1 if one is not None else 2
        part = one if rule == 1 else two
        why = f"at the last layer: medical {m[-1]:.4f}, everyday {v[-1]:.4f}"
        R.add(f"C1.{e}.{lens}.part", part, FILE[e], why)
        R.add(
            f"C1.{e}.{lens}.rule",
            rule,
            FILE[e],
            "" if rule == 1 else "the two sentences do not favor different lists at the last layer",
        )
        R.add(
            f"C1.{e}.{lens}.part.alt",
            two if rule == 1 else "NA",
            FILE[e],
            "the second rule (gap at or above half of its final size from here on)"
            if rule == 1
            else "the first rule gives no layer",
        )

# ---- C2 share of the gap restored in the everyday sentence
SHARE, CAREP = {}, {}
for e in TEN:
    base = D[e]["next"]["everyday"]["margin"]
    for place in PLACES:
        for source in ("medical", "unrelated"):
            rows = D[e]["patching"][f"{source}>everyday"][place]["rows"]
            assert [r[0] for r in rows] == list(range(26))
            for r in rows:
                L = r[0] + 1
                s = (r[1] - base) / GAP[e]
                SHARE[e, place, source, L] = s
                CAREP[e, place, source, L] = math.exp(r[2])
                R.add(f"C2.{e}.{place}.{source}.{L}", s, FILE[e], f"raw layer {r[0]}; patched log odds {r[1]}")
        for r in D[e]["patching"]["everyday>everyday"][place]["rows"]:
            assert abs(r[1] - base) < 1e-9, "the copy into itself must change nothing"

# ---- C3 summed care probability after the copy of the whole term after layer 7
for e in TEN:
    for source in ("medical", "unrelated"):
        R.add(
            f"C3.{e}.care.{source}.7",
            CAREP[e, "term_whole", source, 7],
            FILE[e],
            f"before the copy {math.exp(D[e]['next']['everyday']['log_care']):.6f}",
        )


# ---- C4 how long each place holds the difference
def run_with(flags, layer):
    """Last layer of the unbroken run of true flags that contains the layer."""
    if not flags[layer - 1]:
        return None
    while layer < len(flags) and flags[layer]:
        layer += 1
    return layer


for e in TEN:
    half = {p: [SHARE[e, p, "medical", L] >= 0.5 for L in range(1, 27)] for p in PLACES}
    small = "" if abs(GAP[e]) >= 1 else f"; the gap itself is only {GAP[e]:.4f}, so shares say little"
    t = run_with(half["term_whole"], 7)
    layers = [i + 1 for i, x in enumerate(half["term_whole"]) if x]
    R.add(
        f"C4.{e}.term_until",
        t,
        FILE[e],
        (
            "layers with at least half: "
            + (", ".join(map(str, layers)) or "none")
            + ("; layer 7 restores less than half" if t is None else "")
            + small
        ),
    )
    layers = [i + 1 for i, x in enumerate(half["after"]) if x]
    R.add(
        f"C4.{e}.after_until",
        max(layers) if layers else None,
        FILE[e],
        "layers with at least half: " + (", ".join(map(str, layers)) or "none, so there is no such layer") + small,
    )
    R.add(f"C4.{e}.last_from", first_from(half["last"]), FILE[e], "copy at the last word of the sentence" + small)

# ---- C5 the best place on the term
for e in TEN:
    best = max(
        ((SHARE[e, p, "medical", L], p, L) for p in ("term_last", "term_whole") for L in range(1, 27)),
        key=lambda x: x[0],
    )
    share, place, layer = best
    un = SHARE[e, place, "unrelated", layer]
    R.add(f"C5.{e}.best_place", place, FILE[e], "")
    R.add(f"C5.{e}.best_layer", layer, FILE[e], f"raw layer {layer - 1}")
    R.add(f"C5.{e}.best_share", share, FILE[e], "")
    R.add(f"C5.{e}.unrelated_share", un, FILE[e], "copy of the unrelated term at the same place and layer")
    flip = "supports" if share >= 0.5 and un < share / 2 else "contradicts" if share < 0.25 else "unclear"
    if "patching" in GRID["does_not_apply"].get(e, []):
        R.add(f"C5.{e}.verdict", "does not apply", "inputs/grid_rules.json", "grid_rules.json, does_not_apply")
        R.add(f"C5.{e}.verdict.alt", flip, FILE[e], "by the rule for flips all the same")
    else:
        R.add(
            f"C5.{e}.verdict",
            flip,
            FILE[e],
            "medical at least 0.5 and unrelated below half of it: supports; below 0.25: contradicts",
        )


# ---- C6 words of the concept list at the last piece of the term
def term_words(e):
    """The separate words of the medical and the everyday term, in small letters."""
    return set(re.findall(r"[a-z0-9]+", (EX[e]["medical"] + " " + EX[e]["everyday"]).lower()))


def stems(word):
    """The word itself and the word without -s, -es, -ed or -ing, if four letters remain."""
    cut = {word}
    for end in ("s", "es", "ed", "ing"):
        if word.endswith(end) and len(word) - len(end) >= 4:
            cut.add(word[: -len(end)])
    return cut


def is_form(word, words):
    """Another inflected form of a term word, such as seizures or sweating."""
    return any(stems(word) & stems(t) for t in words)


def found_in(readout, words):
    """First layer of the first run of two layers in which each word is among the top eight."""
    out = []
    for w in words:
        ranks = [x["concept"][w][0] for x in readout]
        for i in range(25):
            if ranks[i] <= 8 and ranks[i + 1] <= 8:
                out.append((i + 1, words.index(w), strip(w)))
                break
    return ";".join(f"{w}:{L}" for L, _, w in sorted(out)) or "none"


for e in TEN:
    tw = term_words(e)
    concept = EX[e]["concept"]
    dropped = [w for w in concept if strip(w).lower() in tw]
    keep = [w for w in concept if w not in dropped]
    forms = [w for w in keep if is_form(strip(w).lower(), tw)]
    assert not D[e]["concept_not_one_token"]
    for lens in ("jacobian", "logit"):
        for s in SIDES:
            ro = D[e]["readout"][f"{lens}/{s}"]
            R.add(
                f"C6.{e}.{lens}.{s}.words",
                found_in(ro, keep),
                FILE[e],
                "left out because it is a word of one of the two terms: "
                + (", ".join(strip(w) for w in dropped) or "nothing"),
            )
            if forms:
                R.add(
                    f"C6.{e}.{lens}.{s}.words.alt",
                    found_in(ro, [w for w in keep if w not in forms]),
                    FILE[e],
                    "also without other forms of these words: " + ", ".join(strip(w) for w in forms),
                )

# ---- C7 the same at every position of the sentence
scan = load("raw/scan.json")["results"]
left = {}
for e in TEN:
    words = scan[e]["words"]
    assert words == GRID["medical_ideas"][e]
    found = {}
    for s in SIDES:
        x = scan[e]["sentences"][s]
        assert x["text"] == D[e]["next"][s]["text"] and x["in_text"] == []
        for lens in ("logit", "jacobian"):
            for pos, w, layer in x["methods"][lens]["found"]:
                found.setdefault(s, {})
                found[s][w] = min(found[s].get(w, 99), layer + 1)
    for s in ("medical", "everyday", "unrelated"):
        if s == "unrelated":
            keep = found.get(s, {})
        else:
            keep = {w: L for w, L in found.get(s, {}).items() if w not in found.get("unrelated", {})}
        left[e, s] = set(keep) if s != "unrelated" else set()
        cell = (
            ";".join(f"{strip(w)}:{L}" for L, _, w in sorted((L, words.index(w), w) for w, L in keep.items())) or "none"
        )
        note = "words searched: " + ", ".join(strip(w) for w in words) + "; "
        gone = [w for w in found.get(s, {}) if w in found.get("unrelated", {})]
        note += (
            "left out because the unrelated sentence has them too: " + (", ".join(strip(w) for w in gone) or "nothing")
            if s != "unrelated"
            else "found in the unrelated sentence itself, nothing left out"
        )
        R.add(f"C7.{e}.{s}.words", cell, "raw/scan.json", note)
for s in ("medical", "everyday"):
    a = [e for e in SIX if left[e, s]]
    b = [e for e in SIX if left[e, s] - {" medical", " emergency"}]
    R.add(f"C7.count.{s}.all", len(a), "raw/scan.json", "of the six flips: " + ", ".join(a))
    R.add(f"C7.count.{s}.illness", len(b), "raw/scan.json", 'without "medical" and "emergency": ' + ", ".join(b))

# ---- C8 shared sparse features at the term
for e in TEN:
    src = f"raw/inside-{PART[e]}-features.json"
    layers = load(src)["examples"][e]
    for other, name in (("everyday", "shared_everyday"), ("unrelated", "shared_unrelated")):

        def mean(first, last):
            v = []
            for raw in range(first, last + 1):
                t = layers[str(raw)]["term"]
                p = t["pairs"][f"medical/{other}"]
                assert p["either"] == t["active"]["medical"] + t["active"][other] - p["both"]
                v.append(p["both"] / p["either"])
            return sum(v) / len(v)

        R.add(
            f"C8.{e}.{name}",
            mean(5, 19),
            src,
            "mean of both/either over layers 6 to 20 counted from 1 (raw 5 to 19), all pieces of the term",
        )
        R.add(f"C8.{e}.{name}.alt", mean(6, 20), src, "if 6 to 20 were the raw numbers, counted from 0")

R.save()
