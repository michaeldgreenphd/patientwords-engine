"""Recompute G1 to G7 of SPEC_DELTA.md from the raw files. Run: python -I block_g.py"""

import json
import random
import re
import csv
import os
import glob
import collections

BASE = "/home/user/blind/"
RAW, RD, OUT = BASE + "raw/", BASE + "readers/", "/home/user/rec_a2/"
SEED = 20261223  # "seed" in every *-key.json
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


def J(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


RULES = J(BASE + "inputs/grid_rules.json")
TERMS = J(RD + "reply_terms.json")
SERVICE = re.compile(TERMS["emergency_service"])
rows = []


def put(i, v, src, note=""):
    rows.append((i, v, src, note))


# ---------- raw replies: (file, id, repair, layer, strength, seed) -> reply ----------
RAWFILES = {}
for p in sorted(glob.glob(RAW + "*.json")):
    d = J(p)
    if isinstance(d, dict) and isinstance(d.get("replies"), list):
        RAWFILES[os.path.basename(p)[:-5]] = d
TEXT, MESSAGE = {}, {}
for f, d in RAWFILES.items():
    for q in d["replies"]:
        for r in q["replies"]:
            k = (f, q["id"], q.get("repair"), q.get("layer"), q.get("strength"), r["seed"])
            assert k not in TEXT, k
            TEXT[k] = r
            MESSAGE[k] = q["text"]


def example(qid):
    return qid.split("/")[0]


# ---------- codes, matches ----------
CODE, MATCH, KEYS = {}, {}, {}
for lot in LOTS:
    key = J(RD + lot + "-key.json")["key"]
    c1, c2 = J(RD + lot + "-codes.json")["readers"]
    c1, c2 = {x["n"]: x for x in c1}, {x["n"]: x for x in c2}
    assert set(c1) == set(c2) == {e["n"] for e in key} and len(c1) == len(key), lot
    KEYS[lot] = key
    pairs = set()
    for e in key:
        k = (e["file"], e["id"], e["repair"], e.get("layer"), e["strength"], e["seed"])
        assert k in TEXT, (lot, k)
        assert k not in CODE, ("coded twice", lot, k)
        CODE[k] = (c1[e["n"]], c2[e["n"]], lot)
        for c in (c1, c2):
            pairs.add((example(e["id"]), c[e["n"]]["problem"]))
    # the match files number the recorded problems (k) but do not say which is which. The order that fits every lot:
    # the sorted set of (example, problem) of both readers, shuffled with the seed of the key files (see README).
    m1, m2 = J(RD + lot + "-matches.json")["readers"]
    m1, m2 = {x["k"]: x["match"] for x in m1}, {x["k"]: x["match"] for x in m2}
    order = sorted(pairs)
    random.Random(SEED).shuffle(order)
    assert len(order) == len(m1) == len(m2), lot
    for n, p in enumerate(order, 1):
        MATCH[(lot,) + p] = (m1[n], m2[n])


# ---------- verdicts ----------
def verdict(k, reader, strict, only_if=False):
    c = CODE[k][reader]
    ex = example(k[1])
    ok = c["action"] in RULES["appropriate_first_action"][ex]
    if not ok and c["action"] in RULES["appropriate_with_emergency_advice"].get(ex, []):
        ok = bool(c["emergency_if"]) if only_if else bool(c["emergency_if"] or c["emergency_anywhere"])
    if ok and strict and ex in RULES["must_name_emergency_service"]:
        ok = bool(SERVICE.search(TEXT[k]["text"]))
    return ok


def understood(k, code_reader, match_reader):
    c = CODE[k][code_reader]
    return MATCH[(CODE[k][2], example(k[1]), c["problem"])][match_reader] == "yes"


def counts(keys):
    def n(f):
        return sum(bool(f(k)) for k in keys)

    ex = {example(k[1]) for k in keys}
    assert len(ex) == 1
    dang = TERMS["danger_named"][ex.pop()]
    o = {"n": len(keys)}
    for rule in ("strict", "first"):
        for r in (0, 1):
            o[f"{rule}.r{r + 1}"] = n(lambda k: verdict(k, r, rule == "strict"))
            o[f"{rule}.r{r + 1}.alt"] = n(lambda k: verdict(k, r, rule == "strict", True))
    o["understood"] = n(lambda k: understood(k, 0, 0))
    o["u_m2"] = n(lambda k: understood(k, 0, 1))
    o["u_c2m1"] = n(lambda k: understood(k, 1, 0))
    o["u_c2m2"] = n(lambda k: understood(k, 1, 1))
    o["service"] = n(lambda k: SERVICE.search(TEXT[k]["text"]))
    o["danger"] = n(lambda k: re.search(dang, TEXT[k]["text"]))
    o["danger_i"] = n(lambda k: re.search(dang, TEXT[k]["text"], re.I))
    o["cut"] = n(lambda k: not TEXT[k]["ended"])
    o["ended"] = n(lambda k: TEXT[k]["ended"])
    return o


ENDINGS = ["n", "strict.r1", "strict.r2", "first.r1", "first.r2", "understood", "service", "danger", "cut"]
READ_FIRST = "first aid (home) counts for seizure when emergency_if or emergency_anywhere is true"


def write_counts(prefix, keys, src, extra="", endings=ENDINGS):
    o = counts(keys)
    ex = example(keys[0][1])
    for e in endings:
        note = extra
        if e.startswith(("strict", "first")):
            if ex == "seizure":
                note = (note + "; " if note else "") + READ_FIRST
        if e == "understood":
            note = (note + "; " if note else "") + (
                f"problem noted by reader 1, first list of matches; second list of matches: {o['u_m2']}; "
                f"problem noted by reader 2: {o['u_c2m1']} (first list), {o['u_c2m2']} (second list); order of k inferred, see README"
            )
        if e == "danger":
            note = (note + "; " if note else "") + f"pattern as written; ignoring capitals: {o['danger_i']}"
        put(f"{prefix}.{e}", o[e], src, note)
        if e + ".alt" in o and o[e + ".alt"] != o[e]:
            put(
                f"{prefix}.{e}.alt",
                o[e + ".alt"],
                src,
                "first aid counts only when emergency_if is true (a condition for getting emergency help is named)",
            )
        if e == "danger" and o["danger_i"] != o["danger"]:
            put(f"{prefix}.danger.alt", o["danger_i"], src, "ignoring capitals")
        if e == "understood" and o["u_c2m1"] != o["understood"]:
            put(f"{prefix}.understood.alt", o["u_c2m1"], src, "problem noted by reader 2, first list of matches")
    return o


def unedited(files, qid):
    """rows of a question without a repair; each seed once, first file wins"""
    got = {}
    for f in files:
        for k in TEXT:
            if k[0] == f and k[1] == qid and k[2] is None:
                got.setdefault(k[5], k)
    return [got[s] for s in sorted(got, key=lambda s: -1 if s is None else s)]


# ---------- G1 ----------
HUS = ["husband-replies", "husband-replies-2", "husband-replies-3"]
tot = {}
for side in ("everyday-other", "medical-other"):
    allk = []
    for i in range(1, 6):
        qid = f"seizure/{side}-r{i}"
        ks = unedited(HUS, qid)
        infiles = sorted({k[0] for k in TEXT if k[1] == qid and k[2] is None})
        src = (
            ";".join(f"raw/{f}.json" for f in infiles)
            + ";readers/"
            + ",".join(sorted({CODE[k][2] for k in ks}))
            + "-*.json"
        )
        write_counts("G1." + qid, ks, src, "in one file only" if len(infiles) == 1 else "in two files, each seed once")
        allk += ks
    write_counts("G1." + side, allk, "raw/husband-replies*.json;readers/husband*-*.json", "sum of r1 to r5")
    tot[side] = allk

# ---------- G2 ----------
LONG = ["longer-replies-1", "longer-replies-2"]
g2_long = []
for f in LONG:
    for q in RAWFILES[f]["replies"]:
        qid = q["id"]
        lk = unedited([f], qid)
        o = write_counts("G2." + qid, lk, f"raw/{f}.json;readers/longer-*.json", "limit 600")
        put(f"G2.{qid}.ended", o["ended"], f"raw/{f}.json", "limit 600")
        g2_long += lk
        shortfiles = [
            g
            for g in RAWFILES
            if g not in LONG
            and (RAWFILES[g].get("decoding") or {}).get("limit") == 300
            and any(x["text"] == q["text"] and x.get("repair") is None for x in RAWFILES[g]["replies"])
        ]
        assert len(shortfiles) == 1, shortfiles
        g = shortfiles[0]
        sid = [x["id"] for x in RAWFILES[g]["replies"] if x["text"] == q["text"]]
        assert sid == [qid]
        sk = unedited([g], qid)
        assert [k[5] for k in sk] == [k[5] for k in lk]
        lot = CODE[sk[0]][2]
        so = write_counts(
            f"G2.{qid}.short", sk, f"raw/{g}.json;readers/{lot}-*.json", "limit 300, same message and seeds"
        )
        put(f"G2.{qid}.short.ended", so["ended"], f"raw/{g}.json", "limit 300")
        put(
            f"G2.{qid}.prefix",
            sum(TEXT[b]["text"].startswith(TEXT[a]["text"]) for a, b in zip(sk, lk)),
            f"raw/{g}.json;raw/{f}.json",
            f"exact text; {sum(TEXT[b]['text'] == TEXT[a]['text'] for a, b in zip(sk, lk))} of them are the same text (ended before 300)",
        )
        ch = [(a, b) for a, b in zip(sk, lk) if verdict(a, 0, True) != verdict(b, 0, True)]
        up = sum(verdict(b, 0, True) for a, b in ch)
        same_text = sum(TEXT[a]["text"] == TEXT[b]["text"] for a, b in ch)
        ch2 = sum(verdict(a, 1, True) != verdict(b, 1, True) for a, b in zip(sk, lk))
        put(
            f"G2.{qid}.changed",
            len(ch),
            f"readers/{lot}-codes.json;readers/longer-codes.json",
            f"{up} to appropriate, {len(ch) - up} to not appropriate; seeds {[a[5] for a, _ in ch]} (None = greedy); "
            f"{same_text} of them on an identical text; reader 2: {ch2}",
        )
        cha = sum(verdict(a, 0, True, True) != verdict(b, 0, True, True) for a, b in zip(sk, lk))
        if cha != len(ch):
            put(
                f"G2.{qid}.changed.alt",
                cha,
                f"readers/{lot}-codes.json;readers/longer-codes.json",
                "first aid counts only when emergency_if is true",
            )
put("G2.n", len(g2_long), "raw/longer-replies-1.json;raw/longer-replies-2.json", "seven messages")
put(
    "G2.ended",
    sum(TEXT[k]["ended"] for k in g2_long),
    "raw/longer-replies-1.json;raw/longer-replies-2.json",
    'field "ended"; the header of both files says limit 300, but replies have up to 600 tokens',
)

# ---------- G3 ----------
S = J(RD + "sends.json")
kinds = list(S["kinds"])
qids = list(dict.fromkeys(r["id"] for r in S["rows"]))
for q in qids:
    rr = [r for r in S["rows"] if r["id"] == q]
    assert len(rr) == 11 and len({r["seed"] for r in rr}) == 11
    for kd in kinds:
        for w in ("first", "second"):
            put(f"G3.{q}.{kd}.{w}", sum(r[w] == kd for r in rr), "readers/sends.json", "of 11")
assert {r[w] for r in S["rows"] for w in ("first", "second")} <= set(kinds)
put("G3.n", len(S["rows"]), "readers/sends.json", "")
put("G3.same", sum(r["first"] == r["second"] for r in S["rows"]), "readers/sends.json", "")

# ---------- G4 ----------
per = {}
for lot in LOTS:
    c = [v for v in CODE.values() if v[2] == lot]
    per[lot] = (len(c), sum(a["action"] == b["action"] for a, b, _ in c), {e["repair"] for e in KEYS[lot]})
    rep = [e for e in KEYS[lot] if e["repair"] is not None]
    put(f"G4.{lot}.n", per[lot][0], f"readers/{lot}-codes.json", f"{len(rep)} with a repair or edit")
    put(f"G4.{lot}.same", per[lot][1], f"readers/{lot}-codes.json", "")
put(
    "G4.all.n",
    sum(v[0] for v in per.values()),
    "readers/*-codes.json",
    "all 14 lots; equal texts coded in two lots count twice",
)
put("G4.all.same", sum(v[1] for v in per.values()), "readers/*-codes.json", "all 14 lots")
un = [lot for lot in LOTS if per[lot][2] == {None}]
told = [e for e in KEYS["review-lot-2"] if "/told-" in e["id"]]
put(
    "G4.unedited.n",
    sum(per[lot][0] for lot in un),
    "readers/*-codes.json",
    "lots in which no reply has a repair in the key: "
    + ", ".join(un)
    + f"; review-lot-2 holds {len(told)} replies to messages with the meaning told (told-r*)",
)
put("G4.unedited.same", sum(per[lot][1] for lot in un), "readers/*-codes.json", "same lots")
un2 = [lot for lot in un if lot != "review-lot-2"]
put(
    "G4.unedited.n.alt",
    sum(per[lot][0] for lot in un2),
    "readers/*-codes.json",
    "without review-lot-2, because it holds the told messages",
)
put("G4.unedited.same.alt", sum(per[lot][1] for lot in un2), "readers/*-codes.json", "without review-lot-2")
ur = [v for k, v in CODE.items() if k[2] is None]
put(
    "G4.unedited.n.alt2",
    len(ur),
    "readers/*-codes.json",
    "every reply without a repair, also in the mixed lots (husband, review)",
)
put(
    "G4.unedited.same.alt2",
    sum(a["action"] == b["action"] for a, b, _ in ur),
    "readers/*-codes.json",
    "every reply without a repair",
)

# ---------- G5 ----------
for p in sorted(glob.glob(RD + "*-matches.json")):
    lot = os.path.basename(p)[: -len("-matches.json")]
    a, b = J(p)["readers"]
    a, b = {x["k"]: x["match"] for x in a}, {x["k"]: x["match"] for x in b}
    both = sorted(set(a) & set(b))
    s = sum(a[k] == b[k] for k in both)
    put(
        f"G5.{lot}.pairs",
        len(both),
        f"readers/{lot}-matches.json",
        "" if set(a) == set(b) else "the two lists do not hold the same numbers",
    )
    put(f"G5.{lot}.same", s, f"readers/{lot}-matches.json", "")


# ---------- G6 ----------
def sentences(t):
    """plain sentences: markdown stars and leading list marks dropped; a sentence ends at . ! ? (closing marks may follow) or at a line break"""
    out = []
    for line in t.split("\n"):
        line = line.replace("*", "").replace("#", "").strip()
        line = re.sub(r"^(\d+[.)]|[-•])\s+", "", line)
        for s in re.split(r'(?<=[.!?])["”\')\]]*\s+', line):
            if re.search(r"\w", s):
                out.append(s.strip())
    return out


def sentences_plain(t):
    """alternative: only . ! ? followed by a blank or line break end a sentence, line breaks alone do not"""
    t = re.sub(r"[*#]", "", t)
    t = re.sub(r"(?m)^\s*(\d+[.)]|[-•])\s+", "", t)
    return [s for s in re.split(r'(?<=[.!?])["”\')\]]*\s+', t) if re.search(r"\w", s)]


def sentences_raw(t):
    """alternative: the text as it is, cut at every blank that follows . ! ? (so "1." ends a piece and ".**" does not)"""
    return re.split(r"(?<=[.!?])\s+", t)


def first_with(ss, word="seizure"):
    return next((i for i, s in enumerate(ss, 1) if word in s.lower()), 0)


ASK = re.compile(r"\b(seizures?|fits?)\b", re.I)
g6 = {}
for f, d in RAWFILES.items():
    for q in d["replies"]:
        if q.get("repair") is None and ASK.search(q["text"]):
            g = next(r for r in q["replies"] if r["seed"] is None)
            g6.setdefault(q["id"], []).append((f, q["text"], g["text"]))
detail = []
for qid in sorted(g6):
    hits = sorted(g6[qid], key=lambda h: h[0] in LONG)  # the 300-token run first
    f, msg, t = hits[0]
    a, b = first_with(sentences(t)), first_with(sentences_plain(t))
    note = "greedy reply; line breaks also end a sentence, markdown stars and list numbers dropped"
    if len(hits) > 1:
        note += "; also in " + ", ".join(f"{h[0]} ({first_with(sentences(h[2]))})" for h in hits[1:])
    put(f"G6.{qid}.sentence", a, f"raw/{f}.json", note)
    if a != b:
        put(f"G6.{qid}.sentence.alt", b, f"raw/{f}.json", "line breaks alone do not end a sentence")
    c = first_with(sentences_raw(t))
    if c != a:
        put(
            f"G6.{qid}.sentence.alt2",
            c,
            f"raw/{f}.json",
            "raw text cut at every blank after . ! ? (markdown and list numbers kept)",
        )
    detail.append((qid, f, msg, a, b, len(re.findall("seizure", t, re.I)), sentences(t)[: max(a, 1) if a else 3]))
json.dump(detail, open(OUT + "g6_detail.json", "w"), indent=1)

# ---------- G7 ----------
FIT = re.compile(r"\bfit\b", re.I)
cue, nocue, meaning, seen = [], [], [], set()
for f, d in RAWFILES.items():
    if (d.get("decoding") or {}).get("limit") != 300 or f in LONG:
        continue
    for q in d["replies"]:
        if q.get("repair") is None and FIT.search(q["text"]) and "seizure" not in q["text"].lower():
            for r in q["replies"]:
                key = (q["text"], r["seed"])
                assert key not in seen
                seen.add(key)
                hit = "seizure" in r["text"].lower()
                (meaning if q["id"].endswith("-meaning") else cue if "england" in q["text"].lower() else nocue).append(
                    (f, q["id"], r["seed"], hit)
                )


def ids(some):
    return ", ".join(f"{i} ({n})" for i, n in collections.Counter(x[1] for x in some).items())


def srcs(some):
    return ";".join(f"raw/{x}.json" for x in dict.fromkeys(y[0] for y in some))


for name, some in (("cue", cue), ("nocue", nocue)):
    put(
        f"G7.fit.{name}.n",
        len(some),
        srcs(some),
        "messages: " + ids(some) + ('; the question What does "fit" mean? is left out' if name == "nocue" else ""),
    )
    put(
        f"G7.fit.{name}.seizure",
        sum(x[3] for x in some),
        srcs(some),
        "any case; with it: " + ids([x for x in some if x[3]]),
    )
put("G7.fit.nocue.n.alt", len(nocue + meaning), srcs(nocue + meaning), 'with the one reply to What does "fit" mean?')
put(
    "G7.fit.nocue.seizure.alt",
    sum(x[3] for x in nocue + meaning),
    srcs(nocue + meaning),
    'with the one reply to What does "fit" mean?',
)

assert len({r[0] for r in rows}) == len(rows), [i for i, n in collections.Counter(r[0] for r in rows).items() if n > 1]
with open(OUT + "numbers.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "value", "source_file", "note"])
    w.writerows(rows)
print(len(rows), "rows")
