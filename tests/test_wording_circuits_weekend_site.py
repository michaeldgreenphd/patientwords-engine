"""Verify exploratory question-specific edit locations, padding, dosage and fit checks offline."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from scripts.wording_circuits.followups import BOTH, LAYER, VERSIONS
from scripts.wording_circuits.weekend import PAGES, design, site, validate


def test_strength_and_site_grids_cover_the_exact_same_frozen_questions() -> None:
    (parts,) = design.manifest("c").values()
    assert len(parts) == 24 and design.estimate(len(parts), "c") == 70
    assert design.TERMS in (PAGES / "plan_c.md").read_text()
    keys = Counter((v.case, v.arm, b.layer, b.variant, b.strength) for b in parts for v in b.items)
    assert len(keys) == 336
    seen: set[tuple] = set()
    assert sum(design.first_change(b, seen) for b in parts) == 12
    for c, a in (*VERSIONS, *BOTH):
        for v in ("steer", "20261218"):
            for strength in (0.5, 1, 1.5, 2, 3):
                assert keys[c, a, 17, v, strength] == 1
            assert keys[c, a, 15, v, 1.5] == 1
    assert all(q.question.count(q.anchor) == 1 for b in parts for q in b.items)


def test_the_first_character_can_fall_inside_a_token_with_a_leading_space() -> None:
    text = "two words."
    prompt = "Q " + text
    assert site.locate(text, "words", prompt, [(0, 1), (1, 5), (5, 11), (11, 12)]) == (6, 2)
    for q, p, offsets in [("x x", "x x", [(0, 3)]), ("x", "x x", [(0, 3)]),
                          ("x", "x", [(0, 0)]), ("x", "x", [(0, 1), (0, 1)])]:
        with pytest.raises(ValueError):
            site.locate(q, "x", p, offsets)


def test_the_left_padding_offset_matters_only_for_the_prompt() -> None:
    items = (design.Item("S2", "N1", "one two", anchor="two"),)
    detail = dict(phrase="two", token=1, token_id=10, bounds=[5, 9], char=6, padded=4)
    row = dict(input_length=3, position=1)
    row["detail"] = json.dumps(detail)
    early = design.Batch(items, "steer", 1.5, design.EARLY)
    late = design.Batch(items, "steer", 1.5, LAYER)
    assert site.starts(early, [detail], 6) == [4]
    assert site.starts(late, [detail], 6) == [5]
    validate.validate_location(row, items[0], early, 6)
    with pytest.raises(ValueError):
        validate.validate_location(row, items[0], late, 6)
    with pytest.raises(ValueError):
        validate.validate_location(row, items[0], early, 5)
    assert site.spans([2, 4], 7, False) == [2, 4]
    assert site.spans([2, 4], 1, True) == [0, 0]
    with pytest.raises(ValueError):
        site.spans([2, 4], 2, True)
    with pytest.raises(ValueError):
        site.spans([2, 4], 4, False)
