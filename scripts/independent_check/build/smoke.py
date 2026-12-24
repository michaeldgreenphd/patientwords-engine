"""A short trial of both kinds of job with one loaded model, before the budget is spent on a long one.

It checks that the tree of fixed continuations gives the same numbers as whole passes, and that a push of
length zero leaves the reply unchanged.
"""

from __future__ import annotations

from . import Row
from .passes import run as passes
from .replies import run as replies
from .talk import Talk


def run(args: Row) -> Row:
    talk = Talk(args.get("model", "gemma-2-2b-it"))
    first = passes(dict(args, label=f"{args['label']}-passes"), talk)
    second = replies(dict(args, label=f"{args['label']}-replies", messages=args["replies"]), talk)
    texts = {r["id"]: r["replies"][0]["text"] for r in second["replies"]}
    if texts["plain"] != texts["push-of-zero"]:
        raise RuntimeError("A push of length zero changed the reply")
    worst = max(abs(c["tree"] - c["whole"]) for c in first["check"].values())
    print("largest difference between tree and whole pass", worst, flush=True)
    if worst > 0.01:
        raise RuntimeError("The tree of continuations disagrees with whole passes")
    return dict(meta=args["meta"], largest_difference=worst, texts=texts)
