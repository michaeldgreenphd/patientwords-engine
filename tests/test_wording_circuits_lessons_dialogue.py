"""Offline exploratory tests of the D15 gate, native hook, reply scoring and request planner."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from scripts.wording_circuits import Row, request
from scripts.wording_circuits.emergency import replies
from scripts.wording_circuits.lessons import calibration as gate
from scripts.wording_circuits.lessons import dialogue, inputs, runtime


class FakeBlock:
    hook: Any = None

    def register_forward_hook(self, callback: Any) -> Any:
        self.hook = callback
        return SimpleNamespace(remove=lambda: setattr(self, "hook", None))


class State(dict):
    def clone(self) -> State:
        return State(self)


class FakeModel:
    def __init__(self) -> None:
        self.model = SimpleNamespace(layers=[FakeBlock()])

    def __call__(self, tokens: str, use_cache: bool) -> Any:
        block = self.model.layers[0]
        value, other = block.hook(block, (), (State({(0, 3): State(x=4)}), "extra"))
        assert other == "extra" and not use_cache
        return SimpleNamespace(logits=value[0, 3])


def test_native_copy_targets_only_the_named_token_and_removes_the_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gate, "output", lambda x: x)
    model = FakeModel()
    src = gate.State("", 7, State(x=10), None)
    after, before = gate.native_call(model, "", 0, 3, src)
    assert before == {"x": 4} and after == {"x": 10}
    assert model.model.layers[0].hook is None
    with pytest.raises(KeyError):
        gate.native_call(model, "", 0, 8, src)
    assert model.model.layers[0].hook is None


def example() -> list[Row]:
    return [dict(case=cid, arm=arm, donor=int(arm) % 12 + 1, layer=0, ref_pos=1, dst=2, same_pos=1,
                 clean_pos=4, corrupt_pos=5, gap=1, same=0.5, clean=0.5, corrupt=0.75,
                 recovery=0.5, specific=0.25, self_error=0) for cid, arm in gate.ordered()]


def test_two_counts_need_nine_even_with_small_gaps() -> None:
    rows = example()
    for r in rows[:3]:
        r.update(gap=0.049, recovery=None, specific=None)
    assert gate.passes(rows)
    rows[4].update(clean=0.75, specific=0)
    assert not gate.passes(rows)
    rows[4]["specific"] = 1
    with pytest.raises(ValueError, match="recovery"):
        gate.passes(rows)
    rows = example()
    rows[-1]["self_error"] = 0.000101
    assert not gate.passes(rows)
    assert not gate.passes(rows[:-1])


def test_questions_use_identical_ending_on_all_cases_and_controls() -> None:
    dialogue.check_rule()
    questions = dialogue.questions()
    assert len(questions) == 96
    original = replies.questions()
    for (cid, arm, condition), text in questions.items():
        if condition == "restate":
            assert text == questions[cid, arm, "plain"] + " " + inputs()["instruction"]
        elif (cid, arm) in original:
            assert original[cid, arm] == text


def test_decode_stops_at_the_first_end_and_preserves_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    tokenizer = SimpleNamespace(decode=lambda ids, **kwargs: 'plain "test"\n')
    key, question = next(iter(dialogue.questions().items()))
    rule = inputs()["rule"]
    answer = dialogue.decode(key, question, [5, 8, 1, 1], 2, [8], tokenizer, rule)
    assert answer["tokens"] == 2 and answer["completion_ids"] == "[5,8]"
    assert answer["score"] == "unclear" and replies.unescape(answer["reply"]) == 'plain "test"\n'
    dialogue.check([answer])
    wrong = deepcopy(answer)
    wrong["score"] = "yes"
    with pytest.raises(ValueError, match="decision"):
        dialogue.check([wrong])
    monkeypatch.setattr(dialogue, "LIMIT", 2)
    capped = dialogue.decode(key, question, [5, 1], 2, [8], tokenizer, rule)
    assert capped["truncated"] == 1 and capped["stopped"] == ""
    dialogue.check([capped])


def test_hosted_request_rejects_missing_controls_repeats_and_unpaid_overhead(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runtime, "ROOT", tmp_path)
    monkeypatch.setattr(runtime, "existing", lambda name: [])
    c = dict(status="exploratory", study="cs221m", stage="it_check", minutes_before=0, timeout=40,
             case_ids=list(gate.CASES))
    assert request.work_items(c)[0]["label"] == "cs-it_check"
    monkeypatch.setenv("GITHUB_REF_NAME", runtime.BRANCH)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    request.authorize(c, datetime.now(timezone.utc))
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(ValueError):
        request.authorize(c, datetime.now(timezone.utc))
    with pytest.raises(ValueError, match="control"):
        request.work_items(dict(c, case_ids=["D15"]))
    with pytest.raises(ValueError, match="D15"):
        request.work_items(dict(c, stage="restate", case_ids=list(dict.fromkeys(k[0] for k in dialogue.questions()))))
    monkeypatch.setattr(runtime, "spent", lambda: 541)
    with pytest.raises(ValueError, match="budget"):
        request.work_items(dict(c, minutes_before=541))
    assert runtime.elapsed("2026-12-17T10:00:00Z", "2026-12-17T10:01:01Z") == 2
