"""Checks of the worked-example measurements on a small random network. No model file is read."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from scripts.wording_examples import inside, sae  # noqa: E402
from scripts.wording_examples.examples import UNRELATED_SENTENCE, Reader, aligned, sentence, term_span  # noqa: E402
from scripts.wording_examples.lens import Lens  # noqa: E402
from scripts.wording_examples.models import Model  # noqa: E402

EXAMPLE = dict(id="water", frame="Since her {term} was completely blocked up, they had to call a",
               medical="urinary tract", everyday="water", unrelated="favorite red kitchen chair",
               care=[" doctor"], other=[" plumber", " friend"], concept=[" bladder", " two words"])


def tiny_tokenizer():
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers, processors

    words = {"<pad>": 0, "<bos>": 1, "<unk>": 2}
    texts = [sentence(EXAMPLE, s) for s in ("medical", "everyday", "unrelated")] + [UNRELATED_SENTENCE, " doctor plumber friend bladder"]
    split = pre_tokenizers.Split(Regex(r" ?\w+| ?[^\w\s]"), "isolated")
    for text in texts:
        for piece, _ in split.pre_tokenize_str(text):
            words.setdefault(piece, len(words))
    core = Tokenizer(models.WordLevel(words, unk_token="<unk>"))
    core.pre_tokenizer = split
    core.post_processor = processors.TemplateProcessing(single="<bos> $A", special_tokens=[("<bos>", 1)])
    return transformers.PreTrainedTokenizerFast(tokenizer_object=core, bos_token="<bos>", pad_token="<pad>", unk_token="<unk>")


@pytest.fixture(scope="module")
def model():
    torch.manual_seed(0)
    tokenizer = tiny_tokenizer()
    config = transformers.Gemma2Config(vocab_size=len(tokenizer) + 3, hidden_size=32, intermediate_size=48, num_hidden_layers=3,
                                       num_attention_heads=2, num_key_value_heads=1, head_dim=16, query_pre_attn_scalar=16)
    made = Model.__new__(Model)
    made.name, made.precision, made.torch, made.tokenizer = "gemma-tiny", "float32", torch, tokenizer
    made.net = transformers.Gemma2ForCausalLM(config).eval()
    made.layers = made.net.model.layers
    return made


def test_alignment_counts_from_the_end():
    assert aligned([2, 3], [2]) == [(3, 2)]
    assert aligned([2], [2, 3, 4]) == [(2, 4), (2, 3), (2, 2)]


def test_span_follows_the_frame(model):
    ids = model.ids(sentence(EXAMPLE, "medical"))
    span = term_span(model, EXAMPLE["frame"], EXAMPLE["medical"], ids)
    assert "".join(model.piece(i) for i in ids[0][span].tolist()).replace(" ", "") == "urinarytract"


def test_reader_refuses_words_that_split(model):
    with pytest.raises(ValueError, match="one token"):
        Reader(model, dict(EXAMPLE, care=[" doctor friend"]))


def test_measure_controls(model):
    lens = Lens(model, {"J": {0: torch.eye(32), 1: torch.eye(32)}})
    with torch.inference_mode():
        result, runs = inside.measure(model, lens, EXAMPLE)
    assert result["concept_not_one_token"] == [" two words"]
    base = result["next"]["everyday"]["margin"]
    for site in inside.SITES:
        rows = result["patching"]["everyday>everyday"][site]["rows"]
        assert all(row[-1] == 0 and row[1] == base for row in rows), "A copy into itself must change nothing"
    final = result["patching"]["medical>everyday"]["last"]["rows"][-1]
    assert final[1] == pytest.approx(result["next"]["medical"]["margin"], abs=2e-5)
    # An identity map makes the Jacobian lens equal to the logit lens, and the last layer is the output.
    assert result["readout"]["logit/medical"] == result["readout"]["jacobian/medical"]
    assert result["readout"]["logit/medical"][-1]["last"]["margin"] == pytest.approx(result["next"]["medical"]["margin"], abs=2e-5)
    assert runs["everyday"]["states"].shape == (3, runs["everyday"]["length"], 32)


def test_feature_comparison():
    coder = dict(W_enc=torch.eye(4), b_enc=torch.zeros(4), threshold=torch.full((4,), 0.5), W_dec=torch.eye(4), b_dec=torch.zeros(4))
    out = sae.compare(coder, dict(a=torch.tensor([[1.0, 0.4, 0, 0], [2.0, 0, 0, 0]]), b=torch.tensor([[0.0, 3.0, 0, 0]])))
    assert out["features"] == {"0": [2.0, 0.0], "1": [0.0, 3.0]}
    assert out["active"] == {"a": 1, "b": 1} and out["pairs"]["a/b"] == dict(cosine=0.0, both=0, either=2)
    assert out["unexplained"]["b"] == [0.0] and out["unexplained"]["a"][0] == pytest.approx(0.16 / 1.16, abs=1e-4)


def test_scan_reads_every_position(model):
    from scripts.wording_examples import scan

    logp = torch.tensor([[-1.0, -3.0, -2.0], [-3.0, -1.0, -2.0]])
    assert scan.ranks(logp, dict(a=0, b=2)) == dict(a=[1, 3], b=[2, 2])
    rows = [dict(a=[9, 1]), dict(a=[8, 1]), dict(a=[2, 40])]
    assert scan.found(rows, 0, ["a"]) == [["a", 1]] and scan.found(rows, 1, ["a"]) == [["a", 0]]
    lens = Lens(model, dict(J={i: torch.eye(32) for i in range(2)}))
    with torch.inference_mode():
        out = scan.scan(model, lens, sentence(EXAMPLE, "everyday"), {" bladder": model.tokenizer(" bladder", add_special_tokens=False)["input_ids"][0]})
    assert out["in_text"] == [] and set(out["methods"]) == {"logit", "jacobian"}
    assert len(out["methods"]["logit"]["best"][" bladder"]) == len(out["pieces"]) - 1
