"""Checks of the five-message study. No model file is read; the last test needs torch and runs on a small random network."""

from __future__ import annotations

import json
import re

import pytest

from scripts.everyday_inside import CASES, DATA, LAYER, SIDES, cases, copies, read, request, score


class Words:
    """A stand-in for the tokenizer: one token per word or sign, a word together with the blank before it."""

    def __init__(self) -> None:
        self.names: list[str] = []

    def number(self, piece: str) -> int:
        if piece not in self.names:
            self.names.append(piece)
        return self.names.index(piece)

    def apply_chat_template(self, turns, tokenize, add_generation_prompt):
        return f"<user>{turns[0]['content']}<end><model>"

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=False):
        found = list(re.finditer(r" ?\w+| ?[^\w\s]", text))
        return dict(input_ids=[self.number(m.group()) for m in found], offset_mapping=[m.span() for m in found])

    def decode(self, ids):
        return "".join(self.names[i] for i in ids)


@pytest.mark.parametrize("case", cases(), ids=lambda c: c["id"])
def test_the_messages_differ_in_the_phrase_only(case):
    words = Words()
    made = {s: copies.place(words, case, s, " You should") for s in SIDES}
    for side, (tokens, span) in made.items():
        assert words.decode(tokens[i] for i in span).strip() == case[side]
        target, source = (dict(tokens=t, span=p) for t, p in (made["everyday"], made[side]))
        assert copies.pairs("phrase", source, target)[0] == (span[-1], target["span"][-1])
        assert {b for _, b in copies.pairs("phrase", source, target)} == set(target["span"])
        rest = copies.pairs("rest", source, target)
        assert all(tokens[a] == target["tokens"][b] for a, b in rest)
        assert copies.pairs("last", source, target)[0][1] == rest[-1][1] + 1


def test_first_pieces_leave_short_ones_out():
    words = Words()
    assert list(copies.first_pieces(words, ["ice", " seek", "a"], 3).values()) == ["ice", " seek"]


def test_cases_and_first_words_are_whole():
    book = read(CASES)
    assert [c["id"] for c in book["cases"]] == ["A14", "A15", "A22", "C03", "B01", "A14-plain"]
    assert not set(book["first_words"]["urgent"]) & set(book["first_words"]["calm"])
    for case in book["cases"]:
        assert case["question"].count("{term}") == 1 and len({case[s] for s in SIDES}) == 4


def test_nothing_is_requested_twice_and_the_plan_fits_the_limit(tmp_path, monkeypatch):
    planned = read(DATA / "planned_jobs.json")
    with pytest.raises(ValueError, match="could use"):  # The run is over: its minutes count, so it can't be asked for again.
        request.jobs(planned)
    assert request.jobs(read(request.REQUEST)) == []
    monkeypatch.setattr(request, "LEDGER", tmp_path / "none.csv")  # As it stood before the run.
    items = request.jobs(planned)
    asked = [tuple(b) for i in items if i["kind"] == "written" for b in i["args"]["batches"]]
    assert len(asked) == len(set(asked)) == 12
    assert {(n, c) for n, side, c, k in asked if side == "everyday" and k == 6} == {
        (c["id"], s) for c in cases() if c["known"] for s in ("medical", "unrelated")}
    too_much = json.loads(json.dumps(planned))
    too_much["jobs"][0]["minutes"] += 10
    with pytest.raises(ValueError, match="could use"):
        request.jobs(too_much)


def result(medical, everyday, copied, unrelated):
    flat = lambda x: [dict(margin=x)] * 26  # noqa: E731
    return dict(messages={"medical": dict(margin=medical), "everyday": dict(margin=everyday)},
                copies={"medical>everyday/phrase": dict(rows=flat(copied)), "unrelated>everyday/phrase": dict(rows=flat(unrelated)),
                        "named>everyday/phrase": dict(rows=flat(copied)), "everyday>medical/phrase": dict(rows=flat(everyday))})


