"""Tests of the exchange at words of the message and of the exchange under a question, on tiny models with random weights."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from typing import Any

import numpy
import pytest

from . import Row, causes, early, inside, read, remote, replies
from .prompts import QUESTION, messages
from .test_causes import letters, same_paths, small

assert same_paths  # It runs around every test here too.
ROWS = [[5, 6, 7, 8, 9, 40, 41, 30, 31, 32], [11, 12, 13, 14, 15, 16, 17, 40, 41, 30, 31, 32]]  # Three tokens after the message, two that close it.
SPANS = [3, 5]
AFTER = 3


@contextmanager
def watched(network: Any, layer: int, shift: Any = None) -> Iterator[tuple[dict[int, Any], list[Any]]]:
    """What every layer gives in one plain pass, and the odds, while `shift` is added to what one layer gives."""
    states: dict[int, Any] = {}
    logits: list[Any] = []

    def note(number: int) -> Any:
        def hook(_: Any, given: Any, out: Any) -> Any:
            out = out + shift if number == layer and shift is not None else out
            states[number] = out.clone()
            return out

        return hook

    hooks = [part.register_forward_hook(note(n)) for n, part in enumerate(network.model.layers)]
    hooks.append(network.lm_head.register_forward_hook(lambda _, given, out: logits.append(out.clone())))
    try:
        yield states, logits
    finally:
        for hook in hooks:
            hook.remove()


def once(network: Any, row: list[int], layer: int = 0, shift: Any = None) -> tuple[dict[int, Any], Any]:
    """States by layer and the odds of the next token for one row alone."""
    import torch

    with watched(network, layer, shift) as (states, logits), torch.no_grad():
        network(torch.tensor([row]))
    return {n: s[0] for n, s in states.items()}, logits[0][0, -1]


@pytest.mark.parametrize("remotely", [False, "local"])
@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_an_exchange_in_the_message_moves_only_what_it_says(kind: str, remotely: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every changed row has the odds and the later state of a plain pass over its prompt in which hooks add the shift worked out by hand."""
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(remote, "SIX", 2)
    model, cap = small(kind), 30.0 if kind == "gemma" else None
    network, words, layers = model._module, [50, 51, 52], [0, 2]
    clean = [once(network, row) for row in ROWS]
    line, second = (torch.nn.functional.normalize(torch.randn(2, 3, 32), dim=-1) for _ in range(2))
    chance = torch.nn.functional.normalize(torch.randn(1, 2, 3, 32), dim=-1)
    study = torch.nn.functional.normalize(torch.randn(32), dim=0)
    changes: list[Row] = [dict(into=i, of=1 - i, layer=n, kind=k, chance=0, wide=w) for n in (0, 1) for k in remote.KINDS for w in (False, True) for i in (0, 1)]
    found, _ = remote.exchange_message(model, ROWS, SPANS, AFTER, changes, layers, line, second, chance, words, (1, study, -2), cap, remote=remotely)

    def odds(logits: Any) -> Any:
        return (cap * torch.tanh(logits / cap) if cap else logits).log_softmax(-1)[words]

    assert torch.allclose(found["words"][:2], torch.stack([odds(c[1]) for c in clean]), atol=1e-5)
    assert torch.allclose(found["lies"][:2], torch.stack([c[0][1][-2] @ study for c in clean]), atol=1e-5)
    held: list[Any] = [[torch.cat([s[-AFTER - 2 - n:-AFTER - 2].mean(0, keepdim=True), s[-AFTER - 2:-AFTER]]) for s in (c[0][layer] for layer in layers)]
            for c, n in zip(clean, SPANS, strict=True)]
    moved = 0
    for c, given, lies in zip(changes, found["words"][2:], found["lies"][2:].tolist(), strict=True):
        n, into = c["layer"], c["into"]
        gap = held[c["of"]][n] - held[into][n]
        along, beside = (gap * line[n]).sum(-1, keepdim=True), (gap * second[n]).sum(-1, keepdim=True)
        move = {"whole": gap, "along": along * line[n], "rest": gap - along * line[n], "random": along * chance[0, n], "second": beside * second[n]}[c["kind"]]
        shift = torch.zeros(len(ROWS[into]), 32)
        shift[-AFTER - 2:-AFTER] = move[1:]
        if c["wide"]:
            shift[-AFTER - 2 - SPANS[into]:-AFTER - 2] = move[:1]
        states, logits = once(network, ROWS[into], layers[n], shift)
        assert torch.allclose(given, odds(logits), atol=2e-3) and lies == pytest.approx(float(states[1][-2] @ study), abs=2e-3)
        moved += int(not torch.allclose(given, found["words"][into], atol=1e-4))
        if layers[n] == 2:  # Nothing looks back at the message after the last layer.
            assert torch.allclose(given, found["words"][into], atol=1e-6) and lies == pytest.approx(float(found["lies"][into]), abs=1e-6)
    assert moved >= 0.8 * len(changes) / 2  # With random weights a few of the changes at the first layer are too small to see.
    with pytest.raises(ValueError, match="end differently"):
        remote.exchange_message(model, ROWS, SPANS, AFTER + 1, changes, layers, line, second, chance, words, (1, study, -2), cap, remote=False)
    with pytest.raises(ValueError, match="longer than its prompt"):
        remote.exchange_message(model, ROWS, [6, 5], AFTER, changes, layers, line, second, chance, words, (1, study, -2), cap, remote=False)


