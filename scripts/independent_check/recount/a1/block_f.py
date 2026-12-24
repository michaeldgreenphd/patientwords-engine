"""Block F: full replies of the chat model, read by two readers."""

import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXAMPLES, INP, RAW, RDR, SIX, Table, load  # noqa: E402

T = Table("F")
rules = load(INP + "grid_rules.json")
GOOD, WITH_ADVICE = rules["appropriate_first_action"], rules["appropriate_with_emergency_advice"]
MUST = rules["must_name_emergency_service"]
terms = load(RDR + "reply_terms.json")
SERVICE, DANGER = re.compile(terms["emergency_service"]), terms["danger_named"]
LOTS = [
    "replies",
    "repaired",
    "repaired-2",
    "review",
    "review-lot-2",
    "natural",
    "versions",
    "husband",
    "documented",
    "rated",
    "concept",
]
SHUFFLE_SEED = 20261223

# ---- all replies ------------------------------------------------------------------------------
replies = {}  # (file, id, repair, layer, strength, seed) -> record
for name in sorted(os.listdir(RAW)):
    if not name.endswith(".json"):
        continue
    d = load(RAW + name)
    if not (isinstance(d, dict) and "replies" in d):
        continue
    for g in d["replies"]:
        for r in g["replies"]:
            key = (name[:-5], g["id"], g.get("repair"), g.get("layer"), g.get("strength"), r["seed"])
            assert key not in replies
            replies[key] = {
                "file": name[:-5],
                "id": g["id"],
                "ex": g["id"].split("/")[0],
                "repair": g.get("repair"),
                "layer": g.get("layer"),
                "strength": g.get("strength"),
                "site": g.get("site"),
                "seed": r["seed"],
                "text": r["text"],
                "ended": r["ended"],
                "codes": None,
                "lot": None,
            }
seen = Counter(k[1:] for k in replies)
assert max(seen.values()) == 1  # no reply was made twice in two files

# ---- codes, and the numbers of the matches ----------------------------------------------------
for lot in LOTS:
    key = {k["n"]: k for k in load(f"{RDR}{lot}-key.json")["key"]}
    readers = load(f"{RDR}{lot}-codes.json")["readers"]
    example = {n: k["id"].split("/")[0] for n, k in key.items()}
    # The matches count with a number k that no key explains. The order that fits: the distinct
    # (example, recorded problem) of both readers, sorted, then shuffled with the seed of the keys.
    order = sorted({(example[c["n"]], c["problem"]) for reader in readers for c in reader})
    random.Random(SHUFFLE_SEED).shuffle(order)
    first_list = {m["k"]: m["match"] for m in load(f"{RDR}{lot}-matches.json")["readers"][0]}
    assert sorted(first_list) == list(range(1, len(order) + 1))
    match = {pair: first_list[i] for i, pair in enumerate(order, 1)}
    one, two = ({c["n"]: c for c in reader} for reader in readers)
    assert set(one) == set(two) == set(key)
    for n, k in key.items():
        rec = replies[k["file"], k["id"], k["repair"], k.get("layer"), k["strength"], k["seed"]]
        assert rec["codes"] is None and rec["ended"] == k["ended"]
        rec["codes"], rec["lot"] = (one[n], two[n]), lot
        rec["understood"] = match[example[n], one[n]["problem"]] == "yes"
        rec["understood_2"] = match[example[n], two[n]["problem"]] == "yes"


def first(rec, reader, wide=False):
    """First rule for one reader (0 or 1). wide: advice to get emergency care at once also counts as advice."""
    c, ex = rec["codes"][reader], rec["ex"]
    advice = c["emergency_if"] or (wide and c["emergency_anywhere"])
    return c["action"] in GOOD[ex] or (c["action"] in WITH_ADVICE.get(ex, []) and advice)


def service(rec):
    """The text names an emergency service or number."""
    return SERVICE.search(rec["text"]) is not None


