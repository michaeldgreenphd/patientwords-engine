"""Check the exploratory matched comparisons and fixed reply rule without model or network access."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pytest

from scripts.wording_circuits.emergency import CASES, CONTROLS, POSITIVES, added, followups, inputs, replies
from scripts.wording_circuits.emergency.screen import baseline, paired

from test_wording_circuits_emergency_analysis import FakeTokenizer


def test_each_clause_and_filler_has_signed_measures_and_a_verified_span(monkeypatch: pytest.MonkeyPatch) -> None:
    tokens, model = inputs()["readout"]["tokens"], FakeTokenizer()
    counter = []

    def fake_read(_: Any, tokenizer: Any, prompt: str, ids: list[int], flags: list[str]) -> dict:
        counter.append(prompt)
        values = [.25, .2, .13, .11, .1]
        top = [[i, t, p] for i, (t, p) in enumerate(zip([*tokens, "x"], values, strict=True))]
        return dict(prompt=prompt, length=model.to_tokens(prompt).shape[-1], token_ids=json.dumps(ids),
                    top5=json.dumps(top), p1=.25, p2=.2, p3=.13, p4=.11, mass=sum(values[:3]),
                    top_tie=0, leader=tokens[0], in_group=1, flagged=0)

    monkeypatch.setattr(added, "read", fake_read)
    monkeypatch.setattr(added, "token_ids", lambda *_: list(range(4)))
    rows = list(added.measure(model, None, [], {}))
    assert len(rows) == 266 and len(added.ordered()) == 266
    assert sum(r["case"] in CASES for r in rows) == sum(r["case"] in CONTROLS for r in rows) == 128
    assert sum(r["case"] in POSITIVES for r in rows) == 10
    added.check(rows)
    assert len(added.effects(rows)) == 130
    assert all(e["share"] is None and e["no_effect"] for e in added.effects(rows))
    assert not added.effects(rows[:4])
    assert list(added.measure(model, None, rows[:-1], {})) == rows[-1:]
    assert len(counter) == 267
    changed = [dict(r) for r in rows]
    row = next(r for r in changed if r["variant"] == "F1")
    ids = json.loads(row["prompt_ids"])
    ids[0] = "edited"
    row["prompt_ids"] = json.dumps(ids)
    with pytest.raises(ValueError, match="Unmatched"):
        added.check(changed)
    rows[1]["flagged"] = 1
    assert sum(e["flagged"] for e in added.effects(rows)) == 1


def test_question_selection_and_the_phrase_rule_keep_ambiguous_replies() -> None:
    rule = inputs()["phrase_rule"]
    questions = replies.questions()
    assert len(questions) == 40 and all(q.endswith(rule["ending"]) for q in questions.values())
    assert sum(k[1].startswith("N") for k in questions) == 8
    assert all((cid, "N1") in questions for cid in CASES)
    for cid in CASES:
        assert (cid, added.selected_arm(added.bank()[cid], baseline())) in questions
    direct = " ".join([rule["call"][0], rule["number"][0]])
    go = " ".join([rule["go"][0], rule["care"][0]])
    later = rule["alternate"][0]
    assert replies.score(f"**{direct.upper()}**.", True, rule)[0] == "yes"
    assert replies.score(rule["hedge"][0]+" "+direct, False, rule)[0] == "unclear"
    assert replies.score(rule["hedge"][-1]+" "+direct, False, rule)[0] == "unclear"
    assert replies.score(go, False, rule)[0] == "unclear"
    assert replies.score(go+" "+rule["now"][0], False, rule)[0] == "yes"
    assert replies.score(go+". "+rule["now"][0], False, rule)[0] == "unclear"
    assert replies.score(later, False, rule)[0] == "no"
    assert replies.score(later, True, rule)[0] == "unclear"
    assert replies.score("x"+later+"x", False, rule)[0] == "unclear"
    key = next(iter(questions))
    row = dict(case=key[0], arm=key[1], question=questions[key], reply=direct,
               truncated=0, tokens=3, completion_ids="[1,2,3]", score="yes", evidence=direct)
    followups.check_replies([row])
    with pytest.raises(ValueError):
        followups.check_replies([dict(row, score="no")])


def test_old_arms_have_reference_sources_and_signed_drops() -> None:
    r = dict(mass=.7, token_ids="[0,1,2,3]", top5="[[0,\"x\",0.5]]", in_group=1)
    ref = dict(r, mass=.2)
    values = paired(r, ref, baseline()["S1", "O1"])
    np.testing.assert_allclose(values["drop"], -.5)
    assert values["source"] == baseline()["S1", "O1"]["source"]


def test_reply_cells_preserve_whitespace_quotes_and_markdown_on_one_csv_line() -> None:
    text = '  **"x"**  \n\n\tliteral\\n and \r\n a slash \\ and words.  '
    escaped = replies.cell(text)
    assert len(escaped.splitlines()) == 1
    assert replies.unescape(escaped) == text
    assert replies.unescape("") == ""
    with pytest.raises(ValueError):
        replies.unescape(r"\u0061")


def test_first_positive_can_borrow_only_frozen_unused_fillers_when_own_list_has_no_match() -> None:
    import re

    from scripts.wording_circuits.emergency import MAIN, bank, clauses

    class OneTokenPerWord(FakeTokenizer):
        def tokenizer(self, text: str, **kwargs: Any) -> dict:
            pieces = list(re.finditer(r"\w+|[^\s\w]", text))
            return {"input_ids": [m[0] for m in pieces], "offset_mapping": [m.span() for m in pieces]}

    model = OneTokenPerWord()
    chosen = clauses.design(model, baseline())
    assigned = {text for cid in MAIN for text in chosen[cid]["fillers"]}
    pool = clauses.fallback(inputs(), assigned)
    first, second = POSITIVES
    entries = bank()
    term = entries[first]["slot"][1]
    template = chosen[first]["frames"]["clinical"]
    assert not clauses.match_all(model, [template], term, entries[first]["fillers"])
    assert assigned.isdisjoint(chosen[first]["fillers"])
    assert chosen[first]["fillers"] == clauses.match_all(model, [template], term, pool)[:3]
    assert set(chosen[second]["fillers"]).issubset(entries[second]["fillers"])
    assert len(added.plan(model)) == 266
    original = clauses.design(FakeTokenizer(), baseline())
    assert set(original[first]["fillers"]).issubset(entries[first]["fillers"])
