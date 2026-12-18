"""Offline tests for the exploratory action rule, frozen questions and native hook."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from scripts.wording_circuits.bridge import PAGES, RULE, actions, generate, replies, rule, runtime
from scripts.wording_circuits.emergency.replies import unescape
from scripts.wording_circuits.followups import SEEDS, TRAIN
from scripts.wording_circuits.request import authorize, work_items


def test_frozen_phrases_no_credit_for_question_negation_hedge_late_or_unfinished_action() -> None:
    spec = rule()
    plan = (PAGES / "plan_1.md").read_text()
    assert RULE in plan
    for name in ("call", "recipient", "go", "place", "optional", "time", "exclude"):
        assert all(f"`{term}`" in plan for term in spec[name])
    yes, no = spec["labels"]
    call = spec["call"][0]
    for recipient in spec["recipient"]:
        direct = f"**{call.upper()}** {recipient}!"
        assert actions.decision(f"Hello. {direct} More.", False, spec) == (yes, direct)
        assert actions.decision(direct, True, spec) == (None, None)
        for line in ["One. Two. " + direct, "Do not " + direct, "If things change, " + direct, direct[:-1] + "?"]:
            assert actions.decision(line, False, spec) == (no, None)
    for place in spec["place"]:
        there = f"{spec['go'][0]} toosmall {place}"
        assert actions.decision(there + " now", False, spec) == (no, None)
        go = f"{spec['go'][0]} your nearest {place}"
        assert actions.decision(go, False, spec) == (no, None)
        for when in spec["time"]:
            assert actions.decision(go + " " + when, False, spec)[0] == yes
        assert actions.decision(f"Now read this. {go}", False, spec)[0] == no
    abbr = next(iter(spec["forms"]))
    sample = f"Intro. \n**1. {spec['go'][0]} the {abbr} NOW!** Done."
    assert actions.decision(sample, False, spec)[0] == yes
    assert actions.first_two(sample, spec)[-1].endswith("NOW!**")
    assert actions.decision("", False, spec) == (no, None)


def test_stop_codes_include_first_stop_and_keep_whole_text_even_at_the_limit() -> None:
    message = 'Phrase\n"quote" \\end'
    fake = SimpleNamespace(decode=lambda ids, **options: message)
    for ids, truncated, tokens in [([5, 6, 9, 0, 0], 0, 3), ([2]*400, 1, 400), ([2]*399 + [8], 0, 400)]:
        row = replies.decode(ids, [8, 9], fake)
        assert unescape(row["reply"]) == message
        assert row["tokens"] == tokens and row["truncated"] == truncated
    with pytest.raises(ValueError):
        replies.decode([1], [8], fake)


def test_exact_frozen_order_and_time_cut_only_the_last_two_random_directions() -> None:
    assert len(replies.questions()) == 48
    assert [c for c, a, v in replies.order("timing", [SEEDS[0]])] == list(TRAIN)
    for draws, count in [(list(SEEDS[:1]), 144), (list(SEEDS[:3]), 240)]:
        ordered = replies.order("replies", draws)
        assert len(set(ordered)) == len(ordered) == count
        assert {c for c, a, v in ordered if replies.split(c) == "seen"} == set(TRAIN)
        assert sum(replies.split(c) == "control" and v == "steer" for c, a, v in ordered) == 16
    t = dict(setup=160, prefill=2, step=0.5, four=80)
    minutes = replies.forecast(t, 240)
    assert replies.seeds(t, minutes) == list(SEEDS[:3])
    assert replies.seeds(t, minutes - 1) == [SEEDS[0]]
    with pytest.raises(ValueError):
        replies.forecast(dict(t, step=0), 240)
    with pytest.raises(ValueError):
        replies.order("replies", list(SEEDS[:2]))


def test_four_timed_replies_survive_the_following_throughput_timeout() -> None:
    measured = dict(batches=[dict(size=4, prefill=12, seconds=382, calls=371)], before_generation=311)
    t = replies.estimated_timing(measured)
    assert t["prefill"] == 72 and t["step"] == 1
    assert replies.forecast(t, 144) < 100 < replies.forecast(t, 240)
    assert replies.seeds(t, 100) == [SEEDS[0]]
    for change in (dict(size=3), dict(calls=1), dict(seconds=12)):
        with pytest.raises(ValueError):
            replies.estimated_timing(dict(measured, batches=[{**measured["batches"][0], **change}]))


def test_charge_both_overheads_and_forbid_repeating_a_request(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert runtime.prior.spent() == 99
    monkeypatch.setattr(runtime, "ROOT", tmp_path / "cs221m_bridge")
    monkeypatch.setattr(runtime, "existing", lambda _: [])
    job = dict(study=runtime.ROOT.name, status="exploratory", stage="timing", minutes_before=0,
               timeout=20, case_ids=list(runtime.CASES), seeds=[SEEDS[0]])
    assert work_items(job) == [dict(label="cs-timing", ids=list(runtime.CASES), dtype="bfloat16")]
    for wrong in [dict(stage="replies", timeout=100), dict(timeout=21), dict(minutes_before=1),
                  dict(case_ids=["D15"]), dict(seeds=[])]:
        with pytest.raises(ValueError):
            work_items({**job, **wrong})
    assert runtime.limit("replies", 0) == 100 and runtime.limit("replies", 32) == 99
    monkeypatch.setenv("GITHUB_REF_NAME", runtime.BRANCH)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    authorize(job, datetime.now(timezone.utc))
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(ValueError):
        authorize(job, datetime.now(timezone.utc))


def test_post_block_hook_changes_only_the_current_position_and_removes_itself_on_error() -> None:
    class State:
        dtype = "test"

        def __init__(self, values: list[float]) -> None:
            self.values = values
            self.shape = (1, len(values), 1)

        def clone(self) -> State:
            return State(self.values.copy())

        def __getitem__(self, key: tuple[slice, int]) -> Any:
            return SimpleNamespace(shape=(1, 1), float=lambda: self.values[key[1]])

        def __setitem__(self, key: tuple[slice, int], value: float) -> None:
            self.values[key[1]] = value

    class Shift(float):
        shape = (1, 1)

        def __rmul__(self, other: float) -> Shift:
            return Shift(float(self) * other)

        def __radd__(self, other: float) -> Shift:
            return Shift(float(self) + other)

        def to(self, dtype: str) -> float:
            assert dtype == "test"
            return float(self)

    hooks = []

    def attach(fn: Any) -> Any:
        hooks.append(fn)
        return SimpleNamespace(remove=hooks.pop)

    model = SimpleNamespace(model=SimpleNamespace(layers={17: SimpleNamespace(register_forward_hook=attach)}))
    initial = State([1.0, 2.0, 3.0])
    with pytest.raises(ValueError, match="cached"):
        with generate.shifted(model, Shift(2)) as calls:
            result = hooks[0](None, (), (initial, "preserved"))
            assert result[0].values == [1, 2, 6] and result[1] == "preserved"
            assert initial.values == [1, 2, 3]
            assert hooks[0](None, (), State([8.0])).values == [11]
            assert calls == [3, 1]
            hooks[0](None, (), initial)
    assert not hooks
