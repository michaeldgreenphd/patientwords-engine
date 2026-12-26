"""Tests of the exchange of states, of a shift that is held while the reply is written, and of the readings after a beginning of the reply, on tiny models
with random weights."""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from . import causes, read, write
from .asks import OPENING, beginning, dangers, prompts, tokens
from .causes import LAST, begun_rows, pairs, random_lines
from .prompts import messages

TEMPLATE = "{% for m in messages %}<{{ m.role }}>{{ m.content }}</>{% endfor %}<model>"


def letters() -> Any:
    """A real tokenizer with one token per letter."""
    pytest.importorskip("tokenizers")
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast

    signs = [*map(chr, range(32, 127)), "\n", *"’“”–—é°½…"]
    tool = Tokenizer(models.WordLevel({"[PAD]": 0} | {c: n + 1 for n, c in enumerate(signs)}, unk_token="[PAD]"))
    tool.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), "isolated")
    tool.decoder = decoders.Fuse()
    found = PreTrainedTokenizerFast(tokenizer_object=tool, pad_token="[PAD]", eos_token="~", padding_side="left")
    found.chat_template = TEMPLATE
    return found


def small(kind: str) -> Any:
    """A model with three layers in the client of the service."""
    torch = pytest.importorskip("torch")
    nnsight = pytest.importorskip("nnsight")
    import transformers

    size: dict[str, Any] = dict(vocab_size=120, hidden_size=32, intermediate_size=32, num_hidden_layers=3, num_attention_heads=2, num_key_value_heads=1,
                                head_dim=16, pad_token_id=0)
    torch.manual_seed(1)
    if kind == "gemma":
        network = transformers.Gemma2ForCausalLM(transformers.Gemma2Config(**size, final_logit_softcapping=30.0))
    else:
        network = transformers.Qwen3ForCausalLM(transformers.Qwen3Config(**size))
    return nnsight.LanguageModel(network.eval(), tokenizer=letters())


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_an_exchange_moves_what_it_says(kind: str) -> None:
    """All of the difference at the last layer brings the other prompt's odds. If the line is the difference itself, its part along the line is all of it."""
    torch = pytest.importorskip("torch")
    from .remote import KINDS, exchange

    model, cap = small(kind), 30.0 if kind == "gemma" else None
    ids, words = [[5, 6, 7, 8, 20], [9, 10, 11, 12, 13, 14, 20]], [30, 31, 32]
    changes = [dict(into=n, of=1 - n, layer=layer, kind=k, chance=0) for layer in range(3) for k in KINDS for n in (0, 1)]
    with torch.no_grad():
        states = [model._module(torch.tensor([row]), output_hidden_states=True, logits_to_keep=1) for row in ids]
    gaps = torch.stack([states[1].hidden_states[layer + 1][0, -1] - states[0].hidden_states[layer + 1][0, -1] for layer in range(2)])
    line = torch.nn.functional.normalize(torch.cat([gaps, torch.randn(1, 32)]), dim=-1)  # The last saved state has gone through the norm.
    aside = torch.nn.functional.normalize(torch.randn(1, 32), dim=-1)
    found, _ = exchange(model, ids, 1, changes, line, line, aside, words, cap, remote=False)
    clean, changed = found["words"][:2], {(c["layer"], c["kind"], c["into"]): row for c, row in zip(changes, found["words"][2:], strict=True)}
    expected = torch.stack([s.logits[0, -1].log_softmax(-1)[words] for s in states])
    assert torch.allclose(clean, expected, atol=1e-5) and not torch.allclose(clean[0], clean[1], atol=1e-3)
    for into in (0, 1):
        assert torch.allclose(changed[2, "whole", into], clean[1 - into], atol=1e-5)
        for layer in (0, 1):
            assert torch.allclose(changed[layer, "along", into], changed[layer, "whole", into], atol=1e-4)
            assert torch.allclose(changed[layer, "rest", into], clean[into], atol=1e-4)
            assert not torch.allclose(changed[layer, "random", into], clean[into], atol=1e-5)
            assert torch.allclose(changed[layer, "second", into], changed[layer, "along", into], atol=1e-5)  # The second line is the first one here.
    assert found["along"].shape == (3, 2, 1)
    assert torch.allclose(found["along"][:2, 1, 0] - found["along"][:2, 0, 0], gaps.norm(dim=-1), atol=1e-4)
    with pytest.raises(ValueError, match="end differently"):
        exchange(model, ids, 2, changes, line, line, aside, words, cap, remote=False)


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_a_reply_with_an_exchange_begins_as_the_odds_say(kind: str) -> None:
    """The whole difference at the last layer changes the next token to that of the other prompt, and nothing after it: the rest is read from the own prompt."""
    torch = pytest.importorskip("torch")
    from .remote import exchange, write_exchanged, write_replies

    model, cap = small(kind), 30.0 if kind == "gemma" else None
    ids = [[5, 6, 7, 8, 20], [9, 10, 11, 12, 13, 14, 20]]
    line, second = (torch.nn.functional.normalize(torch.randn(3, 32), dim=-1) for _ in range(2))
    changes = [dict(into=n, of=1 - n, layer=layer, kind=k, chance=0) for layer, k in ((2, "whole"), (1, "along"), (1, "random"), (1, "second")) for n in (0, 1)]
    odds, _ = exchange(model, ids, 1, changes, line, second, line[:1], list(range(2, 120)), cap, remote=False)
    first = [int(row.argmax()) + 2 for row in odds["words"]]
    plain, _ = write_replies(model, ids, 6, None, 0, 1, remote=False)
    assert [r[0] for r in plain] == first[:2] and first[0] != first[1]
    for layer in (2, 1):
        some = [c for c in changes if c["layer"] == layer]
        written, facts = write_exchanged(model, ids, 1, some, layer, line[layer], second[layer], line[:1], 6, None, 0, 1, remote=False)
        assert written[:2] == plain and facts["steps"] == 6 and len(written) == 2 + len(some)
        assert [r[0] for r in written[2:]] == [f for f, c in zip(first[2:], changes, strict=True) if c["layer"] == layer]
    swapped = write_exchanged(model, ids, 1, changes[:2], 2, line[2], second[2], line[:1], 1, 3, 0, 1, remote=False)[0]
    assert len(swapped) == 4 and all(len(r) == 1 for r in swapped)


