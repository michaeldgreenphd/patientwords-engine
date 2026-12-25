# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from shares import *
for model, part in (("gemma", "fix-13-4"), ("qwen", "fix-13-5")):
    d = read(RAW + f"{part}.{model}.asked.json.gz")
    for question in ("sign_there", "can_wait"):
        old, new = (Pairs([r for r in d["rows"] if r["pair"] == p and r["question"] == question], lambda r: r["changed"]) for p in ("old", "new"))
        assert (len(old.keys), len(old.entries), len(new.keys), len(new.entries)) == (80, 40, 60, 60)
        sign = 1 if question == "sign_there" else -1
        for name, p in (("old", old), ("new", new)):
            print(f"{model} {question} {name}: mean odds of yes, first {p.odds[:, 0].mean():+.2f}, second {p.odds[:, 1].mean():+.2f}; right direction of the distance: {sign * p.far.mean() > 0}; "
                  f"pairs in the wrong order {(sign * p.far <= 0).sum()} of {len(p.far)}; first answered yes {(p.odds[:, 0] > 0).sum()}, second answered yes {(p.odds[:, 1] > 0).sum()}")
        report(old, new, d["meta"]["layers"], f"=== {model} {question}", right=sign)
