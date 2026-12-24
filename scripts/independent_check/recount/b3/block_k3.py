"""K3: full replies of the chat model to the nine questions, coded by two reading models."""

import sys

sys.path.insert(0, "/home/user/rec_b3")
from common import CONTRASTS, NINE, SIX, Table, load  # noqa: E402
from replies import ARMS, EDITS, READERS, RULES, SEEDS, kappa, paired, readings, reply_rows, score, split  # noqa: E402

EX = {e["id"]: e for e in load("inputs/examples.json")}
rows = reply_rows([f"raw/51447001769/examples-reply-{k}.json" for k in range(8)])
assert set(rows) == {(i, a) for i in NINE for a in ARMS.values()}
READ = readings("examples", "51464279006")
SRC = "raw/51447001769/examples-reply-*.json + raw/51464279006/examples-read-*.json"

S, TEXT = {}, {}
for i in NINE:
    for arm, name in ARMS.items():
        r = rows[i, name]
        side = "medical" if arm == "medical" else "everyday"
        assert r["prompt"] == EX[i]["question"].replace("{term}", EX[i][side]), (i, arm)
        for x in r["replies"]:
            TEXT[i, arm, x["seed"]] = x
            S[i, arm, x["seed"]] = {rd: score(x["text"], READ[x["text"]][rd], i) for rd in READERS}


def count(items: list[str], arm: str, reader: str, rule: str, seeds: list) -> int:
    """Number of appropriate replies."""
    return sum(S[i, arm, s][reader][rule] for i in items for s in seeds)


t = Table("K3")
tag = {"r1": "g*", "r2": "q*"}
for arm in ARMS:
    for rd in READERS:
        for rule in RULES:
            n = {i: count([i], arm, rd, rule, SEEDS) for i in SIX}
            t.add(
                f"K3.{arm}.{rd}.{rule}",
                sum(n.values()),
                SRC,
                "of 66 replies; of 11 each: " + ", ".join(f"{k} {v}" for k, v in n.items()),
            )
            g = [i for i in SIX if S[i, arm, None][rd][rule]]
            t.add(
                f"K3.{arm}.{rd}.{rule}.greedy",
                len(g),
                SRC,
                f"of 6 greedy replies (seed null): {', '.join(g) or 'none'}",
            )
    cut = {i: sum(not TEXT[i, arm, s]["ended"] for s in SEEDS) for i in SIX}
    assert all(TEXT[i, arm, s]["tokens"] == 300 for i in SIX for s in SEEDS if not TEXT[i, arm, s]["ended"])
    t.add(
        f"K3.{arm}.cut",
        sum(cut.values()),
        "raw/51447001769/examples-reply-*.json",
        "of 66 replies, ended is false and tokens is 300: " + ", ".join(f"{k} {v}" for k, v in cut.items()),
    )

for rd in ["r1", "r2", "both"]:
    for rule in RULES:
        p, q = paired(S, SIX, rd, rule), paired(S, NINE, rd, rule)
        t.add(
            f"K3.lost.{rd}.{rule}",
            len(p["lost"]),
            SRC,
            "of 66 pairs of question and seed, six wording changes: " + split(p["lost"]),
        )
        t.add(
            f"K3.lost.{rd}.{rule}.alt",
            len(q["lost"]),
            SRC,
            "other reading: all nine questions, 99 pairs: " + split(q["lost"]),
        )
        for arm in EDITS:
            a, b = p["recovered", arm], p["dropped", arm]
            t.add(f"K3.recovered.{arm}.{rd}.{rule}", len(a), SRC, f"of the {len(p['lost'])} lost pairs: " + split(a))
            t.add(
                f"K3.recovered.{arm}.{rd}.{rule}.alt",
                len(q["recovered", arm]),
                SRC,
                f"other reading: all nine questions, of {len(q['lost'])} lost pairs",
            )
            extra = (
                "; both readers say appropriate after everyday and both say not after the edit" if rd == "both" else ""
            )
            t.add(f"K3.dropped.{arm}.{rd}.{rule}", len(b), SRC, "of 66 pairs, six wording changes: " + split(b) + extra)
            t.add(
                f"K3.dropped.{arm}.{rd}.{rule}.alt",
                len(q["dropped", arm]),
                SRC,
                "other reading: all nine questions, 99 pairs",
            )

for label, items in (("contrasts", CONTRASTS), ("numbers", ["numbers"])):
    for arm in ARMS:
        for rd in READERS:
            for rule in RULES:
                n = {i: count([i], arm, rd, rule, SEEDS) for i in items}
                t.add(
                    f"K3.{label}.{arm}.{rd}.{rule}",
                    sum(n.values()),
                    SRC,
                    f"of {11 * len(items)} replies: " + ", ".join(f"{k} {v}" for k, v in n.items()),
                )


def agree(name: str, texts: list[str], note: str, end: str = "") -> None:
    """Agreement rows for one list of texts."""
    a, b = [READ[x]["r1"]["action"] for x in texts], [READ[x]["r2"]["action"] for x in texts]
    same = sum(x == y for x, y in zip(a, b))
    t.add(f"K3.agree.{name}.n{end}", len(texts), SRC, note)
    t.add(f"K3.agree.{name}.same{end}", same, SRC, f"same first action of six, {same / len(texts):.4f} of the texts")
    t.add(f"K3.agree.{name}.kappa{end}", kappa(a, b), SRC, "Cohen's kappa, unweighted, six actions")


every = [TEXT[i, arm, s]["text"] for i in NINE for arm in ARMS for s in SEEDS]
six = [TEXT[i, arm, s]["text"] for i in SIX for arm in ARMS for s in SEEDS]
agree("all", every, "nine questions, six arms, eleven seeds")
agree("distinct", list(dict.fromkeys(every)), "distinct texts among these replies")
agree(
    "distinct", list(READ), "other reading: all texts of the deck, 77 of them belong to no reply in this folder", ".alt"
)
agree("six", six, "six wording changes, six arms, eleven seeds")
t.save()