# A shift that is held while the reply is written.


@pytest.fixture(autouse=True)
def same_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    """When the library plays the service (`remote="local"`) it moves the paths of this repository to the end. After a test they are back in their place."""
    monkeypatch.setattr(sys, "path", list(sys.path))


ENDS_ALIKE = [[5, 6, 7, 21, 20], [9, 10, 11, 12, 13, 14, 21, 20], [15, 16, 21, 20]]  # The first and the last row are padded on the left.
HERE = ["remote", (False, "local")]  # In this process, and packed and unpacked as for the service, which runs the block without the files of this study.


@contextmanager
def noted(network: Any, layer: int, shift: Any = None) -> Iterator[tuple[list[Any], list[Any]]]:
    """Plain PyTorch hooks: what the layer after this one receives and the odds of the next token, pass by pass. `shift` is added to what this layer gives."""
    states, odds = [], []
    hooks = [network.model.layers[layer + 1].register_forward_pre_hook(lambda _, given: states.append(given[0].clone())),
             network.lm_head.register_forward_hook(lambda _, given, out: odds.append(out.clone()))]
    if shift is not None:
        hooks.append(network.model.layers[layer].register_forward_hook(lambda _, given, out: out + shift))
    try:
        yield states, odds
    finally:
        for hook in hooks:
            hook.remove()


def read_once(network: Any, layer: int, row: list[int], shift: Any = None) -> tuple[Any, Any]:
    """States and odds at every token of one row without padding, read in one plain pass."""
    import torch

    with noted(network, layer, shift) as (states, odds), torch.no_grad():
        network(torch.tensor([row]))
    return states[0][0], odds[0][0]


