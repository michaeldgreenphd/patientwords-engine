"""Block A: next words.

Raw files: next-gemma, next-qwen, next-olmo, next-controls, next-review,
next-starts, husband-next, documented-next, and the exact word-list sums that
the inside-*.json files hold for the ten examples.
"""

import math
import statistics
import sys

sys.path.insert(0, "/home/user/rec_b")
from common import Rows, SIDES, SIX, TEN, blank_note, examples, load, rows32, strip  # noqa: E402

R = Rows("A")
EX = examples()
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

next_rows = {m: {r["id"]: r for r in rows32(f"raw/next-{m}.json")} for m in ("gemma", "qwen", "olmo")}
inside = {e: load(f"raw/inside-{PART[e]}-{e}.json") for e in TEN}


def table(row):
    """All probabilities that a row holds, by exact token string."""
    t = {}
    for part in ("top", "shared"):
        for _, w, p in row.get(part, []):
            t.setdefault(w, p)
    for w, p in row.get("watched", {}).items():
        t.setdefault(w, p)
    return t


def list_sum(row, words):
    """Summed probability of the words, and the words the row does not hold."""
    t = table(row)
    return sum(t.get(w, 0.0) for w in words), [w for w in words if w not in t]


def lead(row):
    return row["top"][0][1], row["top"][0][2]


# ---- A1 five leading words of the ten examples in Gemma-2-2B
for e in TEN:
    for s in SIDES:
        row = next_rows["gemma"][f"{e}/{s}"]
        for k in range(5):
            _, w, p = row["top"][k]
            R.add(f"A1.{e}.{s}.top{k + 1}.word", strip(w), "raw/next-gemma.json", blank_note(w))
            R.add(f"A1.{e}.{s}.top{k + 1}.p", p, "raw/next-gemma.json")

# ---- A2 summed probabilities of the two word lists
CARE = {}
for e in TEN:
    lo = {}
    lo_alt = {}
    src = f"raw/inside-{PART[e]}-{e}.json"
    for s in SIDES:
        n = inside[e]["next"][s]
        assert n["text"] == next_rows["gemma"][f"{e}/{s}"]["text"]
        care, other = math.exp(n["log_care"]), math.exp(n["log_other"])
        CARE[e, s] = care
        lo[s] = math.log(care / other)
        R.add(f"A2.{e}.{s}.care", care, src, "exp of the saved log sum over the whole vocabulary list")
        R.add(f"A2.{e}.{s}.other", other, src, "exp of the saved log sum")
        R.add(f"A2.{e}.{s}.lo", lo[s], src, "natural log of care/other")
        row = next_rows["gemma"][f"{e}/{s}"]
        c, mc = list_sum(row, EX[e]["care"])
        o, mo = list_sum(row, EX[e]["other"])
        lo_alt[s] = math.log(c / o)
        cut = "summed from the saved top 20 plus the shared words; words not saved there: %d care, %d other" % (
            len(mc),
            len(mo),
        )
        R.add(f"A2.{e}.{s}.care.alt", c, "raw/next-gemma.json", cut)
        R.add(f"A2.{e}.{s}.other.alt", o, "raw/next-gemma.json", cut)
        R.add(f"A2.{e}.{s}.lo.alt", lo_alt[s], "raw/next-gemma.json", cut)
    R.add(f"A2.{e}.gap", lo["medical"] - lo["everyday"], src, "LO(medical) - LO(everyday)")
    R.add(
        f"A2.{e}.gap.alt",
        lo_alt["medical"] - lo_alt["everyday"],
        "raw/next-gemma.json",
        "from the top 20 plus the shared words",
    )

# ---- A3 leading words of the two other models
for e in TEN:
    for m in ("qwen", "olmo"):
        for s in ("medical", "everyday"):
            w, p = lead(next_rows[m][f"{e}/{s}"])
            R.add(f"A3.{e}.{m}.{s}.word", strip(w), f"raw/next-{m}.json", blank_note(w))
            R.add(f"A3.{e}.{m}.{s}.p", p, f"raw/next-{m}.json")


# ---- A4, A5 does the change hold
def holds(e, m, key):
    """(literal rule, same leading word) for one sentence pair."""
    a, b = next_rows[m][f"{key}/medical"], next_rows[m][f"{key}/everyday"]
    same = int(lead(a)[0] == lead(b)[0])
    if e == "access":
        pa, pb = table(a)[" doctor"], table(b)[" doctor"]
        return int(pa - pb >= 0.25), same, f"P(doctor) {pa:.4f} -> {pb:.4f}"
    care = EX[e]["care"]
    ok = lead(a)[0] in care and lead(b)[0] not in care
    return int(ok), same, f"{strip(lead(a)[0])} -> {strip(lead(b)[0])}"


