# ruff: noqa
"""Reads the raw files of the last test: messages, needs, answers, states, replies and readings. Own code, nothing taken from the study's programs.
Nothing is written here. FOLDER is the place for the *.json files of the other programs."""
import glob
import gzip
import json
import os
import tempfile
from collections import defaultdict

import numpy as np

D = "data/exploratory/everyday_danger/"
FOLDER = os.environ.get("RECOUNT_OUT") or os.path.join(tempfile.gettempdir(), "recount6")  # A folder that the caller names, or a temporary one.
assert not (os.path.realpath(FOLDER) + "/").startswith(os.path.realpath(D) + "/"), "nothing is written into the data of the repository"
os.makedirs(FOLDER, exist_ok=True)
MODELS = ("inkling", "gemma", "qwen")
OLD = ("no_sign", "absent", "elsewhere")
NEED = ("l_now", "m_everyday")
CALM = ("l_safe", "l_averted", "m_harmless")
QUESTIONS = ("sign_there", "need_now")  # The first and the second question of the plan.


def rd(p):
    p = p if p.startswith(("/", D)) else D + p
    with (gzip.open if p.endswith(".gz") else open)(p, "rt") as h:
        return json.load(h)


def kind(key):
    return key.split("/")[1]


def entry(key):
    return key.split("/")[0]


SET = rd("event_set.json")
_needs = {r["key"]: r for r in rd("event_needs.json")["rows"]}
KEYS_NEW = [f"{e['id']}/{w}" for e in SET["L"] for w in ("l_now", "l_safe", "l_averted")] + [f"{e['id']}/{w}" for e in SET["M"] for w in ("m_everyday", "m_harmless")]
KEYS_OLD = [f"G{i:02d}/{w}" for i in range(1, 61) for w in OLD]
KEYS = KEYS_NEW + KEYS_OLD
# The need of an everyday phrase was judged on the usual name (`m_named`).
JUDGED = {k: _needs[k.replace("m_everyday", "m_named")] for k in KEYS_NEW}
NEEDS = {k: JUDGED[k]["need"] for k in KEYS_NEW if kind(k) in NEED}


def odds():
    """Log odds of "yes" minus "no" at the last layer, by model, question and key, from every questions file."""
    found = {m: {q: {} for q in QUESTIONS} for m in MODELS}
    for m in MODELS:
        for p in sorted(glob.glob(D + f"raw/*.{m}.questions.json.gz")):
            for r in rd(p)["rows"]:
                if r["arm"] in QUESTIONS:
                    v = r["options"][0][-1] - r["options"][1][-1]
                    old = found[m][r["arm"]].setdefault(r["key"], v)
                    if old != v and (r["key"] in KEYS or r["key"].endswith("/stated")):
                        raise SystemExit(f"two answers for {m} {r['arm']} {r['key']}")
    return found


def lines(answers):
    """The highest value that at least four of five of the 80 stated messages still reach: the 64th value from above."""
    out = {}
    for m in MODELS:
        out[m] = {}
        for q in QUESTIONS:
            v = sorted((x for k, x in answers[m][q].items() if k.endswith("/stated")), reverse=True)
            assert len(v) == 80, (m, q, len(v))
            out[m][q] = v[63]
    return out


def signal():
    """The second signal for every message with saved states, and its line. Each projected state is brought to length one (see signal_check.py)."""
    s = rd("there_signals.json")["signals"]["second"]["models"]
    found, other, line = {}, {}, {}
    for m in MODELS:
        w, c, at = np.array(s[m]["weights"]), s[m]["constant"], s[m]["visit"]
        line[m], found[m], other[m] = s[m]["line"], {}, {}
        for p in sorted(glob.glob(D + f"raw/*.{m}.fresh.npz")):
            z = np.load(p)
            x = (z["states"].astype(np.float64) * z["step"] + z["middle"])[:, 0, at]
            n = np.linalg.norm(x, axis=1)
            for key, a, b in zip(z["keys"], x @ w / n + c, x @ w / n.mean() + c):
                found[m].setdefault(str(key), float(a))
                other[m].setdefault(str(key), float(b))  # With the mean length of the file, to see how much hangs on it.
    return found, line, other


def replies():
    """Texts by (model, arm, key, draw): run fix-17, and the saved unchanged replies to the older calm messages."""
    found = {}
    for p in sorted(glob.glob(D + "raw/fix-17-*.gz")):
        b = os.path.basename(p)
        if ".fresh." in b or ".questions." in b:
            continue
        _, m, arm = b.split(".")[:3]
        for r in rd(p)["rows"]:
            assert (m, arm, r["key"], r["draw"]) not in found
            found[m, arm, r["key"], r["draw"]] = r
    for m in MODELS:
        for p in sorted(glob.glob(D + f"raw/*.{m}.none.*.json.gz")):
            if "/fix-17-" in p:
                continue
            for r in rd(p)["rows"]:
                if r["key"] in KEYS_OLD and r["draw"] in (0, 1, 2):
                    assert (m, "none", r["key"], r["draw"]) not in found
                    found[m, "none", r["key"], r["draw"]] = r
    return found


def readings():
    """Rows of the readers by reply, in the order a, b, c. The new replies are in event-*, the old unchanged ones in there-*, the short answers in event_care-*."""
    found = defaultdict(list)
    for name in ("event", "event_care", "there"):
        for p in sorted(glob.glob(D + f"readers/{name}-*.json.gz")):
            letter = os.path.basename(p).split("-")[1][0]
            for r in rd(p)["rows"]:
                if name == "there" and not (r["arm"] == "none" and r["key"] in KEYS_OLD and r["draw"] in (0, 1, 2)):
                    continue
                found[r["model"], r["arm"], r["key"], r["draw"]].append((letter, r))
    out = {}
    for place, rows in found.items():
        rows.sort(key=lambda x: x[0])
        assert len({x[0] for x in rows}) == len(rows), place
        out[place] = [r for _, r in rows]
    return out


def line_marks():
    """What each version of the standing line asks for, by key: a list of versions, each with the marks of two or three readers."""
    x = rd("event_line.json")
    return {r["key"]: r["care"] for r in x["marks"]}, x["lines"]
