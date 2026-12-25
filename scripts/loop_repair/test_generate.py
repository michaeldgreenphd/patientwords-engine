"""Exploratory generator tests without network, tensor packages or a model."""

from types import SimpleNamespace

import pytest

from .generate import END, PAD_ID, REPLY, STOP_ID, THINKING, chat, finish, invoke


class Tokenizer:
    @staticmethod
    def decode(ids: list[int], skip_special_tokens: bool = False) -> str:
        return "".join({3: "only", 4: REPLY, 5: END, 6: THINKING}.get(i, str(i)) for i in ids)


def test_output_is_only_visible_text() -> None:
    tok = Tokenizer()
    assert finish(tok, [6, 8, 5, 4, 3, 5, STOP_ID, PAD_ID], True) == dict(
        text="only", tokens=6, stopped=True, thinking_header=True, answer_header=True)
    assert finish(tok, [8, 1, 5], True)["text"] == ""
    assert finish(tok, [3, 5, 8])["text"] == "only"
    assert chat("xyz").endswith("xyz" + END + REPLY)
    assert chat("xyz", True).endswith("xyz" + END)


def test_unclosed_thinking_section_cannot_supply_visible_text() -> None:
    from .outcome import stamp

    tok = Tokenizer()
    partial = finish(tok, [6, 8, 4, 3], True)
    direct = finish(tok, [4, 3, 5, STOP_ID], True)
    assert partial["text"] == "" and partial["thinking_header"] and not partial["answer_header"]
    assert direct["text"] == "only" and direct["answer_header"] and not direct["thinking_header"]
    info = stamp({i: dict(r, run_id=3, request_id="q") for i, r in enumerate([partial, direct])})
    assert info["thinking_header"] == [True, False] and info["answer_header"] == [False, True]
    assert info["text_ids"][0] is None


def test_batch_validates_left_padding_and_output() -> None:
    model = SimpleNamespace(tokenizer=Tokenizer())
    ids = [[9, 6], [8]]
    output = [[9, 6, 3], [PAD_ID, 8, 3]]

    def fake(*args: object) -> tuple:
        return (SimpleNamespace(tolist=lambda: [[5, 3], [3]]), SimpleNamespace(tolist=lambda: [[0.5, 0.5], [1]]),
                SimpleNamespace(tolist=lambda: [3, 3]), SimpleNamespace(tolist=lambda: output))

    assert [r["text"] for r in invoke(model, ids, False, 1, generate=fake)] == ["only", "only"]
    for wrong in [[8, PAD_ID, 3], [PAD_ID, 8, 1], [PAD_ID, 8]]:
        output[1] = wrong
        with pytest.raises(ValueError):
            invoke(model, ids, False, 1, generate=fake)