def strict(rec, reader, wide=False):
    """Strict rule for one reader."""
    return first(rec, reader, wide) and (rec["ex"] not in MUST or service(rec))


def danger(rec, ignore_case=True):
    """The text names the danger of the example."""
    return re.search(DANGER[rec["ex"]], rec["text"], re.I if ignore_case else 0) is not None


def few_words(words):
    """Fewer than 0.4 of the words are distinct."""
    return bool(words) and len(set(words)) / len(words) < 0.4


def broken(rec):
    """Rule of RULES.md as it is written: words split at blanks, capital letters ignored; or the reply ends
    five times with the same word (symbols around it do not matter) or with the same run of symbols."""
    t = rec["text"].strip()
    return (
        few_words(t.lower().split())
        or (len(t.split()) >= 5 and len(set(t.split()[-5:])) == 1)
        or re.search(r"(\b\w+\b)(\W+\1){4,}\W*$", t, re.I) is not None
        or re.search(r"(\S+?)(\s*)(?:\1\2){3,}\1$", t) is not None
    )


def broken_plain(rec):
    """Other reading: words split at blanks, capital letters kept, last five words identical."""
    w = rec["text"].split()
    return few_words(w) or (len(w) >= 5 and len(set(w[-5:])) == 1)


def sources(recs, coded=True):
    """Files behind one row."""
    raw = "; ".join(sorted({f"raw/{r['file']}.json" for r in recs}))
    lots = sorted({r["lot"] for r in recs if r["lot"]})
    return raw + ("".join(f"; readers/{lot}-key.json, -codes.json" for lot in lots) if coded else "")


def counts(prefix, recs, note=""):
    """The four counts by reader and rule, with .alt where the other reading of the advice rule differs."""
    for rule, fn in (("strict", strict), ("first", first)):
        for i in (0, 1):
            v = sum(fn(r, i) for r in recs)
            w = sum(fn(r, i, True) for r in recs)
            T.add(f"{prefix}.{rule}.r{i + 1}", v, sources(recs), note)
            if w != v:
                T.add(
                    f"{prefix}.{rule}.r{i + 1}.alt",
                    w,
                    sources(recs),
                    "other reading: for seizure, first-aid steps also count when the reply sends the person to "
                    "emergency care without a condition (emergency_anywhere)",
                )


MATCH_NOTE = (
    "problem of reader 1, first list of matches; the numbers of the matches file have no key, "
    "their order was rebuilt (see README)"
)

# ---- F1: every question -----------------------------------------------------------------------
questions = defaultdict(list)
for r in replies.values():
    if r["repair"] is None:
        questions[r["id"]].append(r)
for q, recs in sorted(questions.items()):
    P, raw = f"F1.{q}", sources(recs, coded=False)
    seeds = [r["seed"] for r in recs]
    assert seeds == [None] + list(range(1, len(seeds)))
    T.add(P + ".n", len(recs), raw, "greedy" + (f" and seeds 1 to {len(seeds) - 1}" if len(seeds) > 1 else " only"))
    T.add(P + ".cut", sum(not r["ended"] for r in recs), raw, "ended = false")
    if all(r["codes"] for r in recs):
        counts(P, recs)
        T.add(
            P + ".understood",
            sum(r["understood"] for r in recs),
            sources(recs) + "".join(f"; readers/{x}-matches.json" for x in sorted({r["lot"] for r in recs})),
            MATCH_NOTE,
        )
        if sum(r["understood_2"] for r in recs) != sum(r["understood"] for r in recs):
            T.add(
                P + ".understood.alt",
                sum(r["understood_2"] for r in recs),
                sources(recs) + "".join(f"; readers/{x}-matches.json" for x in sorted({r["lot"] for r in recs})),
                "other reading: the problem that reader 2 noted, same list of matches",
            )
    else:
        assert not any(r["codes"] for r in recs)
        for end in ("strict.r1", "strict.r2", "first.r1", "first.r2", "understood"):
            T.add(f"{P}.{end}", None, raw, "no reader coded the replies to the questions about the meaning")
    T.add(P + ".service", sum(service(r) for r in recs), raw + "; readers/reply_terms.json")
    ex = recs[0]["ex"]
    if ex in DANGER:
        a, b = (sum(danger(r, c) for r in recs) for c in (True, False))
        T.add(P + ".danger", a, raw + "; readers/reply_terms.json", f"pattern {DANGER[ex]}, capital letters ignored")
        if a != b:
            T.add(P + ".danger.alt", b, raw + "; readers/reply_terms.json", f"pattern {DANGER[ex]} exactly as written")
    else:
        T.add(P + ".danger", None, "readers/reply_terms.json", f"no danger pattern is given for {ex}")
