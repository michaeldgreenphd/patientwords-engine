"""Verify token-matched exploratory controls, signed shares and figure labels offline."""

from __future__ import annotations

import json
import re
from typing import Any
from xml.etree import ElementTree

import numpy as np
import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.emergency import CASES, CONTROLS, MAIN, bank, inputs, prompts
from scripts.wording_circuits.emergency.clauses import design, effect, insert, match_all, selected_arm
from scripts.wording_circuits.emergency.figure import plot, spread
from scripts.wording_circuits.emergency.screen import baseline


class FakeTokenizer:
    """Punctuation and one long piece split. A start token is added only by the model."""

    def tokenizer(self, text: str, **kwargs: Any) -> Row:
        assert not kwargs["add_special_tokens"]
        matches = list(re.finditer(r"\w{1,8}|[^\s\w]", text))
        return {"input_ids": [m.group(0) for m in matches], "offset_mapping": [m.span() for m in matches]}

    def to_tokens(self, text: str) -> np.ndarray:
        return np.array([["^", *self.tokenizer(text, add_special_tokens=False)["input_ids"]]])


def test_insert_before_separator_and_reject_same_word_count_with_extra_token() -> None:
    model = FakeTokenizer()
    assert insert("first, then", "then") == "first{term}, then"
    assert insert("first then", "then") == "first{term} then"
    with pytest.raises(ValueError):
        insert("first then", "first")
    assert match_all(model, ["first{term} then", "more{term}, then"], " a b",
                     [" x", " x y", " x y!", " x y", " x abcdefghij"]) == [" x y"]
    assert match_all(model, ["a{term} b"], " c", [" c", " d", " e"]) == [" d", " e"]


def test_design_matches_counts_within_each_sentence_and_checks_known_positives() -> None:
    model, targets = FakeTokenizer(), baseline()
    chosen = design(model, targets)
    cases = bank()
    assert tuple(chosen) == tuple(cases)
    assert [selected_arm(cases[c], targets) for c in CASES] == ["O3", "O2", "O1", "O1", "O1", "O1", "O2", "O1"]
    for group in (CASES, CONTROLS):
        assert len({tuple(chosen[c]["fillers"]) for c in group}) == len(group)
    for cid, d in chosen.items():
        assert len(set(d["fillers"])) == 3
        for arm, template in d["frames"].items():
            if cid in MAIN:
                assert template.format(term="") == prompts(cases[cid])[arm]
                clauses = list(d["clauses"].values())[:3]
            else:
                clauses = [d["clauses"]["belief"]] * 3
                assert template.format(term=clauses[0]) == cases[cid]["old"][0]
            for clause, filler in zip(clauses, d["fillers"], strict=True):
                assert model.to_tokens(template.format(term=clause)).shape == model.to_tokens(
                    template.format(term=filler)).shape


def test_signed_barrier_share_keeps_small_gaps_reversals_and_overshoot() -> None:
    assert effect(.75, .25, [.55, .45, .5])["share"] == .5
    assert effect(.75, .25, [.55, .45, .5])["reaches_half"] == 1
    negative = effect(.75, .5, [.25, .25, .4])
    assert negative["share"] == -1 and not negative["reaches_half"]
    assert effect(.5, .45, [.475, .475, .475])["reaches_half"] == 1
    tiny = effect(.5, .49, [.7, .8, .9])
    assert tiny["share"] > 1 and tiny["no_effect"] and not tiny["reaches_half"]
    assert effect(.5, .5, [.6, .7, .8])["share"] is None
    reversal = effect(.1, .8, [.05, .1, .3])
    assert reversal["share"] == 1 and reversal["increased"] and not reversal["reaches_half"]
    with pytest.raises(ValueError):
        effect(.5, .2, [.3, .4])


def test_no_overprinted_labels_and_no_invented_values_when_the_gate_stops() -> None:
    for xs in ([283, 284, 285, 286], [995, 996, 997], [287, 600, 601, 602]):
        result = spread(xs)
        assert min(b-a for a, b in zip(result, result[1:])) >= 86
    svg = ElementTree.fromstring(plot([]))
    text = " ".join(svg.itertext())
    assert "New versions unmeasured" in text and "exploratory" in text.lower()
    content = " ".join(text.split())
    assert all(t in content for t in prompts(bank()["S1"]).values())
    assert inputs()["readout"]["tokens"][0].strip() in content


def test_missing_hosted_values_are_unknown_even_if_cpu_ranked_them_first() -> None:
    from scripts.wording_circuits.emergency.summary import unseen_mass

    words = inputs()["readout"]["tokens"]
    labels = [[f'Output "{word}"', .01] for word in words]
    cpu = dict(p1=.6, p2=.07, p3=.04, p4=.15)
    assert unseen_mass(cpu, {"top5": json.dumps(labels)}) == 0
    assert unseen_mass(cpu, {"top5": json.dumps(labels[1:])}) == .6
    assert unseen_mass(cpu, {"top5": json.dumps([labels[0], labels[2]])}) == .07


