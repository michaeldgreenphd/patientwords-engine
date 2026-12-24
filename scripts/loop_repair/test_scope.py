"""Original source design and exact preservation of the frozen comparison set."""

from collections import Counter

from . import read
from .bank import unpack
from .replies import SLATE, panel
from .scope import PATH, RESTRICTED, audit, redo


def test_source_exclusions_precede_reply_reading() -> None:
    bank = unpack()
    scope = audit(bank)
    assert scope == read(PATH)
    rows = scope["labels"]
    assert len(rows) == 499
    reasons = Counter(r["source_controls"] for r in rows.values())
    assert reasons["changed_fact"] == 7
    assert sum(r["prior_different"] for r in rows.values()) == 13
    assert sum(r["restricted"] for r in rows.values()) == 426
    assert not any(r["restricted"] and (r["source_controls"] or r["prior_different"]) for r in rows.values())
    assert sum(r["prior_different"] for k, r in rows.items() if bank["pairs"][k]["status"] == "disputed") == 6


def test_restrict_and_retain_supplement() -> None:
    bank = unpack()
    eligible = read(PATH)
    alt = redo(bank, eligible)
    assert alt == read(RESTRICTED)
    assert len(alt["matches"]) == len({r["control"] for r in alt["matches"]}) == 162
    assert all(eligible["labels"][k]["restricted"] for k in alt["pairs"])
    original = read(SLATE)
    full = panel()
    assert len(full["pairs"]) == 383
    assert set(original["pairs"]) | set(alt["pairs"]) == set(full["pairs"])
    assert (len(full["new"]), len(full["reuse"])) == (576, 18)
    assert set(full["new"]).isdisjoint(full["reuse"])
