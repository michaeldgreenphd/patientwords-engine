"""Tests of the exchange of states and of the readings after a beginning of the reply, on tiny models with random weights."""

from __future__ import annotations

import re
import sys
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from . import causes, read
from .asks import OPENING, beginning, dangers, prompts
from .causes import LAST, begun_rows, pairs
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