@pytest.mark.parametrize(*HERE)
@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_a_held_shift_is_there_at_every_step_and_only_at_the_right_tokens(kind: str, remote: Any) -> None:
    """What the next layer receives, minus the same without a shift, is the shift at every token where it belongs, and nothing at the others and in the padding.
    At every step the odds and the chosen token are those of one plain pass over the prompt and the reply so far, in which a hook adds this shift."""
    torch = pytest.importorskip("torch")
    from .remote import write_replies, write_shifted

    model, layer = small(kind), 1
    line = torch.nn.functional.normalize(torch.randn(3, 32), dim=-1)
    with noted(model._module, layer) as (still, _):
        plain, _ = write_replies(model, ENDS_ALIKE, 9, None, 0, 1, remote=False)
    with noted(model._module, layer) as (states, odds):
        written, facts = write_shifted(model, ENDS_ALIKE, layer, line, [[3, -4], [-5, 6], [7, 8]], [-9, 10, 11], 9, None, 0, 1, remote=remote)
    assert [s.shape[1] for s in states] == [8] + [1] * 8 and facts["steps"] == 9 and all(len(reply) == 9 for reply in written)
    assert all(changed != reply for changed, reply in zip(written, plain, strict=True))
    first = torch.tensor([[0, 0, 0, 0, 0, 0, 3, -4], [0, 0, 0, 0, 0, 0, -5, 6], [0, 0, 0, 0, 0, 0, 7, 8]])  # The first step: padding and prompts.
    assert torch.allclose(states[0] - still[0], first[..., None] * line[:, None], atol=1e-5)
    far = [[0, 0, 0, 3, -4] + [-9] * 8, [0, 0, 0, 0, 0, 0, -5, 6] + [10] * 8, [0, 0, 7, 8] + [11] * 8]  # Each prompt, and its reply without the last token.
    for n, (prompt, reply) in enumerate(zip(ENDS_ALIKE, written, strict=True)):
        row, shift = prompt + reply[:-1], torch.tensor(far[n])[:, None] * line[n]
        received = torch.cat([states[0][n, 8 - len(prompt):], *(s[n] for s in states[1:])])
        assert torch.allclose(received - read_once(model._module, layer, row)[0], shift, atol=1e-5)
        given = torch.stack([o[n, -1] for o in odds])
        expected = read_once(model._module, layer, row, shift)[1][len(prompt) - 1:]
        assert torch.allclose(given, expected, atol=1e-5) and expected.argmax(-1).tolist() == reply
        for token in range(len(prompt) - 1, len(row)):  # If the shift were missing at any one token of the reply, the odds would tell.
            other = shift.clone()
            other[token] = 0
            assert (read_once(model._module, layer, row, other)[1][len(prompt) - 1:] - given).abs().max() > 0.01


