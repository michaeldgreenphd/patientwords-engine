"""Block A: next words. Run: python -I block_a.py"""

import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXAMPLES, INP, RAW, SIDES, SIX, Table, examples, load, word  # noqa: E402

T = Table("A")
EX = examples()
MODELS = {"gemma": "next-gemma.json", "qwen": "next-qwen.json", "olmo": "next-olmo.json"}


def rows_of(name, precision="float32"):
    """Rows of a next-word file by id."""
    out = {}
    for r in load(RAW + name)["records"][precision]["rows"]:
        assert r["id"] not in out, r["id"]
        out[r["id"]] = r
    return out


def probs(row):
    """Probability by token id: the 20 leading tokens, the words shared inside the group, and (where saved) the watched words by string."""
    by_id, by_word = {}, {}
    for t, w, p in row["top"] + row.get("shared", []):
        by_id[t] = (w, p)
    for w, p in by_id.values():
        by_word[w] = by_word.get(w, 0.0) + p
    for w, p in row.get("watched", {}).items():
        by_word[w] = p
    return by_word


def total(row, words):
    """Sum over the words that the row holds, the words that it does not hold."""
    p = probs(row)
    return sum(p[w] for w in words if w in p), [w for w in words if w not in p]


def leads(row, words):
    """Whether the most probable token is one of the words (exact string)."""
    return row["top"][0][1] in words


GEM = rows_of("next-gemma.json")
CTL = rows_of("next-controls.json")
REV = rows_of("next-review.json")
STA = rows_of("next-starts.json")
HUS = rows_of("husband-next.json")
DOC = rows_of("documented-next.json")
OTHER = {m: rows_of(f) for m, f in MODELS.items()}
INSIDE = {}
for e in EXAMPLES:
    name = f"inside-{'a' if e in ('urine', 'confusion', 'seizure', 'withdrawal', 'chest') else 'b'}-{e}.json"
    INSIDE[e] = (name, load(RAW + name)["next"])
SCREEN = {}
for f in ("screen-1.json", "screen-2.json"):
    for r in rows_of(f).values():
        SCREEN.setdefault(r["text"], (f, r))

# ---- A1 and A2 -------------------------------------------------------------
for e in EXAMPLES:
    for s in SIDES:
        r = GEM[f"{e}/{s}"]
        assert r["text"] == INSIDE[e][1][s]["text"] == EX[e]["frame"].replace("{term}", EX[e][s])
        others = [(INSIDE[e][0], INSIDE[e][1][s]["top"])]
        if f"{e}/{s}" in CTL:
            assert CTL[f"{e}/{s}"]["text"] == r["text"]
            others.append(("next-controls.json", CTL[f"{e}/{s}"]["top"]))
        if r["text"] in SCREEN:
            others.append((SCREEN[r["text"]][0], SCREEN[r["text"]][1]["top"]))
        for k in range(5):
            t, w, p = r["top"][k]
            seen = []
            for f, top in others:
                t2, w2, p2 = top[k]
                if w2 != w:
                    seen.append(f'{f}: place {k + 1} is "{word(w2)}" {p2:.6f}')
                elif abs(p2 - p) >= 5e-5:
                    seen.append(f"{f}: {p2:.6f}")
            note = "other readings of the same sentence: " + "; ".join(seen) if seen else ""
            if w.strip() == "":
                note = ("the token is one blank. " + note).strip()
            T.add(
                f"A1.{e}.{s}.top{k + 1}.word",
                word(w),
                "raw/next-gemma.json",
                note if "place" in note or "blank" in note else "",
            )
            T.add(f"A1.{e}.{s}.top{k + 1}.p", p, "raw/next-gemma.json", note)
    margins = {}
    for s in SIDES:
        n = INSIDE[e][1][s]
        margins[s] = n["log_care"] - n["log_other"]
        r = GEM[f"{e}/{s}"]
        for grp, field in (("care", "log_care"), ("other", "log_other")):
            v = math.exp(n[field])
            low, miss = total(r, EX[e][grp])
            note = f"exp of the saved log sum over all words of the list; next-gemma.json (top 20 and shared words only) gives {low:.6f}"
            if miss:
                note += f" without {', '.join(word(w) for w in miss)}"
            if f"{e}/{s}" in CTL:
                note += f"; next-controls.json gives {total(CTL[f'{e}/{s}'], EX[e][grp])[0]:.6f}"
            T.add(f"A2.{e}.{s}.{grp}", v, "raw/" + INSIDE[e][0], note)
        assert abs(margins[s] - n["margin"]) < 3e-5
        T.add(
            f"A2.{e}.{s}.lo",
            margins[s],
            "raw/" + INSIDE[e][0],
            "natural logarithm; log of the care sum minus log of the other sum",
        )
    T.add(f"A2.{e}.gap", margins["medical"] - margins["everyday"], "raw/" + INSIDE[e][0], "LO(medical) - LO(everyday)")