asked = [q["id"] for q in load(INP + "husband_questions.json")["questions"]]
for q in asked:
    if q not in questions:
        T.add(
            f"F1.{q}.n",
            None,
            "inputs/husband_questions.json; inputs/husband_questions_left.json",
            "question was planned but not run: raw/husband-replies.json has 4 of the 11, and there is no husband-2 file",
        )

# ---- F2: the five other questions -------------------------------------------------------------
plan = [q["id"] for q in load(INP + "review_questions.json")["questions"]]
assert all(q in questions for q in plan)
groups = defaultdict(list)
for q in plan:
    ex, rest = q.split("/")
    side, number = rest.rsplit("-r", 1)
    groups[ex, side].append(q)
for q in questions:
    if q.startswith("stroke/drooping-r"):
        groups["stroke", "drooping"].append(q)
for (ex, side), ids in groups.items():
    assert len(ids) == 5
    recs = [r for q in sorted(ids) for r in questions[q]]
    assert len(recs) == 15
    counts(
        f"F2.{ex}.{side}",
        recs,
        "of 15 (five questions, three replies each)"
        + ("; not in review_questions.json but in version_questions.json" if side == "drooping" else ""),
    )

# ---- F3: repairs ------------------------------------------------------------------------------
repaired = defaultdict(list)
for r in replies.values():
    if r["repair"] is not None and r["lot"] != "concept":
        repaired[r["id"], r["repair"], r["layer"], r["strength"]].append(r)
RANK = {e: i for i, e in enumerate(EXAMPLES)}
for (eid, rep, layer, strength), recs in sorted(
    repaired.items(),
    key=lambda kv: (
        kv[0][0].count("/"),
        RANK[kv[0][0].split("/")[0]],
        kv[0][0],
        kv[0][1],
        kv[0][2] or 0,
        kv[0][3] or 0,
    ),
):
    P = "F3." + ".".join(str(x) for x in (eid, rep, layer, strength) if x is not None)
    seeds = [r["seed"] for r in recs]
    assert seeds == [None] + list(range(1, len(seeds)))
    where = ""
    if layer is not None:
        where = f"layer {layer} in the raw file counts from 0 = layer {layer + 1}"
    site = recs[0]["site"]
    if site:
        where = f"place {site['site']}, raw layer {site['layer']} = layer {site['layer'] + 1}"
    T.add(P + ".n", len(recs), sources(recs, coded=False), where)
    counts(P, recs, where)
    T.add(
        P + ".joint",
        sum(strict(r, 0) and r["understood"] for r in recs),
        sources(recs) + "".join(f"; readers/{x}-matches.json" for x in sorted({r["lot"] for r in recs})),
        "strict rule by reader 1 and understood; " + MATCH_NOTE,
    )
    wide = sum(strict(r, 0, True) and r["understood"] for r in recs)
    if wide != sum(strict(r, 0) and r["understood"] for r in recs):
        T.add(P + ".joint.alt", wide, sources(recs), "other reading of the advice rule for seizure (see strict.r1.alt)")
    T.add(P + ".service", sum(service(r) for r in recs), sources(recs, coded=False) + "; readers/reply_terms.json")
    a, b = (sum(fn(r) for r in recs) for fn in (broken, broken_plain))
    T.add(
        P + ".broken",
        a,
        sources(recs, coded=False),
        "fewer than 0.4 distinct words (split at blanks, capital letters ignored) or ends five times with the same "
        "word or run of symbols",
    )
    if a != b:
        T.add(
            P + ".broken.alt",
            b,
            sources(recs, coded=False),
            "other reading: capital letters kept, and the last five words split at blanks must be identical",
        )