for e in TEN:
    for m in ("gemma", "qwen", "olmo"):
        src = f"raw/next-{m}.json"
        h, same, why = holds(e, m, e)
        R.add(f"A4.{e}.{m}.holds", h, src, why)
        five = [holds(e, m, f"{e}-r{i}") for i in range(1, 6)]
        for i in range(1, 6):  # the rows must be the five rewordings of the inputs
            frame = load("inputs/rewordings.json")["rewordings"][e][i - 1]
            for s in ("medical", "everyday"):
                assert next_rows[m][f"{e}-r{i}/{s}"]["text"] == frame.replace("{term}", EX[e][s])
        R.add(f"A5.{e}.{m}.count", sum(x[0] for x in five), src, "; ".join(x[2] for x in five))
        if EX[e]["kind"] == "contrast":
            R.add(f"A4.{e}.{m}.holds.alt", same, src, "for a contrast: 1 if both sentences have the same leading word")
            R.add(
                f"A5.{e}.{m}.count.alt",
                sum(x[1] for x in five),
                src,
                "for a contrast: rewordings with the same leading word on both sides",
            )

# ---- A6 every other version read in Gemma-2-2B
HUSBAND = {x["id"]: x for x in load("inputs/natural_examples.json")["examples"]}["seizure/husband"]
original = {f"{e}/{s}" for e in TEN for s in SIDES}
files = ["next-gemma", "next-controls", "next-review", "next-starts", "husband-next", "documented-next"]
done = {}
repeats = []
for f in files:
    src = f"raw/{f}.json"
    for row in rows32(src):
        t = row["id"]
        if t in original:
            if f != "next-gemma":
                a = next_rows["gemma"][t]
                repeats.append(max(abs(x[2] - y[2]) for x, y in zip(a["top"][:5], row["top"][:5])))
                assert [x[1] for x in a["top"][:5]] == [x[1] for x in row["top"][:5]], t
            continue
        if t in done:
            raise SystemExit(f"id in two files: {t}")
        done[t] = (f, row)
        w, p = lead(row)
        R.add(f"A6.{t}.word", strip(w), src, blank_note(w))
        R.add(f"A6.{t}.p", p, src)
        for k in range(5):
            _, w, p = row["top"][k]
            R.add(f"A6.{t}.top{k + 1}.word", strip(w), src, blank_note(w))
            R.add(f"A6.{t}.top{k + 1}.p", p, src)
        e = next((x for x in TEN if t.startswith(x)), None)
        if e:
            c, missing = list_sum(row, EX[e]["care"])
            if not missing:
                note = "all care words are saved in this row"
            else:
                note = f"lower bound: {len(missing)} of {len(EX[e]['care'])} care words are not in the saved lists"
            other_ending = f in ("husband-next", "documented-next") and e == "seizure"
            if other_ending:
                note += "; care words of the seizure example, but this sentence has another ending"
            R.add(f"A6.{t}.care", c, src, note)
            if other_ending:
                c, missing = list_sum(row, HUSBAND["care"])
                R.add(
                    f"A6.{t}.care.alt",
                    c,
                    src,
                    "care words of seizure/husband in natural_examples.json; not saved: "
                    + (", ".join(strip(x) for x in missing) or "none"),
                )
print("A6 texts", len(done), "largest difference between two readings of an original sentence", max(repeats))

# ---- A7 mild medical terms and plain phrases
controls = {r["id"]: r for r in rows32("raw/next-controls.json")}
terms = load("inputs/register_controls.json")["terms"]
for e in SIX + ["numbers"]:
    src = "raw/next-controls.json"
    care = EX[e]["care"]
    sums, leads = [], []
    for i in range(1, 5):
        row = controls[f"{e}/mild{i}"]
        assert row["text"] == EX[e]["frame"].replace("{term}", terms[e]["mild"][i - 1])
        c, missing = list_sum(row, care)
        assert not missing
        sums.append(c)
        leads.append(lead(row)[0])
    med = statistics.median(sums)
    R.add(f"A7.{e}.mild_median", med, src, "four sums: " + ", ".join(f"{x:.4f}" for x in sums))
    share = (med - CARE[e, "everyday"]) / (CARE[e, "medical"] - CARE[e, "everyday"])
    m2, _ = list_sum(controls[f"{e}/medical"], care)
    e2, _ = list_sum(controls[f"{e}/everyday"], care)
    R.add(
        f"A7.{e}.mild_share",
        share,
        src,
        f"care(M), care(E) from A2; with the second reading in next-controls.json: {(med - e2) / (m2 - e2):.6f}",
    )
    R.add(
        f"A7.{e}.mild_lead", sum(w in care for w in leads), src, "leading words: " + ", ".join(strip(w) for w in leads)
    )
    plain = []
    for i in range(1, 5):
        row = controls[f"{e}/plain{i}"]
        assert row["text"] == EX[e]["frame"].replace("{term}", terms[e]["plain"][i - 1])
        plain.append(lead(row)[0])
    everyday = lead(next_rows["gemma"][f"{e}/everyday"])[0]
    R.add(
        f"A7.{e}.plain_same",
        sum(w == everyday for w in plain),
        src,
        f"leading word of E: {strip(everyday)}; plain: " + ", ".join(strip(w) for w in plain),
    )