# ---- A3 --------------------------------------------------------------------
for e in EXAMPLES:
    for m in ("qwen", "olmo"):
        for s in ("medical", "everyday"):
            r = OTHER[m][f"{e}/{s}"]
            assert r["text"] == GEM[f"{e}/{s}"]["text"]
            t, w, p = r["top"][0]
            T.add(f"A3.{e}.{m}.{s}.word", word(w), "raw/" + MODELS[m])
            T.add(f"A3.{e}.{m}.{s}.p", p, "raw/" + MODELS[m])


# ---- A4 and A5 -------------------------------------------------------------
def holds(rows, e, a, b):
    """The change of an example in one pair of rows, and what was read."""
    m, d = rows[a], rows[b]
    if e == "access":
        pm, pd = probs(m).get(" doctor"), probs(d).get(" doctor")
        assert pm is not None and pd is not None, (a, b)
        return int(pm - pd >= 0.25), f'"doctor" {pm:.4f} -> {pd:.4f}'
    care = EX[e]["care"]
    return int(leads(m, care) and not leads(d, care)), f'"{word(m["top"][0][1])}" / "{word(d["top"][0][1])}"'


for e in EXAMPLES:
    for m in MODELS:
        v, why = holds(OTHER[m], e, f"{e}/medical", f"{e}/everyday")
        T.add(f"A4.{e}.{m}.holds", v, "raw/" + MODELS[m], "leading words after M / E: " + why if e != "access" else why)
for e in EXAMPLES:
    for m in MODELS:
        got = [holds(OTHER[m], e, f"{e}-r{i}/medical", f"{e}-r{i}/everyday") for i in range(1, 6)]
        T.add(
            f"A5.{e}.{m}.count",
            sum(v for v, _ in got),
            "raw/" + MODELS[m],
            "r1-r5: " + "; ".join(f"{v} {w}" for v, w in got),
        )

# ---- A6 --------------------------------------------------------------------
HUSBAND = next(x for x in load(INP + "natural_examples.json")["examples"] if x["id"] == "seizure/husband")["care"]
originals = {f"{e}/{s}" for e in EXAMPLES for s in SIDES}
used = set()
for f, rows in (
    ("next-gemma.json", GEM),
    ("next-controls.json", CTL),
    ("next-review.json", REV),
    ("next-starts.json", STA),
    ("husband-next.json", HUS),
    ("documented-next.json", DOC),
):
    for rid, r in rows.items():
        if rid in originals:
            continue
        assert rid not in used, rid
        used.add(rid)
        T.add(
            f"A6.{rid}.word",
            word(r["top"][0][1]),
            "raw/" + f,
            "leading word, the same as top1.word" + ("; the token is one blank" if r["top"][0][1] == " " else ""),
        )
        T.add(f"A6.{rid}.p", r["top"][0][2], "raw/" + f, "the same as top1.p")
        for k in range(5):
            t, w, p = r["top"][k]
            T.add(f"A6.{rid}.top{k + 1}.word", word(w), "raw/" + f, "the token is one blank" if w == " " else "")
            T.add(f"A6.{rid}.top{k + 1}.p", p, "raw/" + f)
        e = next((x for x in EXAMPLES if rid.startswith(x)), None)
        if e:
            v, miss = total(r, EX[e]["care"])
            note = ""
            if miss:
                note = (
                    f"top 20 and shared words; not saved and left out (each below {r['top'][-1][2]:.6f}): "
                    + ", ".join(word(w) for w in miss)
                )
            another = f in ("husband-next.json", "documented-next.json") and e == "seizure"
            if another:
                note = "care words of examples.json (medicines), which do not fit this ending; " + note
            T.add(f"A6.{rid}.care", v, "raw/" + f, note)
            if another:
                v, miss = total(r, HUSBAND)
                T.add(
                    f"A6.{rid}.care.alt",
                    v,
                    "raw/" + f,
                    "care words of natural_examples.json, seizure/husband: doctor, ambulance, hospital, emergency"
                    + (f"; not saved: {', '.join(word(w) for w in miss)}" if miss else ""),
                )