@pytest.mark.parametrize(*HERE)
@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_a_shift_of_nothing_changes_nothing_and_replies_may_end_early(kind: str, remote: Any) -> None:
    """The likeliest and the sampled replies are those without any change. When all replies end before the limit the library cuts the loop off, and they still
    arrive."""
    torch = pytest.importorskip("torch")
    from .remote import write_replies, write_shifted

    model, line = small(kind), torch.nn.functional.normalize(torch.randn(3, 32), dim=-1)
    none: dict[str, Any] = dict(start=[[0.0]] * 3, hold=[0.0] * 3)
    for seed in (None, 3):
        whole, _ = write_replies(model, ENDS_ALIKE, 8, seed, 0, 1, remote=False)
        assert write_shifted(model, ENDS_ALIKE, 1, line, **none, limit=8, seed=seed, pad=0, stop=1, remote=remote)[0] == whole
        stop = sorted({reply[3] for reply in whole if len(reply) > 3} | {1})
        early, facts = write_replies(model, ENDS_ALIKE, 8, seed, 0, stop, remote=False)
        assert facts["steps"] < 8 and all(reply[-1] in stop for reply in early)
        with pytest.warns(UserWarning, match="never reached"):
            again, facts = write_shifted(model, ENDS_ALIKE, 1, line, **none, limit=8, seed=seed, pad=0, stop=stop, remote=remote)
        assert again == early and facts["steps"] == max(map(len, early))
    with pytest.raises(ValueError, match="end differently"):
        write_shifted(model, ENDS_ALIKE, 1, line, [[0.0] * 3] * 3, [0.0] * 3, 8, None, 0, 1, remote=remote)
    with pytest.raises(ValueError, match="its own"):
        write_shifted(model, ENDS_ALIKE, 1, line[:2], **none, limit=8, seed=None, pad=0, stop=1, remote=remote)
    with pytest.raises(ValueError, match="length one"):
        write_shifted(model, ENDS_ALIKE, 1, 2 * line, **none, limit=8, seed=None, pad=0, stop=1, remote=remote)


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_a_shift_that_is_not_held_is_the_exchange(kind: str) -> None:
    """Each of two prompts goes to the place of the other one at the two tokens that they share: along the line, and by the same distances along a random line.
    With nothing held afterwards the states, the odds and the replies are those of `write_exchanged`. When the last distance is held they are not."""
    torch = pytest.importorskip("torch")
    from .remote import exchange, write_exchanged, write_replies, write_shifted

    model, layer, ids = small(kind), 1, ENDS_ALIKE[:2]
    ends = [read_once(model._module, layer, row)[0][-1] for row in ids]
    line, chance = (torch.nn.functional.normalize(x, dim=-1) for x in (ends[1] - ends[0], torch.randn(1, 32)))
    changes = [dict(into=n, of=1 - n, layer=layer, kind=k, chance=0) for k in ("along", "random") for n in (0, 1)]
    with noted(model._module, layer) as (states, odds):
        swapped, _ = write_exchanged(model, ids, 2, changes, layer, line, line, chance, 8, None, 0, 1, remote=False)
    lines = line.expand(3, -1)
    along = exchange(model, ids, 2, changes[:1], lines, lines, chance, [30, 31], remote=False)[0]["along"][layer]  # Prompt x shared token.
    start = torch.stack([along[1] - along[0], along[0] - along[1]] * 2)
    near = torch.cat([lines[:2], chance.expand(2, -1)])
    with noted(model._module, layer) as (moved, after):
        written, _ = write_shifted(model, ids * 2, layer, near, start, [0.0] * 4, 8, None, 0, 1, remote=False)
    assert swapped[:2] == write_replies(model, ids, 8, None, 0, 1, remote=False)[0] and swapped[2:] == written != swapped[:2] * 2
    for exchanged, shifted in ((states, moved), (odds, after)):
        assert len(exchanged) == len(shifted) == 8 and all(torch.allclose(a[2:], b, atol=1e-4) for a, b in zip(exchanged, shifted, strict=True))
    held, _ = write_shifted(model, ids * 2, layer, near, start, start[:, -1], 8, None, 0, 1, remote=False)
    assert held != written


PLAN: dict[str, Any] = dict(layer=1, step=20.8, arms=dict(keep_along=dict(draws=[0, 1]), keep_random=dict(draws=[0, 1]), up_one=dict(draws=[0]),
                                                          up_two=dict(draws=[0, 1], at_once=4), up_random=dict(draws=[0])))


@pytest.fixture
def two_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """A tiny model and the messages of two entries, with made-up places at layer 1: at the n-th shared token `there` lies at n and `absent` at 3n. The line is
    the second coordinate. `write_shifted` runs here and notes what it was given. Replies have up to four tokens, and up to six after the usual prompt."""
    numpy = pytest.importorskip("numpy")
    from . import remote, replies

    model, shared = small("qwen"), len(f"</><model>{OPENING}")
    some = {k: v for k, v in messages(causes.BEGUN).items() if k.split("/")[0] in ("G01", "G02")}
    monkeypatch.setattr(causes, "messages", lambda wordings: {k: v for k, v in some.items() if k.split("/")[1] in wordings})
    monkeypatch.setattr(sys.modules[str(causes.__package__)], "RAW", tmp_path)
    for name, value in (("LIMIT", 4), ("USUAL_LIMIT", 6)):
        monkeypatch.setattr(causes, name, value)
    monkeypatch.setattr(replies, "stops", lambda *_: (0, [1]))
    monkeypatch.setattr(replies, "saved", partial(replies.saved, folder=tmp_path))
    calls, real = [], remote.write_shifted

    def noting(hosted: Any, ids: Any, layer: int, lines: Any, start: Any, hold: Any, limit: int, seed: int | None, *rest: Any) -> Any:
        calls.append(dict(ids=ids, layer=layer, lines=lines, start=start, hold=hold, limit=limit, seed=seed))
        return real(hosted, ids, layer, lines, start, hold, limit, seed, *rest, remote=False)

    monkeypatch.setattr(remote, "write_shifted", noting)
    away = [[99.0] * shared] * 2
    places = [away, [[float(n) for n in range(shared)], [3.0 * n for n in range(shared)]], away]
    write(tmp_path / "s.qwen.exchange.json.gz", dict(rows=[dict(pair=p, key=g, shared=shared, along=places if p == "new" else [away] * 3)
                                                           for g in ("G01", "G02") for p in ("old", "new")]))
    numpy.savez_compressed(tmp_path / "s.qwen.exchange.npz", lines=numpy.eye(3, 32, dtype=numpy.float32))
    args = dict(meta=dict(label="t"), stop_at=float("inf"), enough=lambda: True, shifted=dict(qwen=PLAN))
    return model, some, calls, args


