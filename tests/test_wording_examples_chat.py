"""Checks of the reply loop on a small random network. No model file is read."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from scripts.wording_examples.chat import Chat, pick  # noqa: E402


@pytest.fixture(scope="module")
def chat():
    torch.manual_seed(1)
    config = transformers.Gemma2Config(vocab_size=40, hidden_size=32, intermediate_size=48, num_hidden_layers=2,
                                       num_attention_heads=2, num_key_value_heads=1, head_dim=16, query_pre_attn_scalar=16)
    made = Chat.__new__(Chat)
    made.name, made.precision, made.torch = "gemma-tiny", "float32", torch
    made.net = transformers.Gemma2ForCausalLM(config).eval()
    made.layers, made.endings = made.net.model.layers, {39}

    class Decoder:
        def decode(self, ids, skip_special_tokens=True):
            return " ".join(str(i) for i in ids)

    made.tokenizer = Decoder()
    return made


def test_greedy_row_matches_a_loop_without_cache(chat):
    ids = torch.tensor([[1, 5, 6, 7]])
    rows = chat.decode(ids, [None, 3], limit=8)
    current = ids
    expected = []
    with torch.inference_mode():
        for _ in range(8):
            token = chat.net(input_ids=current, use_cache=False).logits[0, -1].argmax()
            expected.append(int(token))
            if int(token) in chat.endings:
                break
            current = torch.cat([current, token[None, None]], dim=1)
    assert rows[0]["text"] == " ".join(map(str, expected))
    assert rows[1] == chat.decode(ids, [None, 3], limit=8)[1], "A seed must repeat its reply"
    assert rows[1] == chat.decode(ids, [3], limit=8)[0], "A row must not depend on the other rows"


def test_zero_edit_changes_nothing_and_an_edit_reaches_later_tokens(chat):
    ids = torch.tensor([[1, 5, 6, 7]])
    plain = chat.decode(ids, [None], limit=6)
    assert plain == chat.decode(ids, [None], limit=6, reading={1: lambda s: s + 0}, writing={1: lambda s: s + 0})
    push = torch.randn(32, generator=torch.Generator().manual_seed(0)) * 50
    assert plain != chat.decode(ids, [None], limit=6, reading={1: lambda s: s + push}, writing={1: lambda s: s + push})


def test_top_p_keeps_the_smallest_set_that_reaches_the_limit():
    logits = torch.log(torch.tensor([[0.6, 0.3, 0.1]]))
    drawn = {int(pick(logits, [torch.Generator().manual_seed(s)], temperature=1.0, top_p=0.7)[0]) for s in range(60)}
    assert drawn == {0, 1}
    assert int(pick(logits, [None])[0]) == 0