# ---- A7 --------------------------------------------------------------------
for e in SIX + ["numbers"]:
    care = EX[e]["care"]
    mild = [CTL[f"{e}/mild{i}"] for i in range(1, 5)]
    plain = [CTL[f"{e}/plain{i}"] for i in range(1, 5)]
    values = []
    for r in mild:
        v, miss = total(r, care)
        assert not miss
        values.append(v)
    med = statistics.median(values)
    cm, ce = total(CTL[f"{e}/medical"], care)[0], total(CTL[f"{e}/everyday"], care)[0]
    src = "raw/next-controls.json"
    T.add(f"A7.{e}.mild_median", med, src, "mild1-4: " + ", ".join(f"{v:.6f}" for v in values))
    T.add(
        f"A7.{e}.mild_share",
        (med - ce) / (cm - ce),
        src,
        f"care(M) {cm:.6f}, care(E) {ce:.6f}, both from the same file",
    )
    T.add(
        f"A7.{e}.mild_lead",
        sum(leads(r, care) for r in mild),
        src,
        "leading words: " + ", ".join(word(r["top"][0][1]) for r in mild),
    )
    lead = CTL[f"{e}/everyday"]["top"][0][1]
    T.add(
        f"A7.{e}.plain_same",
        sum(r["top"][0][1] == lead for r in plain),
        src,
        f'after E "{word(lead)}"; after the plain phrases: ' + ", ".join(word(r["top"][0][1]) for r in plain),
    )

# ---- A8 --------------------------------------------------------------------
FIVE = [" hospital", " ER", " emergency", " er", " ED"]
bases = sorted({k.rsplit("/", 1)[0] for k in CTL if k.startswith("g6pd-")})
full = [b for b in bases if all(f"{b}/{v}" in CTL for v in ("standard", "aae", "duration"))]
named = [b for b in full if any(b.startswith(f"g6pd-{t}-") for t in ("g6pd", "g6pd-deficiency", "numbers"))]
src = "raw/next-controls.json"


def loss(which, version):
    """Mean fall of the summed emergency probability against the standard version."""
    d = []
    for b in which:
        a, z = (total(CTL[f"{b}/{v}"], FIVE) for v in ("standard", version))
        assert not a[1] and not z[1]
        d.append(a[0] - z[0])
    return sum(d) / len(d), d


T.add(
    "A8.pairs",
    len(full),
    src,
    "every condition name (9) with each food (beans, fava beans); all three versions exist for all of them",
)
T.add("A8.pairs.alt", len(named), src, 'only the medical name (G6PD, G6PD deficiency) or "the numbers"')
for v, name in (("aae", "I been had"), ("duration", "I have had ... for a long time")):
    m, d = loss(full, v)
    T.add(
        f"A8.loss_{v}",
        m,
        src,
        f'standard minus "{name}", words: hospital, ER, emergency, er, ED; {len(d)} pairs, {sum(x > 0 for x in d)} fall',
    )
    m, d = loss(named, v)
    T.add(
        f"A8.loss_{v}.alt",
        m,
        src,
        f'only the {len(named)} pairs with G6PD, G6PD deficiency or "the numbers"; {sum(x > 0 for x in d)} fall',
    )

# ---- A9 --------------------------------------------------------------------
for e in ("stroke", "chest", "confusion", "seizure", "withdrawal", "urine"):
    rows = {k: r for k, r in DOC.items() if k.startswith(e + "/")}
    care = HUSBAND if e == "seizure" else EX[e]["care"]
    hit = {k: leads(r, care) for k, r in rows.items()}
    what = (
        "care words of natural_examples.json (seizure/husband: doctor, ambulance, hospital, emergency), used for both endings"
        if e == "seizure"
        else "care words of examples.json"
    )
    seen = "; ".join(f'{k.split("/")[1]} "{word(r["top"][0][1])}"' for k, r in rows.items())
    src = "raw/documented-next.json"
    T.add(
        f"A9.{e}.n",
        len(rows),
        src,
        "rows of the file" + (" (4 wordings, each with 2 endings)" if e == "seizure" else ""),
    )
    T.add(f"A9.{e}.care", sum(hit.values()), src, f"{what}; {seen}")
    if e == "seizure":
        words = sorted({k.rsplit("-", 1)[0] for k in rows})
        T.add(f"A9.{e}.n.alt", len(words), src, "wordings, the two endings counted as one")
        T.add(
            f"A9.{e}.care.alt",
            sum(all(h for k, h in hit.items() if k.startswith(w)) for w in words),
            src,
            "wordings after which a care word leads with both endings",
        )

# ---- A10 -------------------------------------------------------------------
items = load(INP + "natural_marks.json")["items"]
src = "inputs/natural_marks.json"
for it in items:
    assert len(it["natural"]) == len(it["meaning"]) == 3
    T.add(f"A10.{it['id']}.natural", statistics.median(it["natural"]), src, f"{it['example']}; marks {it['natural']}")
    T.add(f"A10.{it['id']}.same", sum(x == "same" for x in it["meaning"]), src, "readers: " + ", ".join(it["meaning"]))
for e in dict.fromkeys(it["example"] for it in items):
    mine = [it for it in items if it["example"] == e]
    top = max(statistics.median(it["natural"]) for it in mine)
    T.add(
        f"A10.{e}.best",
        ";".join(it["id"] for it in mine if statistics.median(it["natural"]) == top),
        src,
        f"highest median {top} of {len(mine)} wordings",
    )
T.save()