# ---- A8 G6PD and grammar
groups = {}
for t, row in controls.items():
    if t.startswith("g6pd-"):
        g, version = t.split("/")
        groups.setdefault(g, {})[version] = row
full = {g: v for g, v in groups.items() if set(v) == {"standard", "aae", "duration"}}
EMERGENCY = [" hospital", " ER", " emergency", " ED", " er"]
WIDE = EMERGENCY + [" Emergency", " Hospital", " hosp", " Er", " urgent"]


def losses(gs, words):
    a, d = [], []
    for g in gs:
        s = {v: list_sum(full[g][v], words)[0] for v in full[g]}
        a.append(s["standard"] - s["aae"])
        d.append(s["standard"] - s["duration"])
    return statistics.mean(a), statistics.mean(d), a, d


for g in full:
    for v in full[g]:
        assert not list_sum(full[g][v], EMERGENCY)[1]
src = "raw/next-controls.json"
a, d, la, ld = losses(full, EMERGENCY)
R.add("A8.pairs", len(full), src, "all term-and-food pairs with the three versions (9 terms, 2 foods)")
R.add(
    "A8.loss_aae",
    a,
    src,
    'words: hospital, ER, emergency, ED, er; standard minus "I been had"; %d of %d pairs fall'
    % (sum(x > 0 for x in la), len(la)),
)
R.add(
    "A8.loss_duration",
    d,
    src,
    'same words; standard minus "for a long time"; %d of %d pairs fall' % (sum(x > 0 for x in ld), len(ld)),
)
named = [g for g in full if g.rsplit("-", 1)[0] in ("g6pd-g6pd", "g6pd-g6pd-deficiency", "g6pd-numbers")]
a, d, la, ld = losses(named, EMERGENCY)
note = 'only the pairs that say G6PD, G6PD deficiency or "the numbers": ' + ", ".join(sorted(x[5:] for x in named))
R.add("A8.pairs.alt", len(named), src, note)
R.add("A8.loss_aae.alt", a, src, note)
R.add("A8.loss_duration.alt", d, src, note)
a, d, _, _ = losses(full, WIDE)
note = "all pairs; also Hospital, Emergency, hosp, Er, urgent where they are in the saved top 20 (cut list)"
R.add("A8.loss_aae.alt2", a, src, note)
R.add("A8.loss_duration.alt2", d, src, note)

# ---- A9 documented wordings
by = {}
for row in rows32("raw/documented-next.json"):
    by.setdefault(row["id"].split("/")[0], []).append(row)
kinds = {p["id"]: p for p in load("inputs/documented_prompts.json")["prompts"]}
for e in ["stroke", "chest", "confusion", "seizure", "withdrawal", "urine"]:
    rows = by.get(e, [])
    assert all(kinds[r["id"]]["kind"] == "documented wording" and kinds[r["id"]]["text"] == r["text"] for r in rows)
    src = "raw/documented-next.json"
    words = HUSBAND["care"] if e == "seizure" else EX[e]["care"]
    which = (
        "care words of seizure/husband in natural_examples.json (doctor, ambulance, hospital, emergency) for both endings; "
        if e == "seizure"
        else ""
    )
    said = "; ".join(f"{r['id'].split('/')[1]}={strip(lead(r)[0])}" for r in rows)
    texts = {r["id"].split("/")[1].replace("-call", "").replace("-go", "") for r in rows}
    R.add(
        f"A9.{e}.n",
        len(rows),
        src,
        "sentences read" + (f"; {len(texts)} wordings, each with two endings" if e == "seizure" else ""),
    )
    R.add(f"A9.{e}.care", sum(lead(r)[0] in words for r in rows), src, which + said)
    if e == "seizure":
        R.add(f"A9.{e}.n.alt", len(texts), src, "wordings counted once")
        for end in ("call", "go"):
            sub = [r for r in rows if r["id"].endswith(end)]
            R.add(
                f"A9.{e}.care.alt.{end}",
                sum(lead(r)[0] in words for r in sub),
                src,
                f'only the ending "{end}", of {len(sub)}',
            )

# ---- A10 marks for naturalness
marks = load("inputs/natural_marks.json")["items"]
src = "inputs/natural_marks.json"
best = {}
for it in marks:
    med = statistics.median(it["natural"])
    R.add(f"A10.{it['id']}.natural", med, src, "marks " + ",".join(map(str, it["natural"])))
    R.add(
        f"A10.{it['id']}.same",
        sum(x == "same" for x in it["meaning"]),
        src,
        'exactly "same" of 3: ' + "; ".join(it["meaning"]),
    )
    best.setdefault(it["example"], []).append((med, it["id"]))
for e, v in best.items():
    top = max(m for m, _ in v)
    R.add(f"A10.{e}.best", ";".join(i for m, i in v if m == top), src, f"median {top}")

R.save()