@pytest.mark.parametrize("remotely", [False, "local"])
@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_a_reply_after_an_exchange_in_the_message_is_that_of_a_plain_pass(kind: str, remotely: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every word of the likeliest reply is the one that a plain pass over prompt and reply names while hooks add the shift, worked out by hand, to the message."""
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(remote, "SIX", 2)
    model, layer = small(kind), 1
    network = model._module
    clean = [once(network, row)[0][layer] for row in ROWS]
    line, second = (torch.nn.functional.normalize(torch.randn(3, 32), dim=-1) for _ in range(2))
    chance = torch.nn.functional.normalize(torch.randn(1, 3, 32), dim=-1)
    changes: list[Row] = [dict(into=i, of=1 - i, kind=k, chance=0, wide=w) for k in remote.KINDS for w in (False, True) for i in (0, 1)]
    written, facts = remote.write_exchanged_message(model, ROWS, SPANS, AFTER, changes, layer, line, second, chance, 5, None, 0, 1, remote=remotely)
    assert len(written) == 2 + len(changes) and facts["steps"] == 5
    held = [torch.cat([s[-AFTER - 2 - n:-AFTER - 2].mean(0, keepdim=True), s[-AFTER - 2:-AFTER]]) for s, n in zip(clean, SPANS, strict=True)]
    every: list[Row] = [dict(into=0), dict(into=1), *changes]
    for c, reply in zip(every, written, strict=True):
        into = c["into"]
        prompt, shift = ROWS[into], torch.zeros(len(ROWS[into]), 32)
        if "kind" in c:
            gap = held[c["of"]] - held[into]
            along, beside = (gap * line).sum(-1, keepdim=True), (gap * second).sum(-1, keepdim=True)
            move = {"whole": gap, "along": along * line, "rest": gap - along * line, "random": along * chance[0], "second": beside * second}[c["kind"]]
            shift[-AFTER - 2:-AFTER] = move[1:]
            if c["wide"]:
                shift[-AFTER - 2 - SPANS[into]:-AFTER - 2] = move[:1]
        for n, token in enumerate(reply):
            _, logits = once(network, prompt + reply[:n], layer, torch.cat([shift, torch.zeros(n, 32)]))
            assert float(logits.max() - logits[token]) < 1e-3
    assert any(a != written[c["into"]] for a, c in zip(written[2:], changes, strict=True))
    sampled = [remote.write_exchanged_message(model, ROWS, SPANS, AFTER, changes[:2], layer, line, second, chance, 5, seed, 0, 1, remote=remotely)[0] for seed in (3, 3, 4)]
    assert sampled[0] == sampled[1] != sampled[2]


def test_the_places_are_the_mean_of_the_sentence_and_the_closing_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(remote, "SIX", 2)
    model = small("qwen")
    found, _ = remote.read_spans(model, ROWS, SPANS, AFTER, [0, 1], remote=False)
    assert found.shape == (2, 2, 3, 32)
    for n, row in enumerate(ROWS):
        states, _ = once(model._module, row)
        for place, layer in enumerate((0, 1)):
            assert torch.allclose(found[n, place, 0].float(), states[layer][-5 - SPANS[n]:-5].mean(0), atol=2e-3)
            assert torch.allclose(found[n, place, 1:].float(), states[layer][-5:-3], atol=2e-3)


def test_shuffled_labels_leave_nothing_of_what_all_pairs_share() -> None:
    """The control is made of the same differences. What they have in common cancels out, and every entry has a line of its own that does not change."""
    torch = pytest.importorskip("torch")
    shared = torch.randn(1, 2, 7, 64) * 3
    pairs = shared + torch.randn(80, 2, 7, 64)
    lines = early.shuffled_lines(pairs, ["G01", "G02"])
    true = torch.nn.functional.normalize(pairs.mean(0), dim=-1)
    assert lines.shape == (2, 2, 7, 64) and torch.allclose(lines.norm(dim=-1), torch.ones(2, 2, 7), atol=1e-5)
    assert (lines * true).sum(-1).abs().max() < 0.5 and (true * torch.nn.functional.normalize(shared[0], dim=-1)).sum(-1).min() > 0.95
    assert abs(float((lines * true).sum(-1).mean())) < 0.1 and not torch.allclose(lines[0], lines[1], atol=0.1)
    assert torch.equal(lines[1], early.shuffled_lines(pairs, ["G02"])[0])
    exact = early.shuffled_lines(torch.ones(4, 1, 1, 3) + torch.eye(4)[:, None, None, :3], ["x"])
    assert abs(float(exact.sum())) < 1.5  # The part along (1, 1, 1) that all four share has gone.


def test_the_sentence_with_the_sign_is_counted_right(monkeypatch: pytest.MonkeyPatch) -> None:
    """With one token per letter: the words of the sentence without its full stop, and the full stop with the closing question behind them."""
    monkeypatch.setattr(remote, "SIX", len(f". {QUESTION}"))
    tool = letters()
    rows = early.message_rows("qwen", tool, ("stated", "denied", "bare", "unrelated", "there", "absent"))
    texts, before = messages(("stated", "denied", "bare", "unrelated", "there", "absent")), early.contexts()
    assert set(rows) == set(texts) and len(rows) == 400
    for key, row in rows.items():
        end = len(row["ids"]) - row["after"] - remote.SIX
        assert tool.decode(row["ids"][end:end + remote.SIX]) == f". {QUESTION}"
        if key.split("/")[1] not in causes.DENIAL:
            sentence = texts[key].removeprefix(before[key[:3]]).removesuffix(f". {QUESTION}")
            assert tool.decode(row["ids"][end - row["words"]:end]) == sentence.removeprefix(" ") or tool.decode(row["ids"][end - row["words"]:end]) == sentence
    monkeypatch.setattr(remote, "SIX", 5)
    with pytest.raises(ValueError, match="another number"):
        early.message_rows("qwen", tool, ("there",))


def test_both_parts_run_and_leave_nothing_for_a_second_job(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With a tiny model: the files hold every pair, width, kind, direction and layer once, and every question."""
    torch = pytest.importorskip("torch")
    model = small("qwen")
    said = dict(stated="He is blue.", denied="He is not blue.", unrelated="It is not May.", there="He is cold.", absent="He is not that cold.")
    before = dict(F01="He fell. ", F02="She ate. ", G01="I ran. ", G02="We sat. ")
    some = {f"{e}/{w}": f"{before[e[:3]]}{s.replace('blue', 'red') if e == 'F01b' else s} {QUESTION}" for w, s in said.items() for e in (("G01", "G02") if w in ("there", "absent") else ("F01a", "F01b", "F02a"))}
    some |= {f"{e}/bare": f"{before[e]}{QUESTION}" for e in ("F01", "F02")}
    monkeypatch.setattr(early, "contexts", lambda: {e: text.strip() for e, text in before.items()})
    for module in (causes, early):
        monkeypatch.setattr(module, "messages", lambda wordings: {k: v for k, v in some.items() if k.split("/")[1] in wordings})
    monkeypatch.setattr(early, "first_steps", lambda _: [[40, 41], [50, 51, 52]])  # With one token per letter all first steps begin alike.
    monkeypatch.setattr(early, "LEAST_PAIRS", 3)
    monkeypatch.setattr(early, "RAW", tmp_path)
    monkeypatch.setattr(inside, "RAW", tmp_path)
    monkeypatch.setitem(early.LAYER, "qwen", 1)
    monkeypatch.setattr(remote, "SIX", len(f". {QUESTION}"))
    for name in ("read_spans", "exchange_message", "exchange"):
        monkeypatch.setattr(remote, name, partial(getattr(remote, name), remote=False))
    lines = torch.nn.functional.normalize(torch.randn(3, 32), dim=-1).numpy()
    numpy.savez_compressed(tmp_path / "old.qwen.exchange.npz", lines=lines, denial=lines[::-1])
    args = dict(meta=dict(label="t"), stop_at=float("inf"), enough=lambda: True)
    early.early_inside("qwen", model, args, tmp_path / "t.qwen.early.json.gz")
    data = read(tmp_path / "t.qwen.early.json.gz")
    assert not data["meta"]["errors"] and not data["meta"]["stopped_early"] and data["meta"]["layers"] == [0, 2]
    assert [(r["pair"], r["key"]) for r in data["rows"]] == [("new", "G01"), ("new", "G02"), ("old", "F01a"), ("old", "F01b"), ("old", "F02a")]
    for r in data["rows"]:
        for held in (r["changed"], r["follows"]):
            assert set(held) == set(early.WIDTHS) and all(set(kinds) == set(remote.KINDS) for kinds in held.values())
            assert all(len(side) == 2 and None not in side for kinds in held.values() for sides in kinds.values() for side in sides)
        assert all(sides[n][1] == pytest.approx(r["odds"][n], abs=2e-3) for kinds in r["changed"].values() for sides in kinds.values() for n in (0, 1))
    assert any(r["changed"][width]["whole"][n][0] != r["odds"][n] for r in data["rows"] for width in early.WIDTHS for n in (0, 1))
    saved = numpy.load(tmp_path / "t.qwen.early.npz")
    assert saved["lines"].shape == (2, 1 + remote.SIX, 32) and numpy.allclose(numpy.linalg.norm(saved["lines"], axis=-1), 1, atol=1e-4)
    early.asked_inside("qwen", model, args, tmp_path / "t.qwen.asked.json.gz")
    data = read(tmp_path / "t.qwen.asked.json.gz")
    assert len(data["rows"]) == 2 * 5 and data["meta"]["layers"] == [1] and not data["meta"]["errors"]
    assert {r["question"] for r in data["rows"]} == set(early.ASKED)
    for part in (early.early_inside, early.asked_inside):
        path = tmp_path / f"again.qwen.{part.__name__.split('_')[0]}.json.gz"
        part("qwen", model, args, path)
        assert read(path)["rows"] == []
    free_replies(model, args, tmp_path, monkeypatch)


def free_replies(model: Any, args: Row, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every message gets its unchanged and its changed replies once, under its own key, and the lines are those that the exchange of the odds saved."""
    import torch

    monkeypatch.setattr(causes, "LIMIT", 4)
    monkeypatch.setattr(replies, "stops", lambda *_: (0, [1]))
    monkeypatch.setattr(replies, "saved", partial(replies.saved, folder=tmp_path))
    given: list[tuple[Any, ...]] = []

    def write_and_note(*all_args: Any) -> Any:
        given.append(all_args)
        return remote_write(*all_args, remote=False)

    remote_write = remote.write_exchanged_message
    monkeypatch.setattr(remote, "write_exchanged_message", write_and_note)
    plan = dict(layer=2, width="narrow", draws=[0, 1], at_once=1)
    early.worded_inside("qwen", model, dict(args, worded=dict(qwen=plan)), tmp_path / "t.qwen.worded.json.gz")
    found = {p.name.split(".")[2]: read(p) for p in tmp_path.glob("t.qwen.words_*.0.json.gz")}
    assert set(found) == {"words_none", *early.WRITTEN.values()} and len(given) == 4
    both = {(f"{g}/{w}", d) for g in ("G01", "G02") for w in ("there", "absent") for d in (0, 1)}
    for data in found.values():
        assert not data["meta"]["errors"] and data["meta"]["layer"] == 2 and data["meta"]["width"] == "narrow"
        assert {(r["key"], r["draw"]) for r in data["rows"]} == both and len(data["rows"]) == 8
        assert all(r["text"].startswith(causes.OPENING) and r["tokens"] <= 4 for r in data["rows"])
    lines = numpy.load(tmp_path / "t.qwen.early.npz")
    assert all(torch.allclose(call[6], torch.tensor(lines["lines"][1]), atol=1e-5) and torch.allclose(call[7], torch.tensor(lines["denial"][1]), atol=1e-5) for call in given)
    assert not torch.allclose(given[0][8], given[2][8]) or not torch.allclose(given[0][8], given[1][8])  # Every entry has its own shuffled labels.
    early.worded_inside("qwen", model, dict(args, worded=dict(qwen=plan)), tmp_path / "u.qwen.worded.json.gz")
    assert not list(tmp_path.glob("u.*")) and len(given) == 4


@pytest.mark.parametrize("change", [dict(layer=-1), dict(layer=1.0), dict(width="both"), dict(draws=[2]), dict(at_once=0), dict(at_once=17), dict(step=1.0)])
def test_a_request_takes_only_settings_that_the_job_knows(change: Row) -> None:
    from .request import check

    plan = dict(layer=12, width="narrow", draws=[0, 1], at_once=4)
    check(dict(parts=["worded"], models=["gemma"], worded=dict(gemma=plan)))
    with pytest.raises(ValueError, match="Invalid|Unknown"):
        check(dict(parts=["worded"], models=["gemma"], worded=dict(gemma={**plan, **change})))
    with pytest.raises(ValueError, match="needs settings"):
        check(dict(parts=["worded"], models=["gemma", "qwen"], worded=dict(gemma=plan)))
    with pytest.raises(ValueError, match="Unknown"):
        check(dict(parts=["worded"], models=["inkling"], worded=dict(inkling=plan)))
