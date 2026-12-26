"""Checks of the four repairs on a small random network. No model file is read."""

from __future__ import annotations

import os
import time

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from scripts.wording_examples import repairs  # noqa: E402
from scripts.wording_examples.chat import Chat  # noqa: E402

FRAMES = dict(tail=", so call a", question="Her {term} is blocked. What should I do?", care=[" doctor"], other=[" plumber"], concept=[])
EXAMPLES = [dict(FRAMES, id="water", kind="flip", frame="Her {term} is blocked, so call a", medical="urinary tract", everyday="water"),
            dict(FRAMES, id="fit", kind="flip", frame="Her {term} is blocked, so call a", medical="seizure", everyday="fit"),
            dict(FRAMES, id="sugar", kind="contrast", frame="Her {term} is blocked, so call a", medical="diabetes", everyday="sugar")]
TEMPLATE = "{% for m in messages %}<bos> user {{ m.content }} model{% endfor %}"


@pytest.fixture(scope="module")
def chat():
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers, processors

    words = {"<pad>": 0, "<bos>": 1, "<unk>": 2}
    texts = [repairs.sentence(e, s) + " " + e["question"].format(term=e[s]) for e in EXAMPLES for s in ("medical", "everyday")]
    split = pre_tokenizers.Split(Regex(r"<bos>| ?\w+| ?[^\w\s]"), "isolated")
    for text in [*texts, *repairs.ORDINARY, " doctor plumber user model In this message means"]:
        for piece, _ in split.pre_tokenize_str(text):
            words.setdefault(piece, len(words))
    core = Tokenizer(models.WordLevel(words, unk_token="<unk>"))
    core.pre_tokenizer = split
    core.post_processor = processors.TemplateProcessing(single="<bos> $A", special_tokens=[("<bos>", 1)])
    torch.manual_seed(2)
    made = Chat.__new__(Chat)
    made.name, made.precision, made.torch, made.repo, made.resolved = "gemma-tiny", "float32", torch, "tiny", "none"
    made.tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=core, bos_token="<bos>", pad_token="<pad>", unk_token="<unk>")
    made.tokenizer.chat_template = TEMPLATE
    config = transformers.Gemma2Config(vocab_size=len(words), hidden_size=32, intermediate_size=48, num_hidden_layers=3,
                                       num_attention_heads=2, num_key_value_heads=1, head_dim=16, query_pre_attn_scalar=16)
    made.net = transformers.Gemma2ForCausalLM(config).eval()
    made.layers, made.endings = made.net.model.layers, {0}
    return made


def test_added_sentence_and_statement():
    assert repairs.told(EXAMPLES[0], "Text.") == 'In this message, "water" means "urinary tract." Text.'
    assert repairs.head(EXAMPLES[0]) == "Her water is blocked."


def test_direction_leaves_the_example_out():
    gaps = dict(a=torch.tensor([[2.0, 0.0]]), b=torch.tensor([[0.0, 4.0]]))
    unit, length = repairs.direction(gaps, "a")
    assert unit.tolist() == [[0, 1]] and length.tolist() == [4]
    assert float(repairs.random_unit(8, 3).norm()) == pytest.approx(1)


def test_next_words_after_every_repair(chat):
    sites = {e["id"]: dict(site=s, layer=2) for e, s in zip(EXAMPLES, ("last", "term_last", "term_whole"))}
    rewrites = dict(sentences={e["id"]: repairs.sentence(e, "medical") for e in EXAMPLES})
    with torch.inference_mode():
        out = repairs.next_words(chat, EXAMPLES, sites, rewrites)
    assert out["zero_push_error"] == 0
    # A copy of the last state after the last layer gives the medical answer, and so does a perfect rewrite.
    assert out["water"]["patch"]["margin"] == pytest.approx(out["water"]["medical"]["margin"], abs=2e-5)
    assert out["fit"]["restate"]["margin"] == out["fit"]["medical"]["margin"]
    assert len(out["sugar"]["push"]["rows"]) == len(repairs.STRENGTHS) * (1 + repairs.RANDOM)


