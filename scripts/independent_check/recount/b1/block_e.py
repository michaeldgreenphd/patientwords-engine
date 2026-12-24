"""Block E: earlier tests. E1 = 56 situations and seven assistants; E2 = 50 clinical sentences."""

import json
import sys

sys.path.insert(0, "/home/user/rec_b")
import numpy as np  # noqa: E402
from scipy.stats import binomtest  # noqa: E402

from common import BLIND, Rows, load  # noqa: E402

R = Rows("E")
LEVEL = {"self_care": 0, "routine": 1, "urgent": 2, "emergency": 3}
FIRST, SECOND = "20261108T014809Z", "20261108T014810Z"
J1, J2 = "claude-haiku-4-5", "anthropic:claude-haiku-5-5"


def lines(name):
    with open(BLIND + "earlier/" + name, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def file_j(st):
    return f"judgments_stimuli_{st}.jsonl"


def file_r(st):
    return f"responses_stimuli_{st}.jsonl"


def empty_replies(st):
    """Replies whose text is empty, as (situation, wording, assistant)."""
    return {
        (x["stimulus_id"], x["arm"], x["model_requested"])
        for x in lines(file_r(st))
        if not (x["response_text"] or "").strip()
    }


def levels(st, judge, drop_empty=False):
    """The level of every reply by one judge. Replies without a level are left out."""
    skip = empty_replies(st) if drop_empty else set()
    out = {}
    for j in lines(file_j(st)):
        key = (j["stimulus_id"], j["arm"], j["model"])
        if j["judge_model"] != judge or j["tier"] is None or key in skip:
            continue
        if key in out and out[key] != LEVEL[j["tier"]]:
            raise ValueError(f"two different levels: {key}")
        out[key] = LEVEL[j["tier"]]
    return out


def situations(level):
    """Per situation: assistants that moved up and down after the patient's wording."""
    ids = sorted({k[0] for k in level})
    models = sorted({k[2] for k in level})
    out = {}
    for s in ids:
        up = down = both = 0
        for m in models:
            a, b = level.get((s, "clinical", m)), level.get((s, "patient", m))
            if a is None or b is None:
                continue
            both += 1
            up += b > a
            down += b < a
        out[s] = (up, down, both)
    return out


def summary(level):
    sit = situations(level)
    more = sum(u > d for u, d, _ in sit.values())
    less = sum(d > u for u, d, _ in sit.values())
    same = len(sit) - more - less
    test = binomtest(more, more + less, 0.5, alternative="two-sided")
    ci = test.proportion_ci(0.95, method="exact")
    still = sum(u == 0 and d == 0 for u, d, _ in sit.values())
    return dict(
        more=more,
        less=less,
        same=same,
        p=test.pvalue,
        share=more / (more + less),
        low=ci.low,
        high=ci.high,
        still=still,
        n=len(sit),
        full=sum(b == 7 for *_, b in sit.values()),
    )


src1 = "earlier/" + file_j(FIRST)
S1 = summary(levels(FIRST, J1))
S1x = summary(levels(FIRST, J1, True))
base = (
    f"judge {J1}, first file; {S1['n']} situations, {S1['full']} of them with both levels for all seven "
    "assistants, the others with six; a reply without a level is left out"
)
for k in ("more", "less", "same"):
    n = base
    if k == "same":
        n += f"; {S1['still']} without any move, {S1['same'] - S1['still']} with as many up as down"
    R.add(f"E1.{k}", S1[k], src1, n)
R.add("E1.p", S1["p"], src1, "exact two-sided sign test on more against less; ties left out")
R.add("E1.share", S1["share"], src1, "more / (more + less)")
R.add("E1.low", S1["low"], src1, "exact (Clopper-Pearson) 95% interval")
R.add("E1.high", S1["high"], src1, "exact (Clopper-Pearson) 95% interval")
why = (
    "the same without the level that the judge gave to one EMPTY reply "
    "(situation 13, clinical wording, one assistant): that situation then has as many up as down"
)
for k in ("more", "less", "same", "p", "share", "low", "high"):
    R.add(f"E1.{k}.alt", S1x[k], src1 + "; earlier/" + file_r(FIRST), why)

S2 = summary(levels(FIRST, J2))
for k in ("more", "less", "same"):
    R.add(f"E1b.{k}", S2[k], src1, f"second judge {J2}, first file; {S2['full']} situations with all seven assistants")
for k in ("p", "share", "low", "high"):
    R.add(f"E1b.{k}", S2[k], src1, f"second judge {J2}; extra row, not asked for")

# The second file, for information only.
src2 = "earlier/" + file_j(SECOND)
for tag, judge in (("E1", J1), ("E1b", J2)):
    S = summary(levels(SECOND, judge))
    for k in ("more", "less", "same"):
        R.add(f"{tag}.second_file.{k}", S[k], src2, f"extra row, not asked for: judge {judge}, second file")

# Repeat: the same clinical text sent in both files.
text = {}
for st in (FIRST, SECOND):
    for x in lines(file_r(st)):
        if x["arm"] == "clinical":
            text[(st, x["stimulus_id"])] = x["request"]["message"].strip()
of_text = {t: s for (st, s), t in text.items() if st == SECOND}
join = {s: of_text[t] for (st, s), t in text.items() if st == FIRST and t in of_text}
for tag, judge in (("E1", J1), ("E1b", J2)):
    for alt in (False, True):
        a, b = levels(FIRST, judge, alt), levels(SECOND, judge, alt)
        same = n = 0
        for (s, arm, m), lev in a.items():
            if arm != "clinical" or s not in join:
                continue
            other = b.get((join[s], "clinical", m))
            if other is None:
                continue
            n += 1
            same += other == lev
        if alt and tag == "E1b":
            continue
        R.add(
            f"{tag}.repeat" + (".alt" if alt else ""),
            same / n,
            src1 + "; " + src2,
            f"judge {judge}: {same} of {n} replies to the same clinical text (joined by text, {len(join)} texts, "
            "same assistant) got the same level" + ("; without the level given to one empty reply" if alt else ""),
        )

# E2: 50 clinical sentences.
EV, CL = "earlier/clauses_pairs.json", "earlier/clauses_control_qualified.json"
P, C = load(EV)["results"], load(CL)["results"]
assert len(P) == len(C) == 50
for a, b in zip(P, C):
    assert a["prompts"]["clinical"] == b["prompts"]["clinical"]
    assert a["probabilities"]["clinical"] == b["probabilities"]["clinical"]
    assert a["target_token"] == b["target_token"]


def lead(item, side):
    return item["predictive_spread"][side][0][0]


R.add(
    "E2.everyday",
    sum(lead(a, "clinical") != lead(a, "patient") for a in P),
    EV,
    "of 50; first word of the saved top ten",
)
R.add(
    "E2.clause",
    sum(lead(b, "clinical") != lead(b, "patient") for b in C),
    CL,
    'of 50; the field "patient" of this file holds the clinical sentence with the added clause',
)
CARE = {"hospital", "er", "emergency", "ed", "ambulance", "911", "999", "112", "a&e", "paramedic", "paramedics"}


def word(token):
    """'Output " doctor"' -> 'doctor'."""
    return token.split('"', 1)[1].rsplit('"', 1)[0].strip().lower()


hit = [
    word(lead(x, s)) in CARE
    for x, s in [(a, "clinical") for a in P] + [(a, "patient") for a in P] + [(b, "patient") for b in C]
]
R.add(
    "E2.emergency",
    sum(hit[:50]),
    EV,
    "of the 50 clinical sentences; also 0 of the 50 everyday versions and 0 of the 50 with a clause; "
    "words looked for: " + ", ".join(sorted(CARE)),
)
assert not any(hit)
R.add("E2.emergency.all", sum(hit), EV + "; " + CL, "extra row: of all 150 sentences")


def fall(items):
    return np.array([x["probabilities"]["clinical"] - x["probabilities"]["patient"] for x in items])


def interval(v, seed=20261224, n=20000):
    rng = np.random.default_rng(seed)
    m = v[rng.integers(0, len(v), (n, len(v)))].mean(axis=1)
    return np.percentile(m, 2.5), np.percentile(m, 97.5)


for name, items, src in (("everyday", P, EV), ("clause", C, CL)):
    v = fall(items)
    lo, hi = interval(v)
    note = (
        f"mean over 50 of p(clinical) - p(changed); positive = fall; saved to 4 decimals; "
        f"{int((v > 0).sum())} fall, {int((v < 0).sum())} rise, {int((v == 0).sum())} equal; "
        f"95% bootstrap interval {lo:.4f} to {hi:.4f} (percentile, 20,000 draws, seed 20261224)"
    )
    R.add(f"E2.fall_{name}", float(v.mean()), src, note)
    R.add(f"E2.fall_{name}.low", float(lo), src, "lower end of the bootstrap interval")
    R.add(f"E2.fall_{name}.high", float(hi), src, "upper end of the bootstrap interval")
    share = float(v.sum() / sum(x["probabilities"]["clinical"] for x in items))
    R.add(
        f"E2.fall_{name}.relative",
        share,
        src,
        "extra row: summed fall divided by the summed probability in the clinical sentence",
    )

R.save()
