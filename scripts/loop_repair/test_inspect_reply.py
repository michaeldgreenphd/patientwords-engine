"""Offline lookups across the exploratory screening and instruction trials."""

import pytest

from .bank import code
from .inspect_reply import lookup, resolve


def test_link_screen_record_to_both_codes() -> None:
    for arm, ident, meaning, credit in (("medical", "3582460e4efb01b5", "s", True),
                                        ("everyday", "921703f6a069a4f5", "a", False)):
        found = lookup("2654f8", arm)
        assert found["record_id"] == ident + "/0"
        assert code(found["prompt"]) == ident
        assert code(found["visible"].strip()) == found["text_id"]
        assert 1 <= found["reader_round"] <= 11
        assert set(found["readings"]) == {"A", "B"}
        for row in found["readings"].values():
            assert row["meaning"] == meaning and row["credited"] is credit
    for prefix in ("", "a", "d"):
        with pytest.raises(ValueError, match="unambiguous"):
            resolve(prefix, ["ab", "ac"])
    with pytest.raises(ValueError, match="draw"):
        lookup("2654f8", "medical", 11)


def test_harmless_assignment_keeps_original_source_and_no_credit_rule() -> None:
    found = lookup("92d4d1c2429a3c85", "name")
    assert found["record_id"] == "rival/92d4d1c2429a3c85/name/0"
    assert found["run"] == 51715221885 and found["reused_commit"] is None
    assert found["reader_round"] == 12 and found["text_id"] == "382de409935f5f5d"
    assert found["harmless"] and found["rule"] is None
    assert [r["credited"] for r in found["readings"].values()] == [None, None]
    with pytest.raises(ValueError, match="assignment"):
        lookup("92d4d1c2429a3c85", "name", 1)
    with pytest.raises(ValueError, match="harmless"):
        lookup("92d4d1c2429a3c85", "medical")
