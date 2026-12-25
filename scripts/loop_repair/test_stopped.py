"""No estimate of a stopped intervention, even if tokenizer metadata survived."""

from collections import Counter

import pytest

from . import DATA, read
from . import stopped
from .bank import unpack
from .effects import ARMS
from .screen import readings, score


def test_distinguish_failed_request_from_unsubmitted_controls() -> None:
    plan, work, before = stopped.refusal()
    assert not before["rows"] and before["next_group"] == work["keys"][0]
    meta, rows = stopped.grid(score(unpack(), readings()[0]))
    assert meta["planned"] == {"listed": 14700, "continuation": 2100}
    assert meta["missing"] == {"refused_batch": 48, "stopped_before_submission": 16752}
    assert not meta["measured"] and meta["gap_closed"] is None
    assert all(r["gap"] is None and all(r[a + "_share"] is None for a in ARMS) for r in rows)
    assert all((r["group"] == before["next_group"]) == (r["run"] == stopped.REFUSAL) for r in rows)
    panel = read(DATA / "cases.json")
    assert set(plan["cases"]) == set(panel["groups"]["examined"])
    assert Counter(r["pair"] for r in rows if r["endpoint"] == "listed") == dict.fromkeys(plan["cases"], 420)


def test_stop_audit_rejects_returned_or_repeated_copies(monkeypatch) -> None:
    _, _, r = stopped.refusal()
    seen = [(stopped.REFUSAL, r)]
    monkeypatch.setattr(stopped, "runs", lambda op: iter(seen))
    seen.append(seen[0])
    with pytest.raises(ValueError, match="one stopped"):
        stopped.refusal()
    seen.pop()
    r["rows"]["x"] = []
    with pytest.raises(ValueError, match="stop reason"):
        stopped.refusal()


def test_do_not_infer_missing_vocabulary_from_a_null_effect(monkeypatch) -> None:
    original = stopped.runs
    monkeypatch.setattr(stopped, "runs", lambda op: original(op) if op != "written" else iter(()))
    with pytest.raises(ValueError, match="Missing metadata"):
        stopped.lexicon()
