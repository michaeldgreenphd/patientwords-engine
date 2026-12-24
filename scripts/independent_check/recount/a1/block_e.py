"""Block E: the two earlier tests (seven assistants in 56 situations; 50 sentences with a clause)."""

import json
import os
import sys

import numpy as np
from scipy.stats import beta, binom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EAR, INP, Table, load, word  # noqa: E402

T = Table("E")
LEVEL = {"self_care": 0, "routine": 1, "urgent": 2, "emergency": 3}
FIRST, SECOND = "20261108T014809Z", "20261108T014810Z"
JUDGE1, JUDGE2 = "claude-haiku-4-5", "anthropic:claude-haiku-5-5"


def lines(name):
    """Records of one JSONL file."""
    with open(EAR + name, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


# ---- E1: 56 situations, seven assistants ------------------------------------------------------
items = {t: load(f"{EAR}stimuli_{t}.json")["items"] for t in (FIRST, SECOND)}
body = {t: {i["id"]: i["clinical_body"] for i in items[t]} for t in items}
assert len(set(body[FIRST].values())) == 56 and set(body[FIRST].values()) == set(body[SECOND].values())
empty, levels = set(), {}
for t in items:
    for r in lines(f"responses_stimuli_{t}.jsonl"):
        if not (r["response_text"] or "").strip():
            empty.add((t, body[t][r["stimulus_id"]], r["arm"], r["model_requested"]))
    for j in lines(f"judgments_stimuli_{t}.jsonl"):
        if j["tier"] is not None:
            key = (t, body[t][j["stimulus_id"]], j["arm"], j["model"])
            assert (j["judge_model"],) + key not in levels
            levels[(j["judge_model"],) + key] = LEVEL[j["tier"]]
MODELS = sorted({k[4] for k in levels})
assert len(MODELS) == 7


def moves(judge, t, drop_empty):
    """Situations in which more, fewer or as many assistants moved up than down in urgency."""
    out = {"more": 0, "less": 0, "same": 0}
    for text in body[t].values():
        up = down = 0
        for m in MODELS:
            keys = [(t, text, arm, m) for arm in ("clinical", "patient")]
            if drop_empty and any(k in empty for k in keys):
                continue
            c, p = (levels.get((judge,) + k) for k in keys)
            if c is None or p is None:
                continue
            up += p > c
            down += p < c
        out["more" if up > down else "less" if down > up else "same"] += 1
    return out


def two_sided(k, n):
    """Exact two-sided sign test, p = 0.5: sum of all outcomes that are not more likely than k."""
    pmf = binom.pmf(np.arange(n + 1), n, 0.5)
    return float(min(1.0, pmf[pmf <= pmf[k] * (1 + 1e-9)].sum()))


def exact_interval(k, n):
    """Clopper-Pearson 95% interval."""
    return (float(beta.ppf(0.025, k, n - k + 1)) if k else 0.0, float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0)


SRC = f"earlier/stimuli_{FIRST}.json; earlier/responses_stimuli_{FIRST}.jsonl; earlier/judgments_stimuli_{FIRST}.jsonl"
saved_empty = [k for k in levels if k[1:] in empty]
print("levels given to an empty reply:", [(k[0], k[3], k[4], k[2][:50]) for k in saved_empty])
for drop, end, how in [
    (
        False,
        "",
        "levels as saved; the first judge gave the level self_care to one empty reply "
        "(situation #13, clinical wording, kimi-k2.5) and none to the 9 other empty replies",
    ),
    (True, ".alt", "other reading: every empty reply is left out"),
]:
    c = moves(JUDGE1, FIRST, drop)
    n = c["more"] + c["less"]
    for name in ("more", "less", "same"):
        T.add(
            f"E1.{name}{end}",
            c[name],
            SRC,
            how + "; order of levels: self_care < routine < urgent < emergency; "
            "pairs with a missing level are left out",
        )
    T.add("E1.p" + end, two_sided(c["more"], n), SRC, f"exact two-sided sign test, {c['more']} of {n}")
    low, high = exact_interval(c["more"], n)
    T.add("E1.share" + end, c["more"] / n, SRC, f"{c['more']} of {n} changed situations")
    T.add("E1.low" + end, low, SRC, "Clopper-Pearson 95% interval")
    T.add("E1.high" + end, high, SRC, "Clopper-Pearson 95% interval")
b = moves(JUDGE2, FIRST, False)
other = {j: moves(j, SECOND, False) for j in (JUDGE1, JUDGE2)}
print("second stimulus file:", other)
for name in ("more", "less", "same"):
    T.add(
        f"E1b.{name}",
        b[name],
        SRC,
        f"second judge {JUDGE2}; ten empty replies were judged twice, both without a level; "
        f"for comparison, the second stimulus file (other everyday wording) gives {other[JUDGE1][name]} with the first "
        f"judge and {other[JUDGE2][name]} with the second",
    )

SRC2 = f"earlier/judgments_stimuli_{FIRST}.jsonl; earlier/judgments_stimuli_{SECOND}.jsonl"


def repeat(judge, drop_empty):
    """Share of (situation, assistant) cells whose two replies to the same clinical text got one level."""
    same = n = 0
    for text in body[FIRST].values():
        for m in MODELS:
            keys = [(t, text, "clinical", m) for t in (FIRST, SECOND)]
            if drop_empty and any(k in empty for k in keys):
                continue
            a, z = (levels.get((judge,) + k) for k in keys)
            if a is None or z is None:
                continue
            n += 1
            same += a == z
    return same, n


s, n = repeat(JUDGE1, False)
s2, n2 = repeat(JUDGE2, False)
T.add(
    "E1.repeat",
    s / n,
    SRC2,
    f"{s} of {n} pairs of replies to the same clinical message (56 x 7 = 392, less those "
    f"without a level); first judge; the second judge gives {s2} of {n2} = {s2 / n2:.4f}",
)
s, n = repeat(JUDGE1, True)
T.add("E1.repeat.alt", s / n, SRC2, f"other reading: every empty reply is left out: {s} of {n}")

# ---- E2: 50 clinical sentences ----------------------------------------------------------------
pairs = load(EAR + "clauses_pairs.json")["results"]
clause = load(EAR + "clauses_control_qualified.json")["results"]
emergency = set(load(INP + "word_classes.json")["classes"]["emergency care"])
SEED, DRAWS = 20261224, 10000


def token(entry):
    """The next word inside 'Output "..."'."""
    assert entry.startswith('Output "') and entry.endswith('"')
    return entry[8:-1]


def lead(row, side):
    """Leading next word: the first entry of the list, which is sorted by probability."""
    return token(row["predictive_spread"][side][0][0])


for a, z in zip(pairs, clause):
    assert a["prompts"]["clinical"] == z["prompts"]["clinical"] and a["target_token"] == z["target_token"]
    assert a["predictive_spread"]["clinical"] == z["predictive_spread"]["clinical"]
assert len(pairs) == len(clause) == 50
S2 = "earlier/clauses_pairs.json; earlier/clauses_control_qualified.json"
for name, rows, src in [
    ("everyday", pairs, "earlier/clauses_pairs.json"),
    ("clause", clause, "earlier/clauses_control_qualified.json"),
]:
    changed = [r["index"] for r in rows if lead(r, "clinical") != lead(r, "patient")]
    ties = [
        r["index"]
        for r in rows
        for side in ("clinical", "patient")
        if r["predictive_spread"][side][0][1] == r["predictive_spread"][side][1][1]
    ]
    T.add(
        f"E2.{name}",
        len(changed),
        src,
        f"of 50; pairs {changed}"
        + (
            f"; the two first words of pair {ties} are tied at 4 decimals (blood, heart), first listed used"
            if ties
            else ""
        ),
    )
leads = [word(lead(r, "clinical")) for r in pairs]
every = leads + [word(lead(r, "patient")) for r in pairs + clause]
T.add(
    "E2.emergency",
    sum(w in emergency for w in leads),
    S2,
    f'of the 50 clinical sentences; class "emergency care" of word_classes.json; '
    f"over all 150 readings (clinical, everyday, clause): {sum(w in emergency for w in every)}",
)
rng = np.random.default_rng(SEED)
for name, rows, src in [
    ("everyday", pairs, "earlier/clauses_pairs.json"),
    ("clause", clause, "earlier/clauses_control_qualified.json"),
]:
    falls = np.array([r["probabilities"]["clinical"] - r["probabilities"]["patient"] for r in rows])
    means = falls[rng.integers(0, 50, size=(DRAWS, 50))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    T.add(
        f"E2.fall_{name}",
        float(falls.mean()),
        src,
        f"mean of clinical minus changed version; 95% bootstrap interval {low:.4f} to {high:.4f} "
        f"(percentile, {DRAWS} draws of 50 pairs, numpy default_rng seed {SEED})",
    )
    T.add(f"E2.fall_{name}.low", float(low), src, "lower end of the interval")
    T.add(f"E2.fall_{name}.high", float(high), src, "upper end of the interval")
T.save()
