"""Ensure that the stop is binding and no copy, screen repeat or duplicate can run."""

from collections import Counter

import pytest

from . import WORKFLOW, digest, read
from . import text_trial as trial
from . import written
from .request import LIMITS


def test_schedule_and_inert_copy_grid() -> None:
    assert "copy" not in LIMITS and '"copy"' not in WORKFLOW.read_text()
    decision, plan = trial.freeze()
    assert not decision["tested"] and decision["primary_advanced"] is None
    assert decision == read(trial.RANK) and plan == read(written.TRIAL)
    assert plan["text_only"] and not plan["selected"]
    assert Counter(g["mode"] for g in plan["requests"].values()) == {"plain": 17, "think": 18}
    expected = Counter()
    for k, case in plan["tests"].items():
        if not case["affected"]:
            assert case["rivals"]["base"] == case["question"]["prompts"][1]
            expected[k, "base", 0] += 1
        for draw in range(11 if case["affected"] else 1):
            for arm in ("name", "explain", "think"):
                expected[k, arm, draw] += 1
    seen = Counter()
    for r in plan["requests"].values():
        assert len(r["items"]) <= written.SIZES[r["mode"]]
        for i in r["items"]:
            assert i["links"] == [[i["key"], i["name"]]]
            assert (r["mode"] == "think") == (i["name"] == "think")
            seen[i["key"], i["name"], r["draw"]] += 1
    assert sum(seen.values()) == 2597 and seen == expected
    with pytest.raises(ValueError, match="retired"):
        trial.groups(dict(plan, selected=["active.8.1.phrase.forward"]))
    first = next(iter(plan["affected"].values()))
    plan["tests"][first]["rivals"]["name"] = plan["tests"][first]["rivals"]["think"]
    with pytest.raises(ValueError, match="screen request"):
        trial.groups(plan)


def test_text_only_guard(monkeypatch) -> None:
    ranked, plan = trial.freeze()
    ledger = read(trial.DATA / "runs.json")["runs"]
    original = {"runs": ledger[:1+next(i for i, r in enumerate(ledger) if r["id"] == trial.REFUSAL)]}
    key = next(iter(plan["requests"]))
    work = dict(operation="written", mode="plain", sha256=digest(written.TRIAL), keys=[key], split=176)
    old_read = trial.read

    def fake_read(path):
        if path == trial.WORK:
            return work
        if path == trial.DATA / "runs.json":
            return original
        return old_read(path)

    monkeypatch.setattr(trial, "read", fake_read)
    monkeypatch.setattr(trial, "outstanding", lambda op, keys: keys)
    monkeypatch.setattr(trial, "freeze", lambda: (ranked, plan))
    trial.guard()
    for name, bad in [("mode", "copy"), ("mode", "think"), ("keys", [key, key]), ("sha256", "x")]:
        before = work[name]
        work[name] = bad
        with pytest.raises(ValueError):
            trial.guard()
        work[name] = before
    original["runs"].append(dict(operation="written", artifact={"outcome": "sandbox_refusal"}))
    with pytest.raises(ValueError, match="No further"):
        trial.guard()
