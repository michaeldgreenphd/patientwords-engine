"""Tests of the outside text encoders, on tiny models with random weights."""

from __future__ import annotations

from typing import Any

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from .analysis import CLAIMS, pooled, supported, vectors  # noqa: E402
from .inside import WIDTH  # noqa: E402

TEXTS = {"a/there": "her smile has gone", "b/absent": "her smile has not gone crooked", "c/there": "smile"}


def tokenizer() -> Any:
    """A tokenizer that knows the words of the test."""
    from tokenizers import Tokenizer, models, pre_tokenizers, processors

    words = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", *sorted({w for t in (*TEXTS.values(), *CLAIMS.values()) for w in t.lower().split()})]
    plain = Tokenizer(models.WordLevel({w: i for i, w in enumerate(words)}, unk_token="[UNK]"))
    plain.pre_tokenizer = pre_tokenizers.Whitespace()
    plain.post_processor = processors.TemplateProcessing(single="[CLS] $A [SEP]", pair="[CLS] $A [SEP] $B:1 [SEP]:1",
                                                         special_tokens=[("[CLS]", 2), ("[SEP]", 3)])
    return transformers.PreTrainedTokenizerFast(tokenizer_object=plain, pad_token="[PAD]", unk_token="[UNK]", cls_token="[CLS]", sep_token="[SEP]")


def config(**more: Any) -> Any:
    """A tiny encoder."""
    return transformers.BertConfig(vocab_size=60, hidden_size=16, num_hidden_layers=2, num_attention_heads=2, intermediate_size=32, max_position_embeddings=32, **more)


def test_padding_does_not_change_a_vector() -> None:
    """A message has the same vector alone and beside longer ones, at every layer, for both kinds of pooling."""
    torch.manual_seed(1)
    model = transformers.BertModel(config()).eval()
    for pool in ("mean", "first"):
        together = vectors(model, tokenizer(), TEXTS, pool)
        assert set(together) == set(TEXTS) and together["c/there"].shape == (1, 3, WIDTH)
        for key, text in TEXTS.items():
            alone = vectors(model, tokenizer(), {key: text}, pool)[key]
            assert abs(alone - together[key]).max() < 1e-5


def test_the_mean_leaves_out_padding() -> None:
    """Two tokens and one place of padding."""
    layer = torch.tensor([[[1.0, 0.0], [3.0, 2.0], [100.0, 100.0]]])
    assert pooled((layer,), torch.tensor([[1, 1, 0]]), "mean").tolist() == [[[2.0, 1.0]]]
    assert pooled((layer,), torch.tensor([[1, 1, 0]]), "first").tolist() == [[[1.0, 0.0]]]


def test_support_is_read_from_the_named_label() -> None:
    """The log odds follow the label called entailment, wherever it stands."""
    torch.manual_seed(2)
    model = transformers.BertForSequenceClassification(config(id2label={0: "not_entailment", 1: "entailment"}, label2id={"not_entailment": 0, "entailment": 1})).eval()
    odds = supported(model, tokenizer(), TEXTS, CLAIMS["need_now"])
    given = tokenizer()([TEXTS["c/there"]], [CLAIMS["need_now"]], return_tensors="pt")
    logits = model(**given).logits[0]
    assert abs(odds["c/there"] - (logits[1] - logits[0]).item()) < 1e-3