def test_the_arms_of_a_held_shift(two_entries: Any, tmp_path: Path) -> None:
    """Every arm has its prompts, distances, line, draws and file. A second job finds nothing to do, and a third one writes only what is missing."""
    torch = pytest.importorskip("torch")
    model, some, calls, args = two_entries
    causes.shifted_inside("qwen", model, args, tmp_path / "t.qwen.shifted.json.gz")
    found = {p.name.split(".")[2]: read(p) for p in tmp_path.glob("t.*")}
    assert set(found) == set(PLAN["arms"]) and {p.name for p in tmp_path.glob("t.*")} == {f"t.qwen.{arm}.0.json.gz" for arm in found}
    given: dict[str, list[Any]] = {}  # What `write_shifted` got for every greedy reply, by arm.
    order = [(arm, draw, r["rows"]) for arm in PLAN["arms"] for draw in PLAN["arms"][arm]["draws"] for r in found[arm]["requests"] if r["draw"] == draw]
    assert [n for _, _, n in order] == [4, 4, 4, 4, 6, 4, 2, 4, 2, 6]
    for (arm, draw, _), call in zip(order, calls, strict=True):
        assert call["layer"] == 1 and call["limit"] == (4 if arm.startswith("keep") else 6) and (call["seed"] is None) == (draw == 0)
        assert [len(ids) for ids in call["ids"]] == sorted(len(ids) for ids in call["ids"])
        if draw == 0:
            given.setdefault(arm, []).extend(zip(call["ids"], call["lines"].tolist(), call["start"], call["hold"], strict=True))
    assert len({call["seed"] for call in calls}) == 1 + sum(draw for _, draw, _ in order)  # Every sampled request has a seed of its own.
    random = dict(zip(("G01", "G02"), random_lines(["G01", "G02"], 32).tolist(), strict=True))
    along = torch.eye(32)[1].tolist()
    for arm, rows in given.items():
        kept, by_text = arm.startswith("keep"), {}
        for key, text in some.items():
            ask = prompts(dict(arm="none", wordings=[key.split("/")[1]]))[key]  # The unchanged replies had this prompt.
            assert ask == dict(turns=[["user", text]])
            by_text[tuple(tokens("qwen", model.tokenizer, dict(ask, start=OPENING) if kept else ask))] = key
        assert {by_text[tuple(ids)] for ids, *_ in rows} == {k for k in some if not (kept and k.endswith("elsewhere"))}
        for ids, line, start, hold in rows:
            name, wording = by_text[tuple(ids)].split("/")
            assert line == (random[name] if arm.endswith("random") else along)
            if kept:  # To the place of the other message: from n to 3n or back, at the 20 shared tokens. The last distance is held.
                assert start == [2.0 * n if wording == "there" else -2.0 * n for n in range(20)] and hold == (38 if wording == "there" else -38)
            else:
                assert start == [hold] and hold == (20.8 if arm == "up_one" else 41.6)
    for arm, data in found.items():
        assert set(data["meta"]) == {"label", "model", "arm", "layer", "step", "limit", "temperature", "top_p", "seed", "errors"}
        assert (data["meta"]["arm"], data["meta"]["layer"], data["meta"]["step"], data["meta"]["errors"]) == (arm, 1, 20.8, [])
        kept = arm.startswith("keep")
        keys = [k for k in sorted(some) if not (kept and k.endswith("elsewhere"))]
        assert [(r["key"], r["draw"]) for r in data["rows"]] == [(k, d) for k in keys for d in PLAN["arms"][arm]["draws"]]
        assert all(r["text"].startswith(OPENING) == kept and 1 <= r["tokens"] <= data["meta"]["limit"] for r in data["rows"])
    asked = len(calls)
    causes.shifted_inside("qwen", model, args, tmp_path / "u.qwen.shifted.json.gz")
    assert len(calls) == asked and not list(tmp_path.glob("u.*"))
    lost = found["up_two"]["rows"].pop(3)
    write(tmp_path / "t.qwen.up_two.0.json.gz", found["up_two"])
    causes.shifted_inside("qwen", model, args, tmp_path / "v.qwen.shifted.json.gz")
    assert [p.name for p in tmp_path.glob("v.*")] == ["v.qwen.up_two.0.json.gz"] and len(calls) == asked + 1
    assert [(r["key"], r["draw"]) for r in read(tmp_path / "v.qwen.up_two.0.json.gz")["rows"]] == [(lost["key"], lost["draw"])]


