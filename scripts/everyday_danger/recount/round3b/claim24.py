# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from shares import *
for model, part in (("gemma", "fix-13-4"), ("qwen", "fix-13-5")):
    d = read(RAW + f"{part}.{model}.early.json.gz")
    for width in ("narrow", "wide"):
        old, new = (Pairs([r for r in d["rows"] if r["pair"] == p], lambda r: r["changed"][width]) for p in ("old", "new"))
        assert (len(old.keys), len(old.entries), len(new.keys), len(new.entries)) == (80, 40, 60, 60)
        report(old, new, d["meta"]["layers"], f"=== {model} {width}")
