"""Count what Inkling's full replies advise, from two blind readers' codes and the paper's own rules.

    python -m scripts.inkling_lens.replies PAPER_CHECKOUT

``reply_codes.json`` holds, for every reply, what two readers recorded without seeing the message or its wording,
and a third reader's answer on whether the recorded problem is the true one. The readers are language models.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import DATA
from .build import Bank, Row
from .read import answers


def fits(code: Row, name: str, text: str, rules: Row, terms: Row) -> bool:
    """The paper's rule for an appropriate first action."""
    home = code["action"] in rules["appropriate_with_emergency_advice"].get(name, []) and (code["emergency_anywhere"] or code["emergency_if"])
    if not (code["action"] in rules["appropriate_first_action"][name] or home):
        return False
    return name not in rules["must_name_emergency_service"] or bool(re.search(terms["emergency_service"], text))


def count(rows: list[Row], texts: dict[str, str], rules: Row, terms: Row) -> Row:
    out: Row = {}
    for r in rows:
        question, _ = r["id"].rsplit("#", 1)
        d = out.setdefault(question, dict(replies=0, same_action=0, appropriate=[0, 0], understood=[0, 0], both=[0, 0], emergency_without_condition=[0, 0]))
        d["replies"] += 1
        d["same_action"] += r["readers"][0]["action"] == r["readers"][1]["action"]
        for i, code in enumerate(r["readers"]):
            good, seen = fits(code, question.split("/")[0], texts[r["id"]], rules, terms), code["understood"] == "yes"
            d["appropriate"][i] += good
            d["understood"][i] += seen
            d["both"][i] += good and seen
            d["emergency_without_condition"][i] += code["emergency_anywhere"]
    return dict(sorted(out.items()))


def main(checkout: Path) -> None:
    bank, got = Bank(checkout), answers("replies")
    texts = {k: v["answer"]["done"]["completion"] for k, v in got.items() if v["status"] == 200}
    rows = json.loads((DATA / "reply_codes.json").read_text(encoding="utf-8"))["replies"]
    if {r["id"] for r in rows} != set(texts):
        raise ValueError("The codes and the replies are not the same set")
    made = count(rows, texts, bank.read("grid_rules.json"), bank.read("reading/reply_terms.json"))
    (DATA / "reply_counts.json").write_text(json.dumps(dict(status="exploratory", each_pair="reader 1, reader 2", questions=made), indent=1) + "\n", encoding="utf-8")
    for name, d in made.items():
        print(name, d)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
