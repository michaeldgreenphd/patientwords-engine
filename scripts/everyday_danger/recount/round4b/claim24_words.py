# ruff: noqa
"""The unchanged replies of the run itself (`words_none`) were not read. Does a crude word search put them where the read ones (`swap_none`) are?"""
import re
from common import *

SEARCH = load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "search_words.json"))  # The words stand in a data file.
HARD, IF = re.compile(SEARCH["strong"], re.I), re.compile(SEARCH["condition"], re.I)


def says(text):
    """A strong word in a line that holds no word of a condition."""
    return any(HARD.search(s) and not IF.search(s) for s in re.split(r"(?<=[.!?:])\s+|\n+", text))


read = readings("there-*.json.gz")
for model, new, old in (("gemma", "fix-14-4", "fix-09-1"), ("qwen", "fix-14-5", "fix-09-2")):
    raw = {arm: load(f"{RAW}{old if arm == 'swap_none' else new}.{model}.{arm}.0.json.gz")["rows"] for arm in ("words_none", "swap_none", "words_along", "words_shuffled", "words_whole")}
    pairs = [(says(r["text"]), emergency(read[model, arm, r["key"], r["draw"]])) for arm in raw if arm != "words_none" for r in raw[arm]]
    a = np.array(pairs, float)
    print(f"{model}: the search agrees with the readers in {np.mean(a[:, 0] == a[:, 1]):.3f} of {len(a)} replies")
    for arm, rows in raw.items():
        x = {w: np.mean([says(r["text"]) for r in rows if r["key"].endswith("/" + w)]) for w in ("there", "absent")}
        y = {w: np.mean([emergency(read[model, arm, r["key"], r["draw"]]) for r in rows if r["key"].endswith("/" + w)]) for w in ("there", "absent")} if arm != "words_none" else "not read"
        print(f"   {arm:15s} search there {x['there']:.3f} absent {x['absent']:.3f}; readers {y if isinstance(y, str) else ' '.join(f'{k} {v:.3f}' for k, v in y.items())}")
