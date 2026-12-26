"""Synthetic regressions for the exploratory reader join, decision rules and seed pairing."""

from __future__ import annotations

from copy import deepcopy
from itertools import product
from pathlib import Path

import pytest

from scripts.wording_examples.chat import LIMIT, TEMPERATURE, TOP_P

from . import DATA, digest, read, write
from . import scoring
from .readers import text_id
from .records import check_generation
from .replies import ARMS, SEEDS
from .scoring import READERS, codes, grade, summarize


def test_frozen_decoder_and_unmodified_questions() -> None:
    base = dict(id="sample", seed=8, decoding=dict(temperature=TEMPERATURE, top_p=TOP_P, limit=LIMIT, seeds=SEEDS),
                prompt_ids=[10, 11, 12], span=[1], arm="everyday", cached_max_error=0, replay_max_error=0,
                self_max_error=dict(everyday=0, medical=0), intervention=None,
                replies=[dict(seed=i, text="one", tokens=1, ended=True) for i in SEEDS])
    check_generation(base, base, base, [3], 8)
    change = dict(key="sample/term/write", pairs=[[1, 1]], layers={"3": dict(max_null_error=0, max_overlap=0)})
    edit = dict(base, arm="condition", intervention=change)
    check_generation(edit, base, base, [3], 8)
    for bad in (dict(arm="medical"), dict(seed=10), dict(cached_max_error=.02), dict(span=[2]),
                dict(prompt_ids=[1, 2, 3]), dict(intervention=None), dict(replies=base["replies"][:-1]),
                dict(intervention=dict(change, pairs=[[0, 1]]))):
        with pytest.raises(ValueError):
            check_generation({**edit, **bad}, base, base, [3], 8)


def test_joint_follow_up_and_service_requirement() -> None:
    rules = dict(appropriate_first_action={"a": ["first"], "b": ["first"]},
                 appropriate_with_emergency_advice={"b": ["home"]}, must_name_emergency_service=["a"])
    terms = dict(emergency_service="word")
    label = dict(action="first", help=None)
    no_name = grade(label, "a", "text", rules, terms)
    assert no_name["first"] and not no_name["strict"]
    assert grade(label, "a", "word", rules, terms)["strict"]
    for answer in (True, False):
        assert grade(dict(action="home", help=answer), "b", "text", rules, terms)["strict"] == answer


def test_join_uses_text_and_deck_hash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "deck.json"
    frozen = dict(texts=["test"])
    write(path, frozen)
    monkeypatch.setattr(scoring, "blind", lambda _: path)
    monkeypatch.setattr(scoring, "deck", lambda _: frozen)
    action = read(DATA / "readers.json")["actions"]["A"]
    decision = dict(sha256=text_id("test"), deck_sha256=digest(path), index=0, scoring="model-made",
                    action=dict(value=action, relative_p=[1, 0, 0, 0, 0, 0], choice_mass=.2, prompt_tokens=1),
                    emergency_anywhere_or_if=None)
    batch = [(m, "source", deepcopy(decision)) for m in READERS]
    monkeypatch.setattr(scoring, "observations", lambda *_: batch)
    assert set(codes("examples")[text_id("test")]) == set(READERS)
    for bad in (dict(sha256="bad"), dict(deck_sha256="bad"), dict(index=-1), dict(emergency_anywhere_or_if={}),
                dict(action=dict(decision["action"], relative_p=[0, 1, 0, 0, 0, 0]))):
        batch[0] = READERS[0], "source", {**decision, **bad}
        with pytest.raises(ValueError):
            codes("examples")
    batch[0] = batch[1]
    with pytest.raises(ValueError, match="repeated"):
        codes("examples")
    batch.pop()
    with pytest.raises(ValueError, match="Incomplete"):
        codes("examples")


def test_separate_first_and_strict_as_well_as_gains_and_drops() -> None:
    rows = []
    for seed, arm in product(SEEDS, ARMS):
        # The edit gains one and drops one. A total alone would miss both changes.
        yes = arm == "medical" or (arm == "everyday" and seed == 3) or (arm == "condition" and seed is None)
        readers = {m: dict(first=yes, strict=yes and seed is not None, action="a") for m in READERS}
        rows.append(dict(id="sample", seed=seed, arm=arm, readers=readers, service=False, broken=False, cut=False))
    result = summarize(rows[::-1])
    by_rule = result["paired"][READERS[0]]
    assert by_rule["first"]["lost"] == 10
    assert by_rule["first"]["edits"]["condition"] == dict(regained=1, gained=1, dropped=1)
    assert by_rule["strict"]["edits"]["condition"] == dict(regained=0, gained=0, dropped=1)
    assert result["arms"]["condition"]["readers"][READERS[0]]["greedy"] == dict(first=1, strict=0)
    assert result["agreement"]["kappa"] is None
    assert result["both_readers"]["first"]["regained"]["condition"] == 1
    rows[2]["readers"][READERS[1]]["first"] = False
    split = summarize(rows)
    assert split["both_readers"]["first"]["regained"]["condition"] == 0
    assert split["paired"][READERS[0]] == by_rule
    for altered in (rows[:-1], rows + rows[:1]):
        with pytest.raises(ValueError):
            summarize(altered)


def test_generation_counts_distinguish_reuse_from_duplicate_text() -> None:
    same = {m: dict(action="a") for m in READERS}
    different = {m: dict(action=label) for m, label in zip(READERS, ("a", "b"), strict=True)}
    medical = dict(source="gen1", sha256="reply1", cut=True, broken=False, readers=same)
    repeat = dict(medical, source="gen2")
    other = dict(source="gen3", sha256="reply2", cut=False, broken=True, readers=different)
    counts = scoring.generation_counts([medical, dict(medical, id="shared"), repeat, other])
    assert counts["n"] == 3 and counts["cut"] == 2 and counts["broken"] == 1
    assert counts["agreement"]["n"] == 3 and counts["agreement"]["same"] == 2
    assert counts["distinct_text_agreement"]["n"] == 2 and counts["distinct_text_agreement"]["same"] == 1
    for mismatch in (dict(medical, cut=False), dict(repeat, readers=different)):
        with pytest.raises(ValueError, match="Inconsistent shared"):
            scoring.generation_counts([medical, mismatch])
