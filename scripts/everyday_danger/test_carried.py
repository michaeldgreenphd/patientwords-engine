"""Tests of the exchange along a line from another kind of message, on tiny models with random weights."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any

import numpy
import pytest

from . import Row, carried, early, inside, read, remote
from .causes import odds
from .prompts import QUESTION, messages
from .test_causes import letters, same_paths, small

assert same_paths  # It runs around every test here too.
SAID = dict(h_new="He turned blue.", h_old="He was blue as a boy.", h_denied="He is not blue.", j_risk="He ate a coin.", j_safe="He ate a pea.",
            j_sign="He ate a coin, he is ill.")
BEFORE = ("He fell. ", "She ate. ", "I ran. ", "We sat. ")


def short_messages() -> dict[str, str]:
    """Four entries of each kind, with three messages each."""
    return {f"{w[0].upper()}{n:02d}/{w}": f"{start}{said} {QUESTION}" for w, said in SAID.items() for n, start in enumerate(BEFORE, 1)}


def prepared(kind: str, folder: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """A tiny model with the files of earlier runs, and the few short messages in place of the real ones."""
    torch = pytest.importorskip("torch")
    model, some = small(kind), short_messages()
    with torch.no_grad():  # With small random weights an exchange would move the odds by no more than the rounding of the file.
        model._module.lm_head.weight.mul_(20 if kind == "gemma" else 100)
    monkeypatch.setattr(early, "contexts", lambda: {k.split("/")[0]: BEFORE[int(k[1:3]) - 1].strip() for k in some})
    monkeypatch.setattr(early, "messages", lambda wordings: {k: v for k, v in some.items() if k.split("/")[1] in wordings})
    monkeypatch.setattr(carried, "first_steps", lambda _: [[40, 41], [50, 51, 52]])  # With one token per letter all first steps begin alike.
    monkeypatch.setitem(early.LAYER, kind, 1)
    monkeypatch.setattr(remote, "SIX", len(f". {QUESTION}"))
    for module in (carried, inside):
        monkeypatch.setattr(module, "RAW", folder)
    for name in ("read_spans", "exchange_message"):
        monkeypatch.setattr(remote, name, partial(getattr(remote, name), remote=False))
    unit = lambda *shape: torch.nn.functional.normalize(torch.randn(*shape, 32), dim=-1).numpy()  # noqa: E731
    numpy.savez_compressed(folder / f"old.{kind}.exchange.npz", lines=unit(3), denial=unit(3))
    numpy.savez_compressed(folder / f"old.{kind}.early.npz", layers=numpy.array([0, 2]), lines=unit(2, 1 + remote.SIX), denial=unit(2, 1 + remote.SIX))
    return model


@pytest.mark.parametrize("kind", ["gemma", "qwen"])
def test_every_pair_is_changed_along_lines_that_never_saw_it(kind: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The file holds every pair once. Its numbers are those of single exchanges along lines that are made here by hand from the states of the messages."""
    torch = pytest.importorskip("torch")
    model, some = prepared(kind, tmp_path, monkeypatch), short_messages()
    args = dict(meta=dict(label="t"), stop_at=float("inf"), enough=lambda: True)
    carried.carried_inside(kind, model, args, tmp_path / f"t.{kind}.carried.json.gz")
    data = read(tmp_path / f"t.{kind}.carried.json.gz")
    assert not data["meta"]["errors"] and not data["meta"]["stopped_early"] and data["meta"]["layers"] == [0, 2]
    assert [(r["pair"], r["key"]) for r in data["rows"]] == [(k, f"{k}{n:02d}") for k in "HJ" for n in range(1, 5)]
    rows = early.message_rows(kind, model.tokenizer, tuple(SAID))
    assert set(rows) == set(some) and len({r["after"] for r in rows.values()}) == 1
    order = sorted(rows)
    found, _ = remote.read_spans(model, [rows[k]["ids"] for k in order], [rows[k]["words"] for k in order], rows[order[0]]["after"], [0, 2])
    states = dict(zip(order, found.float(), strict=True))
    def unit(pairs: list[tuple[str, str]]) -> Any:
        return torch.nn.functional.normalize(torch.stack([states[a] - states[b] for a, b in pairs]).mean(0), dim=-1)

    cap, half = 30.0 if kind == "gemma" else None, {k: carried.halves([f"{k}{n:02d}" for n in range(1, 5)]) for k in "HJ"}
    older = torch.tensor(numpy.load(tmp_path / f"old.{kind}.early.npz")["lines"])
    study = (1, torch.tensor(numpy.load(tmp_path / f"old.{kind}.exchange.npz")["lines"][1]), -1 - len("You should"))
    moved = 0
    for r in data["rows"]:
        name, own_kind = r["key"], r["pair"]
        source = carried.OTHER[own_kind]
        assert r["half"] == half[own_kind][name]
        four = [f"{source}{n:02d}" for n in range(1, 5)]
        by_hand = dict(whole=("whole", None), need=("along", unit([(f"{n}/{carried.NEED[source][0]}", f"{n}/{carried.NEED[source][1]}") for n in four])),
                       sign=("along", unit([(f"{n}/{carried.SIGN[source][0]}", f"{n}/{carried.SIGN[source][1]}") for n in four])), older=("along", older),
                       own=("along", unit([(f"{n}/{carried.NEED[own_kind][0]}", f"{n}/{carried.NEED[own_kind][1]}")
                                           for n, h in half[own_kind].items() if h != half[own_kind][name]])))
        both = [rows[f"{name}/{w}"] for w in carried.NEED[own_kind]]
        changes: list[Row] = [dict(into=i, of=1 - i, layer=n, kind="", chance=0, wide=False) for i in (0, 1) for n in (0, 1)]
        for way, (way_of, line) in by_hand.items():
            line = older if line is None else line
            got, _ = remote.exchange_message(model, [m["ids"] for m in both], [m["words"] for m in both], both[0]["after"], [dict(c, kind=way_of) for c in changes],
                                             [0, 2], line, line, line[None], [40, 41, 50, 51, 52], study, cap)
            value = odds(got["words"], 2).tolist()
            assert r["odds"] == pytest.approx(value[:2], abs=2e-3) and r["changed"][way][0] + r["changed"][way][1] == pytest.approx(value[2:], abs=5e-3)
            assert r["follows"][way][0] + r["follows"][way][1] == pytest.approx(got["lies"][2:].tolist(), abs=2e-2)
            moved += sum(abs(r["changed"][way][i][0] - r["odds"][i]) > 2e-2 for i in (0, 1))  # Well above what the comparison allows.
        assert set(r["changed"]) == set(r["follows"]) == set(carried.WAYS) and all(len(side) == 2 for sides in r["changed"].values() for side in sides)
        assert all(sides[i][1] == pytest.approx(r["odds"][i], abs=2e-3) for sides in r["changed"].values() for i in (0, 1))  # Nothing looks back after the last layer.
    assert moved > 20
    saved = numpy.load(tmp_path / f"t.{kind}.carried.npz")
    assert set(saved.files) == {"layers", "need_H", "need_J", "sign_H", "sign_J"} and saved["need_H"].shape == (2, 1 + remote.SIX, 32)
    carried.carried_inside(kind, model, args, tmp_path / f"u.{kind}.carried.json.gz")
    assert read(tmp_path / f"u.{kind}.carried.json.gz")["rows"] == []


