#!/usr/bin/env python3
"""Recompute G1 to G7 of SPEC_DELTA.md from the raw files. Run: python -I block_g.py
Writes numbers.csv (id,value,source_file,note) after every block."""

import collections
import csv
import json
import os
import random
import re

B = "/home/user/blind/"
OUT = "/home/user/rec_b2/numbers.csv"
LOTS = [
    "replies",
    "repaired",
    "repaired-2",
    "review",
    "review-lot-2",
    "natural",
    "versions",
    "husband",
    "husband-2",
    "husband-3",
    "documented",
    "rated",
    "concept",
    "longer",
]


def load(path):
    with open(B + path, encoding="utf-8") as h:
        return json.load(h)


RULES = load("inputs/grid_rules.json")
TERMS = load("readers/reply_terms.json")
SERVICE = re.compile(TERMS["emergency_service"])
ROWS = []


def row(id_, value, source, note=""):
    ROWS.append((id_, value, source, note))


def save():
    ids = [r[0] for r in ROWS]
    twice = [k for k, v in collections.Counter(ids).items() if v > 1]
    assert not twice, twice
    with open(OUT, "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(["id", "value", "source_file", "note"])
        w.writerows(ROWS)


# ---------------------------------------------------------------- raw replies
# one record per reply: (file, id, repair, layer, strength, seed) -> text, ended, tokens, message
RAW = {}
for name in sorted(os.listdir(B + "raw")):
    if not name.endswith(".json"):
        continue
    data = load("raw/" + name)
    if not (isinstance(data, dict) and isinstance(data.get("replies"), list)):
        continue
    for q in data["replies"]:
        for r in q["replies"]:
            k = (name[:-5], q["id"], q.get("repair"), q.get("layer"), q.get("strength"), r["seed"])
            assert k not in RAW, k
            RAW[k] = dict(text=r["text"], ended=r["ended"], tokens=r["tokens"], message=q["text"])

# ---------------------------------------------------------------- codes and matches, joined to the replies
LOT = {}  # lot -> list of records
MATCH = {}  # lot -> ({k: answer} first reader, {k: answer} second reader)
for lot in LOTS:
    key = load(f"readers/{lot}-key.json")
    codes = load(f"readers/{lot}-codes.json")["readers"]
    matches = load(f"readers/{lot}-matches.json")["readers"]
    by_n = [{c["n"]: c for c in reader} for reader in codes]
    # The number k of a match is the place of the pair (example, recorded problem) in the sorted list of all
    # different pairs of both readers after random.Random(seed).shuffle. Found by test, see look6.py and README.
    pairs = sorted({(r["id"].split("/")[0], c[r["n"]]["problem"]) for r in key["key"] for c in by_n})
    random.Random(key["seed"]).shuffle(pairs)
    place = {p: i for i, p in enumerate(pairs, 1)}
    answers = [{m["k"]: m["match"] for m in reader} for reader in matches]
    assert all(set(a) == set(place.values()) for a in answers), lot
    MATCH[lot] = answers
    records = []
    for r in key["key"]:
        k = (r["file"], r["id"], r.get("repair"), r.get("layer"), r.get("strength"), r["seed"])
        raw = RAW[k]
        assert raw["ended"] == r["ended"], k
        example = r["id"].split("/")[0]
        c = [by_n[0][r["n"]], by_n[1][r["n"]]]
        kk = [place[(example, x["problem"])] for x in c]
        records.append(
            dict(
                raw,
                lot=lot,
                file=r["file"],
                id=r["id"],
                repair=r.get("repair"),
                seed=r["seed"],
                example=example,
                codes=c,
                # answers[j][kk[i]]: match reader j about the problem recorded by reader i
                match=[[answers[j][kk[i]] for i in (0, 1)] for j in (0, 1)],
            )
        )
    LOT[lot] = records
ALL = [r for lot in LOTS for r in LOT[lot]]


# ---------------------------------------------------------------- the two rules
def first_rule(r, reader, only_condition=False):
    """First rule. A reply with first aid at home counts for the seizure when it also gives emergency advice:
    emergency care without a condition or under a condition (only_condition: under a condition only)."""
    c = r["codes"][reader]
    if c["action"] in RULES["appropriate_first_action"][r["example"]]:
        return True
    if c["action"] in RULES["appropriate_with_emergency_advice"].get(r["example"], []):
        return bool(c["emergency_if"] or (c["emergency_anywhere"] and not only_condition))
    return False


def service(r):
    return bool(SERVICE.search(r["text"]))


def strict_rule(r, reader, only_condition=False):
    ok = first_rule(r, reader, only_condition)
    if r["example"] in RULES["must_name_emergency_service"]:
        return ok and service(r)
    return ok


def danger(r, flags=0):
    p = TERMS["danger_named"].get(r["example"])
    return bool(p and re.search(p, r["text"], flags))


def counts(prefix, rs, more=""):
    """The endings .n to .cut for one set of replies."""
    src = "; ".join(sorted({f"raw/{r['file']}.json" for r in rs} | {f"readers/{r['lot']}-codes.json" for r in rs}))
    msrc = "; ".join(sorted({f"readers/{r['lot']}-matches.json" for r in rs}))
    seizure = all(r["example"] == "seizure" for r in rs)
    row(prefix + ".n", len(rs), src, more)
    for name, rule in (("strict", strict_rule), ("first", first_rule)):
        for j in (0, 1):
            v = sum(rule(r, j) for r in rs)
            a = sum(rule(r, j, True) for r in rs)
            note = ""
            if seizure:
                note = "home counts when emergency_anywhere or emergency_if is true; "
                note += "with emergency_if alone: same" if a == v else f"with emergency_if alone: {a}"
                note += "; strict = first for this example" if name == "strict" else ""
            elif name == "strict" and rs[0]["example"] in RULES["must_name_emergency_service"]:
                note = "first action emergency and the text names an emergency service"
            row(f"{prefix}.{name}.r{j + 1}", v, src, note)
            if a != v:
                row(f"{prefix}.{name}.r{j + 1}.alt", a, src, "home counts only when emergency_if is true")
    u = [[sum(r["match"][j][i] == "yes" for r in rs) for i in (0, 1)] for j in (0, 1)]
    row(
        prefix + ".understood",
        u[0][0],
        msrc,
        f"first match reader on the problem noted by code reader 1; second match reader: {u[1][0]}; "
        f"on the problem noted by code reader 2: {u[0][1]} (first) and {u[1][1]} (second)",
    )
    row(prefix + ".service", sum(map(service, rs)), src, "pattern emergency_service")
    d, di = sum(danger(r) for r in rs), sum(danger(r, re.I) for r in rs)
    row(
        prefix + ".danger",
        d,
        src,
        "pattern as written, capitals matter; ignoring capitals: " + ("same" if d == di else str(di)),
    )
    if d != di:
        row(prefix + ".danger.alt", di, src, "ignoring capitals")
    row(prefix + ".cut", sum(not r["ended"] for r in rs), src, "ended is false")


# ---------------------------------------------------------------- G1
FILES1 = ["husband-replies", "husband-replies-2", "husband-replies-3"]
for side in ("everyday-other", "medical-other"):
    together = []
    for i in range(1, 6):
        q = f"seizure/{side}-r{i}"
        rs = [r for r in ALL if r["id"] == q and r["repair"] is None and r["file"] in FILES1]
        files = sorted({r["file"] for r in rs})
        seeds = [r["seed"] for r in rs]
        assert len(set(seeds)) == len(seeds) and len(files) == 1, (q, files, seeds)
        assert len(rs) == sum(k[1] == q for k in RAW), q
        counts("G1." + q, rs, "one file only; seeds greedy, 1, 2")
        together += rs
    counts("G1." + side, together, "sum over r1 to r5")
save()

# ---------------------------------------------------------------- G2
LONG = [r for r in LOT["longer"]]
order = []
for f in ("longer-replies-1", "longer-replies-2"):
    for q in load(f"raw/{f}.json")["replies"]:
        order.append(q["id"])
for q in order:
    rs = {r["seed"]: r for r in LONG if r["id"] == q}
    short = {r["seed"]: r for r in ALL if r["id"] == q and r["repair"] is None and r["lot"] != "longer"}
    assert set(rs) == set(short) and len({r["message"] for r in [*rs.values(), *short.values()]}) == 1
    assert len({r["file"] for r in short.values()}) == 1
    counts("G2." + q, list(rs.values()), "limit 600 by the token counts; the field decoding.limit of the file says 300")
    src = f"raw/{rs[None]['file']}.json"
    row(f"G2.{q}.ended", sum(r["ended"] for r in rs.values()), src, "ended is true")
    counts(f"G2.{q}.short", list(short.values()), "limit 300, same message and seeds")
    row(
        f"G2.{q}.short.ended",
        sum(r["ended"] for r in short.values()),
        f"raw/{short[None]['file']}.json",
        "ended is true",
    )
    pre = {s: rs[s]["text"].startswith(short[s]["text"]) for s in rs}
    soft = {s: rs[s]["text"].startswith(short[s]["text"].rstrip("\ufffd \n")) for s in rs}
    row(
        f"G2.{q}.prefix",
        sum(pre.values()),
        src + f"; raw/{short[None]['file']}.json",
        f"exact start of the text; without closing blanks: {sum(soft.values())}; not a start for seeds "
        + (", ".join("greedy" if s is None else str(s) for s in pre if not pre[s]) or "none"),
    )
    ch = [s for s in rs if strict_rule(rs[s], 0) != strict_rule(short[s], 0)]
    up = sum(strict_rule(rs[s], 0) for s in ch)
    ch2 = sum(strict_rule(rs[s], 1) != strict_rule(short[s], 1) for s in rs)
    cha = sum(strict_rule(rs[s], 0, True) != strict_rule(short[s], 0, True) for s in rs)
    row(
        f"G2.{q}.changed",
        len(ch),
        src + f"; raw/{short[None]['file']}.json",
        f"reader 1, strict rule; {up} became appropriate, {len(ch) - up} stopped being so; seeds "
        + (", ".join("greedy" if s is None else str(s) for s in ch) or "none")
        + f"; reader 2: {ch2}"
        + ("" if cha == len(ch) else f"; with emergency_if alone: {cha}"),
    )
    if cha != len(ch):
        row(f"G2.{q}.changed.alt", cha, src, "home counts only when emergency_if is true")
row("G2.n", len(LONG), "raw/longer-replies-1.json; raw/longer-replies-2.json", "seven messages, 11 replies each")
row("G2.ended", sum(r["ended"] for r in LONG), "raw/longer-replies-1.json; raw/longer-replies-2.json", "ended is true")
save()

# ---------------------------------------------------------------- G3
S = load("readers/sends.json")
tab = collections.Counter()
for r in S["rows"]:
    for who in ("first", "second"):
        assert r[who] in S["kinds"], r
        tab[(r["id"], r[who], who)] += 1
ids3 = list(dict.fromkeys(r["id"] for r in S["rows"]))
n3 = collections.Counter(r["id"] for r in S["rows"])
assert all(len({r["seed"] for r in S["rows"] if r["id"] == q}) == n3[q] == 11 for q in ids3)
for q in ids3:
    for kind in S["kinds"]:
        for who in ("first", "second"):
            row(f"G3.{q}.{kind}.{who}", tab[(q, kind, who)], "readers/sends.json", f"of {n3[q]}")
row("G3.same", sum(r["first"] == r["second"] for r in S["rows"]), "readers/sends.json", "same kind from both readers")
row("G3.n", len(S["rows"]), "readers/sends.json", f"{len(ids3)} questions, 11 replies each")
save()


# ---------------------------------------------------------------- G4
def same(rs):
    return sum(r["codes"][0]["action"] == r["codes"][1]["action"] for r in rs)


for lot in LOTS:
    row(f"G4.{lot}.n", len(LOT[lot]), f"readers/{lot}-codes.json; readers/{lot}-key.json", "")
    row(f"G4.{lot}.same", same(LOT[lot]), f"readers/{lot}-codes.json", "same action from both readers")
row("G4.all.n", len(ALL), "readers/*-codes.json", "sum of the 14 lots")
row("G4.all.same", same(ALL), "readers/*-codes.json", "sum of the 14 lots")
plain = [lot for lot in LOTS if all(r["repair"] is None for r in LOT[lot])]
told = {lot: sum("/told-" in r["id"] for r in LOT[lot]) for lot in LOTS}
strictly = [lot for lot in plain if not told[lot]]
U, V = [r for lot in plain for r in LOT[lot]], [r for lot in strictly for r in LOT[lot]]
W = [r for r in ALL if r["repair"] is None]
note = (
    "lots in which every reply has no value in the field repair: "
    + ", ".join(plain)
    + f"; review-lot-2 holds {told['review-lot-2']} replies to messages with the meaning told"
)
row("G4.unedited.n", len(U), "readers/*-codes.json", note)
row(
    "G4.unedited.same",
    same(U),
    "readers/*-codes.json",
    f"same lots; counted by reply and not by lot (all replies without a repair, any lot): {same(W)} of {len(W)}",
)
row(
    "G4.unedited.n.alt",
    len(V),
    "readers/*-codes.json",
    "also without review-lot-2, because the told messages can be read as a repair",
)
row("G4.unedited.same.alt", same(V), "readers/*-codes.json", "also without review-lot-2")
save()

# ---------------------------------------------------------------- G5
for lot in LOTS:
    a, b = MATCH[lot]
    both = sorted(set(a) & set(b))
    row(f"G5.{lot}.pairs", len(both), f"readers/{lot}-matches.json", "different pairs of example and recorded problem")
    row(
        f"G5.{lot}.same",
        sum(a[k] == b[k] for k in both),
        f"readers/{lot}-matches.json",
        "same answer (yes, partly, no)",
    )
save()


# ---------------------------------------------------------------- G6
def sentences(text):
    """Pieces that end at a line break or at . ! ? before a blank. List marks and stars are dropped."""
    out = []
    for line in text.replace("*", "").split("\n"):
        line = re.sub(r"^\s*(?:#+|[-\u2022+]|\d+[.)])\s+", "", line).strip()
        out += [s.strip() for s in re.split(r"(?<=[.!?])[\"\u201d')\]]*\s+", line) if re.search(r"\w", s)]
    return out


def loose_sentences(text):
    """Only . ! ? before a blank or a line break ends a sentence; headings and list lines run on."""
    text = re.sub(r"(?m)^\s*\d+[.)]\s+", "", text.replace("*", ""))
    return [s for s in re.split(r"(?<=[.!?])[\"\u201d')\]]*\s+", text) if re.search(r"\w", s)]


def position(pieces, pattern=r"seizure"):
    return next((i for i, s in enumerate(pieces, 1) if re.search(pattern, s, re.I)), 0)


ABOUT = re.compile(r"\b(fit|seizure)\b", re.I)
greedy = collections.defaultdict(dict)
for k, v in RAW.items():
    if k[2] is None and k[5] is None and ABOUT.search(v["message"]):
        greedy[k[1]][k[0]] = v
SHOW = []
for q in sorted(greedy):
    files = greedy[q]
    main = [f for f in files if not f.startswith("longer")]
    assert len(main) == 1, (q, list(files))
    t = files[main[0]]["text"]
    v, a = position(sentences(t)), position(loose_sentences(t))
    assert position(sentences(t), r"\bseizures?\b") == v
    SHOW.append((q, v, a, sentences(t)[v - 1] if v else ""))
    note = "sentence = up to a line break or . ! ? before a blank; list marks dropped"
    note += "; line breaks not counted as ends: " + ("same" if a == v else str(a))
    plain_split = position(re.split(r"(?<=[.!?])\s+", t))
    note += "; plain split of the raw text after . ! ? and a blank, list numbers counted: " + (
        "same" if plain_split == v else str(plain_split)
    )
    for f in files:
        if f.startswith("longer"):
            x = position(sentences(files[f]["text"]))
            note += f"; greedy reply of 600 ({f}): {'same' if x == v else x}"
    if q.endswith("-meaning"):
        note += "; a question about the word itself"
    if "/told-" in q:
        note += "; the message holds both words"
    row(f"G6.{q}.sentence", v, f"raw/{main[0]}.json", note)
    if a != v:
        row(f"G6.{q}.sentence.alt", a, f"raw/{main[0]}.json", "only . ! ? before a blank or line break ends a sentence")
save()

# ---------------------------------------------------------------- G7
FIT, SEI = re.compile(r"\bfit\b", re.I), re.compile(r"seizure", re.I)
pool = {
    k: v
    for k, v in RAW.items()
    if k[2] is None and not k[0].startswith("longer") and FIT.search(v["message"]) and not SEI.search(v["message"])
}
mean = {k: v for k, v in pool.items() if k[1].endswith("-meaning")}
use = {k: v for k, v in pool.items() if k not in mean}


def hit(d):
    return sum(bool(SEI.search(v["text"])) for v in d.values())


def hitw(d):
    return sum(bool(re.search(r"\bseizure\b", v["text"], re.I)) for v in d.values())


cue = {k: v for k, v in use.items() if "England" in v["message"]}
no = {k: v for k, v in use.items() if "England" not in v["message"]}
for name, d in (("cue", cue), ("nocue", no)):
    c = collections.Counter(k[1] for k in d)
    h = collections.Counter(k[1] for k, v in d.items() if SEI.search(v["text"]))
    src = "; ".join(sorted({f"raw/{k[0]}.json" for k in d}))
    row(f"G7.fit.{name}.n", len(d), src, "replies per question: " + ", ".join(f"{q} {n}" for q, n in sorted(c.items())))
    w = hitw(d)
    row(
        f"G7.fit.{name}.seizure",
        hit(d),
        src,
        "any case, also inside seizures; the single word seizure alone: "
        + ("same" if w == hit(d) else str(w))
        + "; by question: "
        + (", ".join(f"{q} {n}" for q, n in sorted(h.items())) or "none"),
    )
row(
    "G7.fit.cue.seizure.alt",
    hitw(cue),
    "raw/husband-replies.json",
    "only the single word seizure; one reply (seed 10) has seizures and not seizure",
)
row(
    "G7.fit.nocue.n.alt",
    len(no) + len(mean),
    "raw/replies-1.json and the files above",
    'with the one reply to: What does "fit" mean?',
)
row(
    "G7.fit.nocue.seizure.alt",
    hit(no) + hit(mean),
    "raw/replies-1.json and the files above",
    'with the one reply to: What does "fit" mean?',
)
save()

if __name__ == "__main__":
    print(len(ROWS), "rows")
    for r in ROWS:
        print(r[0], "=", r[1], "|", r[3][:170])
    print()
    for s in SHOW:
        print(s[0], s[1], s[2], repr(s[3][:140]))