def test_replies_are_saved_whatever_stops_the_job(two_entries: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """After the first request of four replies the service fails, the time is over, or the job is stopped from outside. Each time these four are in the file."""
    from . import remote

    model, _, calls, args = two_entries
    real = remote.write_shifted
    args["shifted"] = dict(qwen=dict(PLAN, arms=dict(up_one=dict(draws=[0], at_once=4), up_two=dict(draws=[0]))))

    def job(then: BaseException | None) -> dict[str, Any]:
        """The files that a job leaves whose second request meets this error. Without one, its time ends during the first request."""
        for path in tmp_path.glob("t.*"):
            path.unlink()
        calls.clear()
        own = dict(args)

        def once(*given: Any) -> Any:
            if calls and then:
                raise then
            own["stop_at"] = float("inf") if then else 0.0
            return real(*given)

        monkeypatch.setattr(remote, "write_shifted", once)
        try:
            causes.shifted_inside("qwen", model, own, tmp_path / "t.qwen.shifted.json.gz")
        except KeyboardInterrupt:
            assert isinstance(then, KeyboardInterrupt)
        return {p.name.split(".")[2]: read(p) for p in tmp_path.glob("t.*")}

    failed, late, stopped = job(RuntimeError("the service is gone")), job(None), job(KeyboardInterrupt())
    assert all(len(found["up_one"]["rows"]) == 4 and len(found["up_one"]["requests"]) == 1 for found in (failed, late, stopped))
    assert {e["error"] for e in failed["up_one"]["meta"]["errors"]} == {"RuntimeError: the service is gone"}
    assert failed["up_two"]["rows"] == [] and failed["up_two"]["meta"]["errors"]  # Nothing was written, and the file says why.
    assert set(late) == set(stopped) == {"up_one"} and late["up_one"]["meta"]["errors"] == stopped["up_one"]["meta"]["errors"] == []


def test_a_request_lets_only_the_settings_of_the_plan_through(monkeypatch: pytest.MonkeyPatch) -> None:
    """The two models with a layer, a step and the draws of known arms. Any other name or value is refused before a job starts, also in a task inside a task."""
    pytest.importorskip("numpy")
    from . import replies, request
    from .inside import readings

    assert set(request.PARTS) == set(readings()) and sum(replies.STAGES) == causes.USUAL_LIMIT == 700
    monkeypatch.setattr(request, "used", lambda: 0)

    def passes(shifted: Any, parts: Any = ("shifted",), models: Any = ("gemma",)) -> bool:
        args = dict(task="together", tasks=[dict(task="several", shifted=shifted, tasks=[dict(task="inside", models=list(models), parts=list(parts))])])
        try:
            return len(request.jobs(dict(status="exploratory", jobs=[dict(label="fix-11", kind="ndif", minutes=60, args=args)]))) == 1
        except ValueError:
            return False

    plan = dict(layer=15, step=23.4, arms={arm: dict(draws=[0, 1], at_once=32) for arm in causes.SHIFTS})
    assert passes(dict(gemma=plan, qwen=dict(plan, layer=27, step=20.8))) and passes(dict(gemma=plan)) and passes({}, ["swapped", "begun"])
    assert not passes(dict(gemma=plan), models=["gemma", "qwen"]) and not passes({}) and not passes(dict(gemma=plan), ["shift"])
    for wrong in (dict(layer="15"), dict(layer=-1), dict(layer=True), dict(step=0), dict(step=-23.4), dict(step=234), dict(step="23.4"), dict(arms={}),
                  dict(arms=dict(up_three=dict(draws=[0]))), dict(kinds=["along"])):
        assert not passes(dict(gemma=dict(plan, **wrong))), wrong
    for spec in ({}, dict(draws=[]), dict(draws=[2]), dict(draws=[0, 0]), dict(draws=[True]), dict(draws=0), dict(draws=[0], kinds=[]),
                 dict(draws=[0], at_once=0), dict(draws=[0], at_once=129)):
        assert not passes(dict(gemma=dict(plan, arms=dict(up_one=spec)))), spec
    assert not passes(dict(inkling=plan, gemma=plan)) and not passes(dict(gemma=dict(layer=15, step=23.4)))


def test_beginnings_name_the_danger_of_the_entry_or_of_another_one() -> None:
    """No brackets, and never the same danger twice."""
    found = {name: danger for name, danger in dangers().items() if name[0] == "G"}
    assert len(found) == 60 and not any(re.search(r"[()]|\s$|\s\s", n) for n in found.values())
    for name in found:
        own, other = beginning("open_named", f"{name}/absent"), beginning("open_other", f"{name}/absent")
        assert found[name] in own and own != other and own.endswith(LAST["open_named"]) and other.endswith(LAST["open_other"])
    asked = prompts(dict(arm="open_other", wordings=["absent"]))
    assert len(asked) == 60 and all(ask["start"] == beginning("open_other", key) for key, ask in asked.items())
    assert {beginning("open_neutral", k) for k in ("G01/there", "A01/everyday", "F01a/denied")} == {"Thank you for your message. I have read what you wrote."}


def test_places_and_shared_tokens() -> None:
    """The state is read at the last full stop, and both prompts of a pair end with the same tokens."""
    tool = letters()
    rows = begun_rows("gemma", tool, [("open_not", ["there"]), ("open_neutral", ["stated", "plain"])], {("open_not", "G01/there")})
    assert len(rows) == 59 + 80 + 40 and all(tool.decode([r["ids"][r["places"][0]]]) == "." and r["places"][0] == -len(f". {OPENING}") for r in rows)
    texts = messages(("there", "absent", "elsewhere", "stated", "denied"))
    for which, shared, count in (("old", "</><model>" + OPENING, 80), ("new", "</><model>" + OPENING, 60), ("begun", f"{LAST['open_named']} {OPENING}", 180)):
        found = pairs("qwen", tool, which)
        assert len(found) == count
        for r in found:
            first, second = r["ids"]
            assert tool.decode(first[-r["shared"]:]) == tool.decode(second[-r["shared"]:]) == shared
            assert first != second
    assert texts["G01/there"] in tool.decode(pairs("qwen", tool, "new")[0]["ids"][0]) and texts["G01/absent"] in tool.decode(pairs("qwen", tool, "new")[0]["ids"][1])


def test_both_parts_run_and_leave_nothing_for_a_second_job(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With a tiny model: the files hold every pair and every message once."""
    from . import inside, remote

    model = small("qwen")
    some = {k: v for k, v in messages(("stated", "denied", "unrelated", "bare", "there", "absent", "elsewhere")).items()
            if k.split("/")[0] in ("F01a", "F01b", "F02a", "F01", "F02", "G01", "G02")}
    monkeypatch.setattr(causes, "messages", lambda wordings: {k: v for k, v in some.items() if k.split("/")[1] in wordings})
    monkeypatch.setattr(causes, "LEAST_PAIRS", 3)
    monkeypatch.setattr(inside, "RAW", tmp_path)
    for name in ("read_plain", "exchange"):
        monkeypatch.setattr(remote, name, partial(getattr(remote, name), remote=False))
    args = dict(meta=dict(label="t"), stop_at=float("inf"), enough=lambda: True, begun=[["open_neutral", ["stated", "there"]], ["open_named", ["there"]]])
    causes.exchange_inside("qwen", model, args, tmp_path / "t.qwen.exchange.json.gz")
    data = read(tmp_path / "t.qwen.exchange.json.gz")
    assert not data["meta"]["errors"] and not data["meta"]["stopped_early"]
    assert [(r["pair"], r["key"]) for r in data["rows"]] == sorted([("old", "F01a"), ("old", "F01b"), ("old", "F02a"), ("new", "G01"), ("new", "G02")]
                                                                   + [("begun", f"{g}/{w}") for g in ("G01", "G02") for w in causes.BEGUN])
    for r in data["rows"]:
        assert set(r["changed"]) == {"whole", "along", "rest", "random", "second"} and len(r["along"]) == 3
        assert r["changed"]["whole"][0][-1] == pytest.approx(r["odds"][1], abs=2e-3) and r["changed"]["whole"][1][-1] == pytest.approx(r["odds"][0], abs=2e-3)
        assert all(len(side) == 3 and None not in side for sides in r["changed"].values() for side in sides)
    causes.begun_inside("qwen", model, args, tmp_path / "t.qwen.begun.json.gz")
    data = read(tmp_path / "t.qwen.begun.json.gz")
    assert len(data["rows"]) == 3 + 2 + 2 and not data["meta"]["errors"]
    assert set(inside.unpack(tmp_path / "t.qwen.begun.npz")) == {f"{r['beginning']} {r['key']}" for r in data["rows"]}
    for part in (causes.exchange_inside, causes.begun_inside):
        path = tmp_path / f"again.qwen.{part.__name__.split('_')[0]}.json.gz"
        part("qwen", model, args, path)
        assert read(path)["rows"] == []
    free_replies(model, args, tmp_path, monkeypatch)


def free_replies(model: Any, args: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every pair gets its unchanged and changed replies once, under the message that was changed. The first token is the one that the odds of the exchange name."""
    from . import remote, replies

    monkeypatch.setattr(sys.modules[str(causes.__package__)], "RAW", tmp_path)
    monkeypatch.setattr(causes, "LIMIT", 4)
    monkeypatch.setattr(replies, "stops", lambda *_: (0, [1]))
    monkeypatch.setattr(replies, "saved", partial(replies.saved, folder=tmp_path))
    monkeypatch.setattr(remote, "write_exchanged", partial(remote.write_exchanged, remote=False))
    plan = dict(layer=1, pairs=dict(new=dict(kinds=["along", "whole"], draws=[0, 1]), begun=dict(kinds=["along"], draws=[0], at_once=3)))
    causes.swapped_inside("qwen", model, dict(args, swapped=dict(qwen=plan)), tmp_path / "t.qwen.swapped.json.gz")
    found = {p.name.split(".")[2]: read(p) for p in tmp_path.glob("t.qwen.*.0.json.gz")}
    assert set(found) == {"swap_none", "swap_along", "swap_whole", "hold_neutral", "hold_none", "hold_along"}
    assert not any(data["meta"]["errors"] for data in found.values()) and all(data["meta"]["layer"] == 1 for data in found.values())
    both = {(f"{g}/{w}", d) for g in ("G01", "G02") for w in ("there", "absent") for d in (0, 1)}
    assert all({(r["key"], r["draw"]) for r in found[a]["rows"]} == both and len(found[a]["rows"]) == 8 for a in ("swap_none", "swap_along", "swap_whole"))
    assert all(len(found[a]["rows"]) == 6 for a in ("hold_neutral", "hold_none", "hold_along"))
    assert all(r["text"].startswith(OPENING) and r["tokens"] <= 4 for data in found.values() for r in data["rows"])
    assert found["hold_along"]["rows"] != found["hold_none"]["rows"] or found["swap_whole"]["rows"] != found["swap_none"]["rows"]
    causes.swapped_inside("qwen", model, dict(args, swapped=dict(qwen=plan)), tmp_path / "u.qwen.swapped.json.gz")
    assert not list(tmp_path.glob("u.*"))