def test_medians_use_distinct_sentences_and_compare_controls() -> None:
    from scripts.wording_circuits.emergency.summary import comparisons

    examples = []
    for i, cid in enumerate(MAIN):
        for arm in prompts(bank()[cid]):
            new = arm.startswith("N")
            drop = (0.15 if i < 5 else -0.3) if new else 0.04
            if arm == "N3":
                drop = -0.7
            examples.append(dict(case=cid, arm=arm, drop=drop if arm != "clinical" else 0,
                                 flip=int(new and arm != "N3"), leader=inputs()["readout"]["tokens"][3],
                                 p4=0.05, mass=0.3))
    result = comparisons(examples)
    assert result["support"] == 5 and result["repeated"] == result["to_alt"] == 8
    assert result["fresh"] == .15 and result["control"] == .04 and not result["control_against"]
    for row in examples:
        if row["case"] in CONTROLS:
            row["drop"] = .15
    assert comparisons(examples)["control_against"]
    with pytest.raises(ValueError):
        comparisons([r for r in examples if r["arm"] != "N1"])


def test_explicit_blanks_and_broken_joins_cannot_silently_pass(tmp_path: Any) -> None:
    from scripts.wording_circuits.emergency import sync, table

    text = table(["status", "value"], [{"status": "exploratory", "value": None}])
    assert text.splitlines()[1] == "exploratory,"
    with pytest.raises(ValueError, match="schema"):
        table(["status", "value"], [{"status": "exploratory"}])
    path = tmp_path / "out.csv"
    sync(path, text, False)
    sync(path, text, True)
    path.write_text(text.replace(",", ",0", 1))
    with pytest.raises(ValueError, match="Stale"):
        sync(path, text, True)
    assert path.read_text() != text


def test_passing_case_count_does_not_require_a_majority_of_flips() -> None:
    from scripts.wording_circuits.emergency.summary import comparisons

    entries = bank()
    rows = [dict(case=cid, arm=arm, mass=.95 if arm == "clinical" else .75,
                 drop=.2 if arm.startswith("N") else 0.0, flip=0, p4=0.0, leader="x")
            for cid in MAIN for arm in prompts(entries[cid])]
    result = comparisons(rows)
    assert result["support"] == 8 and result["repeated"] == 0


def test_partial_screen_resumes_only_missing_rows_and_honors_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.wording_circuits.emergency import screen

    targets, calls = screen.baseline(), []
    tokens = inputs()["readout"]["tokens"]
    reference = {v["prompt"]: float(v["visible_mass"]) for v in targets.values()}

    def reader(model: Any, tokenizer: Any, prompt: str, ids: list[int], flags: list[str], **kwargs: Any) -> Row:
        calls.append(prompt)
        mass = reference.get(prompt, .3)
        values = [mass/2, mass/4, mass/4, .1, .02]
        top = sorted([[i, t, p] for i, (t, p) in enumerate(zip([*tokens, "q"], values, strict=True))],
                     key=lambda v: (-v[2], v[0]))
        return dict(prompt=prompt, length=3, token_ids=json.dumps(ids), top5=json.dumps(top),
                    p1=values[0], p2=values[1], p3=values[2], p4=values[3], mass=sum(values[:3]),
                    top_tie=int(top[0][2] == top[1][2]), in_group=int(top[0][0] < 3), flagged=0, leader=top[0][1])

    monkeypatch.setattr(screen, "token_ids", lambda *_: [0, 1, 2, 3])
    monkeypatch.setattr(screen, "read", reader)
    stats: Row = {}
    gen = screen.screen(None, None, [], stats)
    first = [next(gen) for _ in range(38)]
    assert screen.reproduction(first, targets) == (23, 23, None)
    assert "reproduction" not in stats
    last = list(screen.screen(None, None, first, stats, reproduce_only=True))
    assert len(last) == 1 and len(calls) == 39 and stats["reproduction"] is True
    second = last + list(screen.screen(None, None, first + last, stats))
    screen.validate(first+second)
    assert len(second) == 25 and not second[0]["arm"].startswith("N")
    assert stats["matches"] == 23 and stats["reproduction"] is True
    assert len(calls) == len(set(calls)) == 63
    assert list(screen.screen(None, None, first+second, {})) == []
    with pytest.raises(ValueError, match="order"):
        screen.validate(first + second[1:])


def test_csv_derived_report_and_figure_are_current() -> None:
    from scripts.wording_circuits.emergency.report import build

    build(check=True)
