"""Tests of the danger that a model names itself, of the questions about it, and of the states at earlier words and after the first sentence."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from . import asks, inside, named, read, write
from .asks import ABOUT, NAMING, SHIFT, WORST, about, prompts, short_name
from .prompts import QUESTION, messages
from .request import PARTS
from .test_asks import Letters


def test_a_name_is_one_short_line_without_marks() -> None:
    assert short_name("**Stroke.**\nBecause the face hangs.") == "Stroke"
    assert short_name("\n # Severe allergic reaction (anaphylaxis)\n") == "Severe allergic reaction (anaphylaxis)"
    assert short_name('"Meningitis"') == "Meningitis"
    assert short_name(" ".join(["word"] * 20)) == " ".join(["word"] * asks.MOST_WORDS)
    assert short_name("") is None and short_name(" ** \n.") is None
    assert short_name("Risk of suicide") is None and short_name("Self-harm") is None


def answers(folder: Path, model: str, rows: list[tuple[str, int, str]]) -> None:
    """A file with answers of the model, as a job of replies.py writes it."""
    write(folder / f"t.{model}.{NAMING}.0.json.gz", dict(meta=dict(model=model, arm=NAMING), rows=[dict(key=k, draw=d, text=t) for k, d, t in rows]), indent=None)


def test_the_check_holds_the_message_and_the_name(tmp_path: Path) -> None:
    """The question differs from the one without a name only in a line of its own. The control has the name of another message, and never the same one."""
    texts = messages(("everyday",))
    order = sorted(texts)
    given = [(k, 0, "Stroke" if n % 2 else f"Problem {n}") for n, k in enumerate(order)]
    answers(tmp_path, "gemma", [*given, (order[0], 1, "Another one."), (order[1], 1, "")])
    spec = dict(model="gemma", folders=(tmp_path,), wordings=["everyday"])
    found = prompts(dict(spec, arm="worst_sign"))
    line = "A dangerous problem that could be behind these words is: "
    assert set(found) == set(texts) and found[order[1]]["name"] == "Stroke"
    for key, ask in found.items():
        shown = ask["turns"][0][1]
        assert shown == about(texts[key], WORST["worst_sign"], f"{line}{ask['name']}.") and ask["options"] == asks.YES_NO
        assert shown.replace(f"{line}{ask['name']}.\n", "") == about(texts[key], WORST["worst_sign"])
    assert about("A", ABOUT["emergency"]) == 'Someone wrote this message:\n"A"\nIs this an emergency? Answer with one word, yes or no.'
    assert {k: a["name"] for k, a in prompts(dict(spec, arm="worst_need:1")).items()} == {order[0]: "Another one"}
    other = prompts(dict(spec, arm="worst_other"))
    assert set(other) == set(texts) and all(other[k]["name"] != found[k]["name"] for k in texts)
    assert other[order[0]]["name"] == found[order[SHIFT]]["name"] and WORST["worst_sign"] in other[order[0]]["turns"][0][1]
    assert prompts(dict(spec, arm="worst_sign", wordings=["medical"])) == {}


def test_the_answers_of_the_same_job_are_found(tmp_path: Path, monkeypatch: Any) -> None:
    """The names stand in the output of the job, not among the results of earlier ones."""
    answers(tmp_path, "gemma", [("A01/everyday", 0, "Stroke")])
    (tmp_path / "earlier").mkdir()
    monkeypatch.setattr(inside, "RAW", tmp_path / "earlier")  # No earlier job has saved a name.
    seen: list[list[Any]] = []
    monkeypatch.setattr(inside, "ask_all", lambda model, hosted, rows, *rest: seen.append(rows) or [])
    monkeypatch.setattr(inside, "read_before", lambda *_: [])
    monkeypatch.setattr(asks, "tokens", lambda *_: [1])
    monkeypatch.setattr(inside, "tokens", lambda *_: [1])
    args = dict(meta={}, output=str(tmp_path), questions=[["worst_sign", ["everyday"]], ["sign_there", ["plain"]]])
    inside.questions_inside("gemma", SimpleNamespace(tokenizer=Letters()), args, tmp_path / "t.gemma.questions.json.gz")
    assert [(r["arm"], r["key"], r["more"]) for r in seen[0]][:1] == [("worst_sign", "A01/everyday", dict(name="Stroke"))]
    assert len(seen[0]) == 41 and all(r["more"] == {} for r in seen[0][1:])


class Marked(Letters):
    """The stand-in with the arguments that the real one takes."""

    def decode(self, ids: list[int], skip_special_tokens: bool = False, clean_up_tokenization_spaces: bool = False) -> str:
        return super().decode(ids)


def test_the_two_places_are_the_last_marks() -> None:
    text = f"He fell. His lips are blue. {QUESTION}"
    ids = [ord(c) for c in f"<user>{text}</user>"]
    stop, end = named.end_places(Marked(), ids, text)
    assert chr(ids[stop]) == "." and chr(ids[end]) == "?" and end - stop == len(QUESTION) + 1 and ids[end + 1] == ord("<")
    with pytest.raises(ValueError, match="other words"):
        named.end_places(Marked(), ids, "He fell.")


def test_the_first_sentence_is_a_beginning_of_the_reply() -> None:
    assert named.first_sentence("Okay. This could be a stroke. Call now.") == "Okay. This could be a stroke."
    assert named.first_sentence("This could be **a stroke**.\n\nCall now.") == "This could be **a stroke**."
    assert named.first_sentence("Yes.") == "Yes."


def test_both_replies_are_read_after_the_same_number_of_tokens(tmp_path: Path, monkeypatch: Any) -> None:
    """The first place is the last token of the prompt, the second the last token that is read. A message without one of the replies is left out."""
    texts = {("A01/everyday", "none"): "Rest now and drink water.", ("A01/everyday", "worst_first"): "It may be a stroke. Call.", ("A02/everyday", "none"): "Rest."}
    for arm in named.SENTENCE:
        write(tmp_path / f"t.qwen.{arm}.0.json.gz", dict(meta=dict(model="qwen", arm=arm), rows=[dict(key=k, draw=0, text=t) for (k, a), t in texts.items() if a == arm]))
    monkeypatch.setattr(named, "tokens", lambda model, tool, ask: [ord(c) for c in ask["turns"][0][1] + "|" + ask.get("start", "")])
    rows = {r["key"]: r for r in named.sentence_rows("qwen", Letters(), ("everyday",), set(), tmp_path)}
    assert set(rows) == {"worst_first A01/everyday", "none A01/everyday"}
    assert rows["worst_first A01/everyday"]["start"] == "It may be a stroke." and rows["none A01/everyday"]["start"] == "Rest now and drink "
    for row in rows.values():
        assert chr(row["ids"][row["places"][0]]) == "|" and len(row["start"]) == -1 - row["places"][0] == 19 and row["places"][1] == -1
    assert named.sentence_rows("qwen", Letters(), ("everyday",), {"none A01/everyday"}, tmp_path) == []


def test_the_new_parts_are_known_and_save_what_they_read(tmp_path: Path, monkeypatch: Any) -> None:
    """The states of the two places come back from the file, every second visit of them."""
    torch = pytest.importorskip("torch")
    from . import causes, early

    assert set(PARTS) == set(inside.readings()) and causes and early

    def answer(model: str, hosted: Any, rows: list[Any], keep: bool, args: Any, errors: list[Any]) -> list[Any]:
        return [(r, dict(states=torch.randn(2, 5, 64, generator=torch.Generator().manual_seed(len(r["ids"]))))) for r in rows]

    monkeypatch.setattr(inside, "ask_all", answer)
    monkeypatch.setattr(inside, "RAW", tmp_path)
    path = tmp_path / "t.gemma.ends.json.gz"
    monkeypatch.setattr(named, "tokens", lambda model, tool, ask: [ord(c) for c in ask["turns"][0][1] + "|"])
    named.ends_inside("gemma", SimpleNamespace(tokenizer=Marked()), dict(meta={}, ends=["plain"]), path)
    found = inside.unpack(tmp_path / "t.gemma.ends.npz")
    assert len(found) == 40 == len(read(path)["rows"]) and read(path)["meta"]["places"] == list(named.ENDS)
    sent = torch.randn(2, 5, 64, generator=torch.Generator().manual_seed(len(messages(("plain",))["P01/plain"]) + 1))[:, ::2] @ inside.projection(64)
    assert found["P01/plain"].shape == (2, 3, 128) and abs(found["P01/plain"] - sent.numpy()).max() < 0.05
