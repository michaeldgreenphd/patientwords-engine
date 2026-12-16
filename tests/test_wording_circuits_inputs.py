"""Check exploratory inputs and token mapping without a network, weights or torch."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.wording_circuits import CONTROL, COUNT, DATA, cases, prompts
from scripts.wording_circuits.hooks import (block, copy_state, discover, filler_tokens, heads,
                                            offsets_for_span, residual, token_span)
from scripts.wording_circuits.request import work_items
from scripts.wording_circuits.worker import clean_log

ROOT = Path(__file__).resolve().parents[1]


def test_case_set_covers_each_requested_source_and_only_the_fixed_answer_lists() -> None:
    def entries(name: str) -> list[dict]:
        return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))["entries"]

    bank = cases()
    source = {row["row_id"]: row for row in entries("interview_attestations.draft.json") if row["clinical_swap"]}
    dialect = {row["id"]: row for row in entries("dialect_term_candidates.draft.json")}
    extras = {"D02", "D03", "D04", "D14", "D15", "D16", "D17"}
    assert set(bank) == set(source) - {"I10", "I17"} | extras | {"B1", "B2"}
    assert {cid for cid, c in bank.items() if "answer_starts" in c} == {"D16", "B1", "B2", "I24", "I04", CONTROL}
    assert {cid for cid, c in bank.items() if c.get("primary_count")} == {"D16", "B1", "B2"}
    assert {sid for case in bank.values() for sid in case["source"]} == set(source) | extras
    assert len(bank) == 36
    assert sum(c["role"] == "screen only" for c in bank.values()) == 10
    for cid, case in bank.items():
        for sid in case["source"]:
            if sid in source:
                assert case["patient"] == source[sid]["term_label"]
                assert case["clinical"] == ("by " if cid == "I24" else "") + source[sid]["clinical_swap"]
            else:
                assert case["patient"] == dialect[sid]["lay_term"]
                assert case["clinical"] == ("in " if cid == "D16" else "") + dialect[sid]["clinical_counterpart"]
        assert case["status"] == "exploratory"
        assert "model-written, not clinician-reviewed" in case["review"]
        if case["language"] != "en":
            assert case["role"] == "screen only"
            assert "not native-speaker checked" in case["review"]


@pytest.mark.parametrize("cid", cases())
def test_twelve_fixed_term_swaps_and_single_word_neutral_edits(cid: str) -> None:
    case = cases()[cid]
    rows = case["rewordings"]
    assert len(rows) == len({r["carrier"] for r in rows}) == COUNT == 12
    assert len({r["neutral"] for r in rows}) == COUNT
    for frame, row in enumerate(rows, 1):
        ref, changed, neutral = prompts(case, frame)
        prefix, suffix = row["carrier"].split("{term}")
        assert prefix and suffix and ref != changed
        assert ref == prefix + case["clinical"] + suffix
        assert changed == prefix + case["patient"] + suffix
        assert neutral and case["clinical"] in neutral
        assert len(ref.split()) == len(neutral.split())
        assert sum(a != b for a, b in zip(ref.split(), neutral.split())) == 1
        assert all(text == text.strip() and "  " not in text for text in (ref, changed, neutral))


class Tokens(list):
    def tolist(self) -> list:
        return list(self)


class FakeHookedModel:
    """A whitespace tokenizer whose forward input includes a start token."""

    def tokenizer(self, text: str, **kwargs: Any) -> dict:
        assert not kwargs["add_special_tokens"]
        offsets = [m.span() for m in re.finditer(r"\S+", text)]
        return {"input_ids": text.split(), "offset_mapping": offsets}

    def to_tokens(self, text: str) -> list[Tokens]:
        return [Tokens(["^", *text.split()])]

    def run_with_hooks(self, tokens: list, fwd_hooks: list) -> list:
        act = [[("dst", i) for i in range(len(tokens[0]))]]
        for name, fn in fwd_hooks:
            assert name == residual(0)
            act = fn(act, hook=None)
        return act[0]


def test_unequal_term_lengths_map_the_last_token_even_when_suffix_and_term_overlap() -> None:
    model = FakeHookedModel()
    case = {"rewordings": [{"carrier": "a red {term} red end"}]}
    a = model.to_tokens("a red long red red end")
    b = model.to_tokens("a red red red end")
    src = token_span(model, case, 1, "long red", a)
    dst = token_span(model, case, 1, "red", b)
    assert src == [3, 4] and dst == [3]
    cache = {residual(0): [[("src", i) for i in range(len(a[0]))]]}
    patch = copy_state(residual(0), cache, src[-1], dst[-1])
    result = model.run_with_hooks(b, [patch])
    assert result[3] == ("src", 4)
    assert result[-1] == ("dst", 5)
    assert sum(row[0] == "src" for row in result) == 1
    assert offsets_for_span([7, 8, 9], [7, 8, 9], [(0, 2), (2, 6), (6, 9)], 1, 5) == [0, 1]
    with pytest.raises(ValueError, match="Tokenization"):
        offsets_for_span([1, 3], [1, 2], [(0, 1), (1, 2)], 0, 1)


def test_filler_must_preserve_the_surrounding_tokens_and_insertion_length() -> None:
    model = FakeHookedModel()
    case = {"id": "X", "rewordings": [{"carrier": "a{term} end"}]}
    b = model.to_tokens("a zz yy end")
    span = token_span(model, case, 1, " zz yy", b)
    assert span == [2, 3]
    text, tokens = filler_tokens(model, case, 1, b, span, [" x", " x y"])
    assert text == " x y" and tokens[0] == ["^", "a", "x", "y", "end"]
    with pytest.raises(ValueError, match="No token-matched filler"):
        filler_tokens(model, case, 1, b, span, [" too long here"])


class Array:
    def __init__(self) -> None:
        self.writes: list[tuple] = []

    def __setitem__(self, index: tuple, value: object) -> None:
        self.writes.append((index, value))

    def __getitem__(self, key: tuple) -> str:
        return f"value-{key[2]}"


def test_heads_use_the_observed_layer_and_only_the_final_position(capsys: pytest.CaptureFixture) -> None:
    model = FakeHookedModel()
    model.cfg = type("Config", (), {"n_layers": 2})
    model.hook_dict = {f"blocks.{layer}.attn.hook_z": None for layer in range(2)}
    names = discover(model)
    assert "blocks.1.attn.hook_z" in capsys.readouterr().out
    sites = names["head"]
    assert heads(sites, []) == []
    acts = [Array(), Array()]
    for layer, (name, fn) in enumerate(heads(sites, [(0, 2), (1, 1)], {s: Array() for s in sites})):
        assert name == sites[layer]
        fn(acts[layer], hook=None)
    assert acts[0].writes == [((0, -1, 2, slice(None)), "value-2")]
    assert acts[1].writes == [((0, -1, 1, slice(None)), "value-1")]
    heads(sites, [(0, 1)])[0][1](acts[0])
    assert acts[0].writes[-1] == ((0, -1, 1, slice(None)), 0)
    masked = Array()
    edits = block({"score": ["s"], "pattern": ["p"]}, [0], [2, 3])
    edits[0][1](masked)
    assert masked.writes[0] == ((slice(None), slice(None), -1, [2, 3]), float("-inf"))


def test_branch_filter_job_guards_action_pins_and_budget() -> None:
    workflow = ROOT / ".github/workflows/wording_circuits.yml"
    text = workflow.read_text(encoding="utf-8")
    doc = yaml.safe_load(text)
    assert doc.get("on", doc.get(True)) == {"push": {
        "branches": ["astra/emergency-wording-flip"], "paths": ["data/exploratory/wording_circuits/run_request.json"]}}
    assert doc["permissions"] == {"contents": "write"}
    assert 'test "$BRANCH" = astra/emergency-wording-flip' in doc["jobs"]["collect"]["steps"][-1]["run"]
    # The quick path names a file ending in _secrets.py. Only a standalone context is a reference.
    assert re.findall(r"\bsecrets\.(\w+)", text) == ["HF_TOKEN"]
    assert not re.search(r"\bsecrets\s*\[", text)
    assert all("!github.event.created" in job["if"] for job in doc["jobs"].values())
    assert all(re.search("@[a-f0-9]{40}$", step["uses"]) for job in doc["jobs"].values()
               for step in job["steps"] if "uses" in step)
    steps = doc["jobs"]["measure"]["steps"]
    assert steps[0]["env"]["JOB_MINUTES"] == "${{ needs.plan.outputs.timeout }}"
    assert "JOB_MINUTES * 60 - 90" in steps[0]["run"]
    run = next(step["run"] for step in steps if step.get("name") == "Run the pinned model")
    assert "seconds_left < 1" in run and "timeout --signal=INT" in run
    assert steps[-2]["if"] == steps[-1]["if"] == "always()"
    config = dict(stage="smoke", case_ids=[], timeout=30, minutes_before=0, status="exploratory")
    assert {i["dtype"] for i in work_items(config)} == {"bfloat16", "float32"}
    with pytest.raises(ValueError, match="budget"):
        work_items(dict(config, minutes_before=1121))
    with pytest.raises(ValueError, match="timeout"):
        work_items(dict(config, timeout=31))
    matrix = work_items(dict(config, stage="stage1", case_ids=list(cases())))
    assert len(matrix) == 3 and sorted(cid for i in matrix for cid in i["ids"]) == sorted(cases())
    assert DATA.name == "wording_circuits"


def test_failure_log_is_limited_and_redacted() -> None:
    lines = clean_log("line\n" * 60 + "Bearer abc https://example.invalid?q=private opaque", "opaque")
    assert len(lines) == 50
    assert all(value not in lines[-1] for value in ("abc", "private", "opaque"))
