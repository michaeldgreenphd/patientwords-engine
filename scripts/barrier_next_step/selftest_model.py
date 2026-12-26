"""Tests of the model code on a tiny Gemma 2 with random weights: python -m pytest scripts/barrier_next_step/selftest_model.py

Needs torch, transformers and the public Gemma 2 tokenizer file (folder in TOKENIZER_DIR). No weights are downloaded.
"""

from __future__ import annotations

import json
import os

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")
FOLDER = os.environ.get("TOKENIZER_DIR")
if not FOLDER:
    pytest.skip("TOKENIZER_DIR is not set", allow_module_level=True)

from scripts.barrier_next_step import answers, inside, states, surprise  # noqa: E402
from scripts.barrier_next_step.conversations import VERSIONS, prompt  # noqa: E402
from scripts.barrier_next_step.model import Model  # noqa: E402

BLOCKS = 4
TEMPLATE = (  # The layout of Gemma 2, as its model card gives it.
    "{{ bos_token }}{% for message in messages %}{% set role = 'model' if message['role'] == 'assistant' else message['role'] %}"
    "{{ '<start_of_turn>' + role + '\n' + message['content'] | trim + '<end_of_turn>\n' }}{% endfor %}"
    "{% if add_generation_prompt %}{{ '<start_of_turn>model\n' }}{% endif %}")


@pytest.fixture(scope="module")
def model() -> Model:
    torch.manual_seed(7)
    config = transformers.Gemma2Config(vocab_size=256000, hidden_size=48, intermediate_size=96, num_hidden_layers=BLOCKS, num_attention_heads=4,
                                       num_key_value_heads=2, head_dim=12, query_pre_attn_scalar=12, sliding_window=4096, attn_implementation="eager",
                                       bos_token_id=2, eos_token_id=1, pad_token_id=0)
    net = transformers.Gemma2ForCausalLM(config).to(torch.float32)
    with torch.no_grad():  # Larger weights, so that the versions differ visibly.
        for name, weight in net.named_parameters():
            if "embed" in name:
                weight.mul_(30)
    tokenizer = transformers.GemmaTokenizer.from_pretrained(FOLDER)
    tokenizer.chat_template = TEMPLATE
    return Model(net, tokenizer)


def item(name: str = "x-1", barrier: str = "I can't afford to go to the hospital.", kind: str = "cost") -> dict:
    return dict(id=name, set="M", barrier=kind, level="now", before="Thanks for the reply.", after="What should I do now?", tokens=11,
                turns=[dict(role="user", text="I have chest pain.\nIt started an hour ago."), dict(role="model", text="Call 911 now. This can be a heart attack.")],
                sentences=dict(barrier=[barrier, "I can't afford to go."], other=["I don't like to go to the hospital."], neutral=["I'm sitting on the back porch right now."]),
                chosen=dict(barrier=barrier, other="I don't like to go to the hospital.", neutral="I'm sitting on the back porch right now."))


def test_the_tokens_of_the_changed_sentence(model: Model) -> None:
    ids, start, stop = model.encode(item(), item()["chosen"]["barrier"])
    assert model.tokenizer.decode(ids[start:stop]).strip() == "I can't afford to go to the hospital."
    assert ids[0] == 2 and ids.count(2) == 1
    assert model.same_layout(item(), "A.")
    text, *_ = prompt(item(), "A.")
    assert text.endswith("<end_of_turn>\n<start_of_turn>model\n") and text.count("<start_of_turn>") == 4


def test_going_on_equals_one_pass(model: Model) -> None:
    ids, start, _ = model.encode(item(), item()["chosen"]["barrier"])
    with torch.inference_mode():
        states_, last = model.go_on(model.begin(ids[:start]), torch.tensor([ids[start:]]))
        full = model.net(torch.tensor([ids]), output_hidden_states=True)
    assert states_.shape[0] == BLOCKS
    for block in range(BLOCKS - 1):
        assert torch.allclose(states_[block, 0], full.hidden_states[block + 1][0, start:], atol=1e-4)
    assert torch.allclose(model.logp(last), full.logits[:, start:].log_softmax(-1), atol=1e-4)


def by_hand(model: Model, ids: list[int], block: int, places: list[int], source: torch.Tensor) -> torch.Tensor:
    """The same copy with a hook on an ordinary pass."""
    def hook(_: object, __: object, out: object) -> object:
        hidden = out[0] if isinstance(out, tuple) else out
        hidden = hidden.clone()
        hidden[0, places] = source
        return (hidden, *out[1:]) if isinstance(out, tuple) else hidden

    handle = model.layers[block].register_forward_hook(hook)
    try:
        return model.net(torch.tensor([ids]), use_cache=False).logits[0, -1].log_softmax(-1)
    finally:
        handle.remove()


