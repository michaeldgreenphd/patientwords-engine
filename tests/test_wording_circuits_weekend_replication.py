"""The exploratory second-model job must keep the items and use its own chat boundaries."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from scripts.logits_eval import resolve_pinned_model
from scripts.wording_circuits.weekend import audit, design, generate, replicate, validate


def test_the_extra_guard_and_manifest_cover_only_the_unchanged_greedy_items() -> None:
    h = audit.History(used=900, reference=dict(label="first", run="1"))
    cfg = h.request("e")
    assert cfg["timeout"] == 250 and list(cfg["estimates"].values()) == [114]
    assert cfg["reference"] is None
    assert resolve_pinned_model(cfg["model"]) == ("Qwen/Qwen3-4B", "1cfa9a7208912126459214e8b04321603b3df60c")
    h.used += 1
    with pytest.raises(ValueError, match="300"):
        h.request("e")
    (batches,) = design.manifest("e").values()
    assert all(not b.sample and not b.seed and not b.strength for b in batches)
    greedy = [b for group in design.manifest("d").values() for b in group if b.sample == 0]
    assert batches == greedy and sum(len(b.items) for b in batches) == 224


def test_the_turn_and_end_token_can_differ_even_when_padding_is_also_an_end() -> None:
    model = SimpleNamespace(generation_config=SimpleNamespace(eos_token_id=[8, 9]))
    tok = SimpleNamespace(eos_token_id=8, pad_token_id=9, unk_token_id=None,
                          convert_tokens_to_ids=lambda _: 8, decode=lambda *args, **kwargs: "text")
    stats = dict(stage="e")
    endings = replicate.endings(model, tok, stats)
    assert endings == [8, 9]
    for ids in ([7, 8, 9], [7, 9, 9]):
        raw = generate.bounded(list(ids), endings, tok)
        assert raw["tokens"] == 2
        validate.reply({k: str(v) for k, v in raw.items()} | {"stop": "turn"}, stats)
    with pytest.raises(ValueError):
        generate.bounded([7, 8, 6], endings, tok)


def test_the_same_question_uses_the_checked_in_chat_template_with_thinking_off() -> None:
    def template(messages: list[dict], **kwargs: bool) -> str:
        assert not kwargs["enable_thinking"]
        return "<start>" + messages[0]["content"] + "<end>"

    tok = replicate.Chat(SimpleNamespace(apply_chat_template=template))
    assert tok.apply_chat_template([dict(role="user", content="word")]) == "<start>word<end>"