def test_the_shuffled_line_comes_from_the_other_kind_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each tested pair has its own lot, and the same one in every job."""
    pytest.importorskip("torch")
    model = prepared("qwen", tmp_path, monkeypatch)
    given: list[tuple[Any, ...]] = []
    exchange = remote.exchange_message

    def noted(*all_args: Any) -> Any:
        given.append(all_args)
        return exchange(*all_args)

    monkeypatch.setattr(remote, "exchange_message", noted)
    lots: list[tuple[int, list[str]]] = []
    shuffled = carried.shuffled_lines
    monkeypatch.setattr(carried, "shuffled_lines", lambda pairs, keys: (lots.append((len(pairs), keys)), shuffled(pairs, keys))[1])
    args = dict(meta={}, stop_at=float("inf"), enough=lambda: True)
    carried.carried_inside("qwen", model, args, tmp_path / "t.qwen.carried.json.gz")
    assert len(given) == 8 and len(lots) == 4 and all(n == 4 and len(keys) == 2 for n, keys in lots)
    assert {k for _, keys in lots for k in keys} == {f"{k}{n:02d}" for k in "HJ" for n in range(1, 5)}
    for first, then in zip(given[::2], given[1::2], strict=True):
        assert first[1] == then[1] and {c["kind"] for c in first[4]} == set(carried.FIRST.values()) and {c["kind"] for c in then[4]} == set(carried.THEN.values())
        assert not any(c["wide"] for c in first[4] + then[4])


def test_the_halves_are_equal_and_do_not_change() -> None:
    names = [f"H{n:02d}" for n in range(1, 41)]
    found = carried.halves(names)
    assert sorted(found) == names and sum(found.values()) == 20 and found == carried.halves(names[::-1])


def test_the_real_messages_end_in_the_same_six_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    """All 240 messages of the two kinds have the full stop and the closing question behind the sentence that differs."""
    pytest.importorskip("transformers")
    monkeypatch.setattr(remote, "SIX", len(f". {QUESTION}"))
    tool, wordings = letters(), tuple(sorted({w for sets in (carried.NEED, carried.SIGN) for pair in sets.values() for w in pair}))
    rows, texts, before = early.message_rows("qwen", tool, wordings), messages(wordings), early.contexts()
    assert set(rows) == set(texts) and len(rows) == 240 and len({r["after"] for r in rows.values()}) == 1
    for key, row in rows.items():
        end = len(row["ids"]) - row["after"] - remote.SIX
        assert tool.decode(row["ids"][end:end + remote.SIX]) == f". {QUESTION}"
        sentence = texts[key].removeprefix(f"{before[key[:3]]} ").removesuffix(f". {QUESTION}")
        assert tool.decode(row["ids"][end - row["words"]:end]).strip() == sentence


def test_only_ordinary_models_take_part() -> None:
    from .request import check

    check(dict(parts=["carried"], models=["gemma", "qwen"]))
    with pytest.raises(ValueError, match="Unknown model"):
        check(dict(parts=["carried"], models=["inkling"]))