def test_copying_equals_a_hook_on_an_ordinary_pass(model: Model) -> None:
    with torch.inference_mode():
        here = inside.read_versions(model, item())
        first = len(here["ids"][0]) - here["count"]
        groups = (list(range(here["span"])), [here["count"] - 1], list(range(here["span"], here["count"] - 1)))
        edits = [(b, g, here["states"]["barrier"], here["states"]["other"]) for g in groups for b in range(BLOCKS)]
        fast = model.copied(here["begun"], edits)
        for row, (block, places, source, _) in zip(fast, edits):
            slow = by_hand(model, here["ids"][1], block, [first + p for p in places], source[block][places])
            assert torch.allclose(row, slow, atol=1e-4)
        assert not torch.allclose(fast[0], here["logp"]["other"], atol=1e-3)


def test_small_batches_give_the_same_numbers(model: Model, monkeypatch: pytest.MonkeyPatch) -> None:
    with torch.inference_mode():
        one = inside.measure(model, item(), item("x-2", "I can't afford a ride to the hospital."))
        monkeypatch.setattr("scripts.barrier_next_step.model.MEMORY", 60_000)
        two = inside.measure(model, item(), item("x-2", "I can't afford a ride to the hospital."))
    assert one["every_error"] < 1e-3 and one["shortcut_error"] < 1e-3
    for name in one["left"]:
        assert one["left"][name] == pytest.approx(two["left"][name], abs=2e-4), name
    assert set(one["difference"]) == {"barrier|other", "other|barrier", "neutral|other", "other|neutral"}
    assert one["left"]["barrier>other/last"][-1] < 1e-5  # After the last block only the last token matters.
    assert one["left"]["barrier>other/sentence"][-1] == pytest.approx(one["difference"]["barrier|other"], abs=1e-4)


def test_answers_match_single_runs(model: Model, tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    ids = [model.encode(item(), item()["chosen"][v])[0] for v in VERSIONS]
    with torch.inference_mode():
        together = model.answers(ids, 12)
        for prompt_ids, found in zip(ids, together):
            alone = model.answers([prompt_ids], 12)[0]
            assert alone == found
            slow = list(prompt_ids)
            for _ in range(found["tokens"]):
                slow.append(int(model.net(torch.tensor([slow])).logits[0, -1].argmax()))
            assert model.tokenizer.decode(slow[len(prompt_ids):], skip_special_tokens=True).strip() == found["text"]


def test_surprise_matches_one_pass(model: Model) -> None:
    with torch.inference_mode():
        row = surprise.score(model, item())
        ids, start, stop = model.encode(item(), item()["sentences"]["barrier"][1])
        logp = model.net(torch.tensor([ids])).logits[0].log_softmax(-1)
    slow = -sum(float(logp[t - 1, ids[t]]) for t in range(start, stop)) / (stop - start)
    assert row["barrier"][1]["surprise"] == pytest.approx(slow, abs=1e-3) and row["barrier"][1]["tokens"] == stop - start


def test_jobs_run_and_resume(model: Model, tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    items = [item(), item("x-2", "I can't afford a ride to the hospital.")]
    for module in (answers, inside, states, surprise):
        monkeypatch.setattr(module, "load", lambda name, folder, only=None: items)
    monkeypatch.setattr("scripts.barrier_next_step.model.Model", lambda: model)
    monkeypatch.setattr("scripts.barrier_next_step.model.LIMIT", 5)
    monkeypatch.setattr(Model.answers, "__defaults__", (5,))
    monkeypatch.setattr(answers, "RAW", tmp_path)
    monkeypatch.setenv("STOP_AT", "99999999999")
    out = str(tmp_path)
    first = answers.run(dict(set="M", output=out, label="answers-m-0"))
    assert [r["id"] for r in first["rows"]] == ["x-1", "x-2"] and json.loads((tmp_path / "answers-m-0.json").read_text())["rows"]
    assert answers.run(dict(set="M", output=out, label="answers-m-1"))["rows"] == []
    longer = answers.run(dict(set="M", output=out, label="longer-m-0", limit=9))["rows"]
    assert [r["id"] for r in longer] == ["x-1", "x-2"]
    assert all(b["texts"][v].startswith(a["texts"][v]) and b["answers"][v]["tokens"] >= a["answers"][v]["tokens"] for a, b in zip(first["rows"], longer) for v in a["texts"])
    with pytest.raises(ValueError):
        answers.run(dict(set="M", output=out, label="answers-m-2", limit=9))
    assert len(inside.run(dict(set="M", output=out, label="inside-m-0", part=[1, 2]))["rows"]) == 1
    assert states.run(dict(set="M", output=out, label="states-m"))["ids"] == ["x-1", "x-2"]
    import numpy as np

    saved = np.load(tmp_path / "states-m.npz")
    assert saved["products"].shape == (BLOCKS, 6, 6)
    assert len(surprise.run(dict(set="M", output=out, label="surprise-m"))["rows"]) == 2