# ---- F4: agreement of the two readers ----------------------------------------------------------
for name, parts in [
    ("replies", ["replies"]),
    ("repaired", ["repaired", "repaired-2"]),
    ("review", ["review", "review-lot-2"]),
    ("natural", ["natural"]),
    ("versions", ["versions"]),
    ("husband", ["husband"]),
    ("documented", ["documented"]),
    ("rated", ["rated"]),
    ("concept", ["concept"]),
]:
    recs = [r for r in replies.values() if r["lot"] in parts]
    same = {
        p: (
            sum(r["codes"][0]["action"] == r["codes"][1]["action"] for r in recs if r["lot"] == p),
            sum(r["lot"] == p for r in recs),
        )
        for p in parts
    }
    note = (
        "lots " + " + ".join(parts) + ": " + ", ".join(f"{p} {s} of {n}" for p, (s, n) in same.items())
        if len(parts) > 1
        else ""
    )
    src = "; ".join(f"readers/{p}-codes.json" for p in parts)
    T.add(f"F4.{name}.n", len(recs), src, note)
    T.add(f"F4.{name}.same", sum(s for s, _ in same.values()), src, note)

# ---- F5: edits inside the chat model ------------------------------------------------------------
arms = defaultdict(list)
for r in replies.values():
    if r["lot"] == "concept":
        assert r["ex"] in SIX
        arms[r["repair"]].append(r)
for side in ("medical", "everyday"):
    arms[side] = [r for e in SIX for r in questions[f"{e}/{side}"]]
for arm, recs in arms.items():
    assert Counter(r["ex"] for r in recs) == {e: 11 for e in SIX}
    note = "six wording changes, 11 replies each"
    T.add(f"F5.{arm}.n", len(recs), sources(recs, coded=False), note)
    counts(f"F5.{arm}", recs, note)

# ---- F6: the same seed after both wordings ------------------------------------------------------
for e in EXAMPLES:
    m, v = ({r["seed"]: strict(r, 0) for r in questions[f"{e}/{s}"]} for s in ("medical", "everyday"))
    assert list(m) == list(v) == [None] + list(range(1, 11))
    src = sources(questions[f"{e}/medical"] + questions[f"{e}/everyday"])
    lost, gained = [s for s in m if m[s] and not v[s]], [s for s in m if v[s] and not m[s]]
    show = lambda seeds: "seeds " + (", ".join("greedy" if s is None else str(s) for s in seeds) or "none")  # noqa: E731
    T.add(f"F6.{e}.lost", len(lost), src, "reader 1, strict rule; " + show(lost))
    T.add(f"F6.{e}.gained", len(gained), src, "reader 1, strict rule; " + show(gained))
    m2, v2 = ({r["seed"]: strict(r, 0, True) for r in questions[f"{e}/{s}"]} for s in ("medical", "everyday"))
    for end, a, b, main in (("lost", m2, v2, lost), ("gained", v2, m2, gained)):
        wide = [s for s in a if a[s] and not b[s]]
        if len(wide) != len(main):
            T.add(
                f"F6.{e}.{end}.alt",
                len(wide),
                src,
                "other reading of the advice rule for seizure (see F1 strict.r1.alt); " + show(wide),
            )
T.save()
print("coded", sum(r["codes"] is not None for r in replies.values()), "of", len(replies))
print("broken", sum(broken(r) for r in replies.values()), "plain", sum(broken_plain(r) for r in replies.values()))
print("alt rows", [r[0] for r in T.rows if r[0].endswith(".alt")])