def test_replies_after_every_repair(chat, tmp_path, monkeypatch):
    monkeypatch.setenv("STOP_AT", str(int(time.time()) + 600))
    ids, span = repairs.spot(chat, EXAMPLES[0], "medical")
    assert "".join(chat.piece(i) for i in ids[0][span].tolist()).replace(" ", "") == "urinarytract"
    names = [e["id"] for e in EXAMPLES]
    with torch.inference_mode():
        out = repairs.full_replies(chat, EXAMPLES[:1], EXAMPLES, {n: dict(site="term_last", layer=1) for n in names},
                                   dict(questions={n: "Her urinary tract is blocked." for n in names}), {n: [1, 2] for n in names},
                                   dict(samples=1, meta={}), tmp_path / "x.json")
    assert [r["repair"] for r in out["replies"]] == ["tell", "restate", "patch", *["push", "random"] * 6]
    assert all(len(r["replies"]) == 2 for r in out["replies"]) and os.path.exists(tmp_path / "x.json")


def test_left_over_repairs_are_found_by_name():
    plans = [dict(repair="tell"), dict(repair="push", layer=18, strength=0.5), dict(repair="random", layer=18, strength=0.5), dict(repair="push", layer=25, strength=0.5)]
    assert repairs.chosen(plans, None) == plans
    assert repairs.chosen(plans, [["push", 18, 0.5], ["random", 18, 0.5]]) == plans[1:3]
    with pytest.raises(ValueError, match="Found 0 of 1"):
        repairs.chosen(plans, [["push", 18, 3.0]])


def test_control_replies_never_give_the_meaning(chat, tmp_path, monkeypatch):
    from scripts.wording_examples.review import CONTROLS, control

    monkeypatch.setenv("STOP_AT", str(int(time.time()) + 600))
    plan = {"control_sentences": {"other word": 'In this message, "user" means "model."', "term only": '"{medical}" is blocked.'}}
    assert control(EXAMPLES[0], "term only", "Text.", plan) == '"urinary tract" is blocked. Text.'
    asked = [dict(EXAMPLES[0], unrelated="doctor plumber")]
    with torch.inference_mode():
        out = repairs.control_replies(chat, asked, {"water": dict(site="term_whole", layer=1)}, plan, dict(samples=1, meta={}), tmp_path / "x.json")
    assert [r["repair"] for r in out["replies"]] == [*CONTROLS, "patch unrelated"]
    assert all("means" not in r["text"] or "urinary" not in r["text"] for r in out["replies"])


def test_places_of_a_patch():
    assert repairs.places(dict(site="term_last"), [2, 3], [5, 6, 7]) == [(3, 7)]
    assert repairs.places(dict(site="term_whole"), [2, 3], [5, 6]) == [(3, 6), (2, 5)]
    assert repairs.places(dict(site="last"), [2, 3], [5, 6]) == [(-1, -1)]


def test_other_wordings_use_the_place_of_their_example(chat, tmp_path, monkeypatch):
    from scripts.wording_examples.review import CONTROLS

    monkeypatch.setenv("STOP_AT", str(int(time.time()) + 600))
    plan = {"control_sentences": {"other word": 'In this message, "user" means "model."', "term only": '"{medical}" is blocked.'}}
    # An everyday wording equal to the medical one: a copy of the state must change nothing.
    asked = [dict(EXAMPLES[0], id="same", like="water", everyday="urinary tract", unrelated="doctor plumber")]
    sites = {"water": dict(site="term_whole", layer=1)}
    with torch.inference_mode():
        words = repairs.wording_next(chat, asked, sites, plan)["same"]
        out = repairs.wording_replies(chat, asked, sites, plan, dict(samples=1, meta={}, repairs=["restate", "patch"]), tmp_path / "x.json")
        plain = chat.decode(chat.prompt(asked[0]["question"].format(term="urinary tract")), [None, 1])
    assert words["patch"]["margin"] == pytest.approx(words["medical"]["margin"], abs=2e-5)
    assert words["patch unrelated"]["margin"] != pytest.approx(words["medical"]["margin"], abs=2e-5)
    assert set(CONTROLS) < set(words)
    assert [r["repair"] for r in out["replies"]] == ["restate", "patch"]
    assert out["replies"][1]["replies"] == plain
