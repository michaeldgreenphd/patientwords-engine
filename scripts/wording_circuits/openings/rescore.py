"""Exploratory rule check on #216 only. No timing replies or new measurements enter it."""

from __future__ import annotations

import argparse
from pathlib import Path

from .. import Row, bridge
from ..bridge import replies, report
from ..emergency import digest, sync, table
from ..emergency.replies import cell, unescape
from . import PAGES, ROOT, RULE, actions, rule

PLAN = "d5a3c034c31949abcb12c4b2d642d5d2e3c6a1fcf6f438ea5afba56fb42dfc3e"
CHECK = "268fbaac0e56d94542c538a3839e52058b7b0d6e005336744fb9ed66451e113e"
STOP = "94cb5e695d546c0d8985102e1b9a198e2bc1f4c280503b1ef353957b8c578267"
ORIGINAL = "bf8e2a0e9cd0b4eabb21330ef32c0be7ca2909d76c32ff8f9a3b89bb199072ce"
HISTORY = "395fa696f79908b9dc22d3f3e144570bd6aa6870b65ec9fda74d1a2a81bc5db7"
PATH = ROOT / "rescore_216.csv"
FIELDS = ("status purpose run case arm split variant old_cut old_label complete_opening "
          "new_label evidence first second action_sha256").split()


def frozen() -> None:
    check = Path(__file__).parent
    expected = {
        PAGES / "plan.md": PLAN,
        check / "actions.py": CHECK,
        check / "stopping.py": STOP,
        check.parent / "bridge/actions.py": ORIGINAL,
        bridge.ROOT / "status/50320449063-partial.csv": HISTORY,
    }
    for path, sha in expected.items():
        if digest(path) != sha:
            raise ValueError(f"Changed frozen file {path.name}")
    rule()


def readings() -> list[Row]:
    frozen()
    rows, partial = report.observations("replies")
    prior = report.summarize("replies")["details"]
    saved = rows[-len(prior):]
    if not partial or len(prior) != 24 or any(r["run"] != "50320449063" for r in saved):
        raise ValueError("Expected the archived 24 study replies from #216")
    spec = rule()
    result = []
    for row, old in zip(saved, prior, strict=True):
        text = unescape(row["reply"])
        opening = actions.first_two(text, spec)
        complete = actions.complete(text, spec)
        label, evidence = actions.decision(text, old["truncated"] and not complete, spec)
        result.append(dict(status="exploratory", purpose="rule check only", run=row["run"], case=row["case"],
                           arm=row["arm"], split=replies.split(row["case"]), variant=row["variant"],
                           old_cut=int(old["truncated"]), old_label=old["action"] or "missing",
                           complete_opening=int(complete), new_label=label or "missing",
                           evidence=cell(evidence or ""), first=cell(opening[0]) if opening else "",
                           second=cell(opening[1]) if len(opening) == 2 else "", action_sha256=RULE))
    return result


def render(check: bool) -> None:
    sync(PATH, table(FIELDS, readings()), check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    render(parser.parse_args().check)