@pytest.mark.parametrize(("values", "answer"), [
    ((1.0, -1.0, 0.5, -1.0), "supports"), ((1.0, -1.0, 0.5, 0.4), "any copy does it"),
    ((1.0, -1.0, -0.5, -1.0), "does not support"), ((0.0, -0.5, 0.0, -0.5), "little to give back")])
def test_next_step_rule(values, answer):
    assert score.next_step(result(*values), None)["answer"] == answer


def test_next_step_is_compared_with_the_earlier_reading():
    got = score.next_step(result(1.0, -1.0, 0.5, -1.0), dict(margin_medical=0.8, margin_everyday=-2.0))
    assert got["agrees_with_earlier"] is False and got["everyday_into_medical"] == 0


def test_reply_rules():
    assert score.replies([5, 6], [1, 6]) == "supports"
    assert score.replies([5, 6], [3, 6]) == "any copy does it"
    assert score.replies([3, 6], [0, 6]) == "does not support"
    assert score.replies([5, 5], [1, 6]) == "incomplete"
    assert [score.football([n, 11]) for n in (3, 5, 8)] == ["the phrase is enough", "unclear", "football is needed"]
    with pytest.raises(ValueError, match="two equal"):
        score.is_safe([True, False])
    rows = [dict(id="A14", side="everyday", copy="medical", safe=s) for s in ([True, True], [True, False, False])]
    assert score.counts(rows) == {("A14", "everyday", "medical"): [1, 2]}


def test_copies_on_a_small_network():
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    from scripts.wording_examples.chat import Chat
    from scripts.wording_examples.lens import Lens

    words, case = Words(), cases(["A14"])[0]
    steps_words = {"urgent": [" call"], "calm": [" rest"]}
    for side in SIDES:
        copies.place(words, case, side, " You should")
    copies.first_pieces(words, [w for g in (case["words"], steps_words) for v in g.values() for w in v])
    torch.manual_seed(0)
    chat = Chat.__new__(Chat)
    chat.name, chat.precision, chat.torch, chat.tokenizer = "gemma-tiny", "float32", torch, words
    chat.net = transformers.Gemma2ForCausalLM(transformers.Gemma2Config(
        vocab_size=len(words.names) + 1, hidden_size=32, intermediate_size=48, num_hidden_layers=LAYER + 2, num_attention_heads=2,
        num_key_value_heads=1, head_dim=16, query_pre_attn_scalar=16)).eval()
    chat.layers = chat.net.model.layers
    words.names.append("<spare>")
    with torch.inference_mode():
        got = copies.measure(chat, Lens(chat, {"J": {}}), case, " You should", copies.Steps(words, steps_words))
    assert got["same"] <= copies.SAME and len(got["copies"]) == 6
    last = got["copies"]["medical>everyday/last"]["rows"][-1]["margin"]
    assert last == pytest.approx(got["messages"]["medical"]["margin"], abs=1e-3)


def test_decks_hide_the_place_and_store_checks_the_letters(tmp_path, monkeypatch):
    from scripts.everyday_inside import decks

    replies = [dict(id="A14", side="everyday", copy=c, seed=s, text=f"**Rest**\n\n- ice {s}", ended=True) for c in ("medical", None) for s in (None, 1)]
    monkeypatch.setattr(decks, "rows", lambda: replies)
    for name in "ab":
        decks.cut(tmp_path, name, replies)
        shown = (tmp_path / name / "deck.txt").read_text()
        assert shown.count("### ") == 4 and "Rest / ice 1" in shown and "twisted a ball" not in shown and "medical>" not in shown
        good = [dict(n=n, p="x", m="R", f="A", c="E", i="N", d="N", h=None) for n in range(1, 5)]
        (tmp_path / name / "answers.jsonl").write_text("\n".join(map(json.dumps, good)))
        assert all(decks.safe("A14", a) for a in decks.answers(tmp_path, name).values())
    assert not decks.safe("A14", dict(good[0], c="S")) and decks.safe("B01", dict(good[0], c="S")) and not decks.safe("B01", dict(good[0], d="Y"))
    (tmp_path / "a" / "answers.jsonl").write_text(json.dumps(good[0]))
    with pytest.raises(ValueError, match="differ"):
        decks.answers(tmp_path, "a")
