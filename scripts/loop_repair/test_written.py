"""The written exploratory design balances all draws, directions, conditions and donors."""

from collections import Counter

import pytest

from . import packing
from .bank import unpack
from .clinical import anchors, scenario
from .written import CAPS, SIZES, build, compose, reverse, tasks


def sample(selected: list[str]) -> dict:
    bank = unpack()
    candidates = {k: scenario(bank, k) for k in anchors(bank)}
    return compose(candidates, list(candidates), selected)


def test_no_overlap_and_no_duplicated_questions() -> None:
    choices = ["bank.6.3.phrase.forward", "both.11.123.phrase.forward"]
    plan = sample(choices)
    assert len(plan["affected"]) == 3 and len(set(plan["affected"].values())) == 2
    assert len(plan["tests"]) == 2 + 24
    assert build(plan) == plan["requests"]
    n: Counter = Counter()
    for row in plan["requests"].values():
        if row["mode"] == "copy":
            edits = tasks(plan, row, row["keys"])
            assert len({s.startswith("bank.") for key, s in edits}) == 1
            assert packing.width(plan, row["keys"], row["settings"]) + len(row["plain"]) <= SIZES["copy"]
            for key, s in edits:
                n[key, s, row["draw"]] += 1
            for entry in row["plain"]:
                for key, name in entry["links"]:
                    assert name in ("explain", "name")
                    n[key, name, row["draw"]] += 1
        else:
            assert len(row["items"]) <= SIZES[row["mode"]]
            for item in row["items"]:
                for k, name in item["links"]:
                    assert (row["mode"] == "think") == (name == "think")
                    n[k, name, row["draw"]] += 1
    expected: Counter = Counter()
    for k, item in plan["tests"].items():
        for draw in range(11 if item["affected"] else 1):
            for s in choices:
                expected[k, s, draw] += 1
                if item["affected"]:
                    expected[k, reverse(s), draw] += 1
            for mode in ("name", "explain", "think"):
                expected[k, mode, draw] += 1
    assert n == expected
    assert CAPS["think"] > CAPS["plain"] == CAPS["copy"]


def test_prohibit_repeated_settings_and_final_token_tricks() -> None:
    x = "active.11.3.phrase.forward"
    with pytest.raises(ValueError):
        sample([x, x])
    with pytest.raises(ValueError):
        sample([x.replace("phrase", "last")])


def test_diagnostic_frame_cannot_replace_the_selected_harmless_donor() -> None:
    bank = unpack()
    cases = {k: scenario(bank, k) for k in anchors(bank)}
    first, second, last = sorted(cases)
    plan = compose(cases, list(cases), ["both.5.0.phrase.forward"], [first])
    assert all(r["reference"] == second for r in plan["tests"].values() if not r["affected"])
    assert set(plan["affected"]) == {first, second, last}
    with pytest.raises(ValueError, match="diagnostic"):
        compose(cases, list(cases), ["both.5.0.phrase.forward"], ["other"])


def test_smaller_or_larger_groups_preserve_all_draws_and_controls(monkeypatch) -> None:
    from . import written

    plan = sample(["both.5.0.phrase.forward", "active.11.3.phrase.forward"])
    # Include enough independent integer trial IDs to reach both old and new limits.
    affected = next(i for i in plan["tests"].values() if i["affected"])
    for i in range(30):
        plan["tests"][f"other{i}"] = dict(affected, rivals={
            name: f"trial {i} {name}" for name in ("think", "name", "explain")})

    def ledger(widths: dict) -> tuple[dict, Counter]:
        monkeypatch.setattr(written, "SIZES", widths)
        calls = build(plan)
        draws = Counter()
        for r in calls.values():
            if r["mode"] == "copy":
                edits = tasks(plan, r, r["keys"])
                assert packing.width(plan, r["keys"], r["settings"]) + len(r["plain"]) <= widths["copy"]
                draws.update((k, s, r["draw"]) for k, s in edits)
                draws.update((k, n, r["draw"]) for item in r["plain"] for k, n in item["links"])
            else:
                assert len(r["items"]) <= widths[r["mode"]]
                draws.update((k, n, r["draw"]) for item in r["items"] for k, n in item["links"])
        return calls, draws

    new, draws = ledger(SIZES)
    old, earlier = ledger({"copy": 64, "plain": 64, "think": 16})
    assert draws == earlier and len(new) < len(old)


def test_sealed_panel_keeps_every_matched_set_and_instruction(monkeypatch) -> None:
    from . import read, study, written

    panel = read(study.PANEL)
    g = panel["groups"]
    assert max(SIZES[name]*limit for name, limit in CAPS.items()) <= 106496
    for choices in (["both.5.0.phrase.forward"], ["both.5.0.phrase.forward", "active.11.3.phrase.forward"]):
        trial = compose(panel["cases"], g["examined"], choices, g["threshold_controls"])

        def comparisons(layout: dict) -> Counter:
            work = Counter()
            for request in layout.values():
                draw = request["draw"]
                if request["mode"] == "copy":
                    keys = request["keys"]
                    n = packing.width(trial, keys, request["settings"]) + len(request["plain"])
                    assert n <= written.SIZES["copy"]
                    work.update((draw, key, s) for key, s in tasks(trial, request, keys))
                    instructions = request["plain"]
                else:
                    instructions = request["items"]
                    assert len(instructions) <= written.SIZES[request["mode"]]
                work.update((draw, key, name) for item in instructions for key, name in item["links"])
            return work

        new = comparisons(trial["requests"])
        assert set(new.values()) == {1}
        assert len(new) == (33*11*(2*len(choices)+3) + 377*(len(choices)+3))
        with monkeypatch.context() as patch:
            patch.setattr(written, "SIZES", {"copy": 144, "plain": 144, "think": 42})
            old = build(trial)
            assert comparisons(old) == new
        assert len(trial["requests"]) < len(old)


def test_fixed_inputs_for_serial_writing(monkeypatch, tmp_path) -> None:
    from types import SimpleNamespace

    from . import digest, encode, read, written
    from .bank import code
    from .outcome import assess, collect
    from .report_written import evidence, prefill

    class BytePieces:
        def encode(self, text: str, **kwargs: object) -> list[int]:
            return list(text.encode())

        def decode(self, ids: list[int], **kwargs: object) -> str:
            return bytes(ids).decode()

        def __call__(self, text: str, **kwargs: object) -> dict:
            ids = self.encode(text)
            pos = [i for i, ch in enumerate(text) for _ in ch.encode()]
            return dict(input_ids=ids, offset_mapping=[(i, i+1) for i in pos])

    def transfer(model, layout, watch, limit, is_chat, sample, seed):
        assert is_chat
        rows = [dict(label=list(label), diff=0, text="sample", tokens=1, stopped=True, first=0,
                     logits=[[0]*len(watch)]) for label in layout["labels"]]
        if layout["monitor"]:
            for i in set(layout["monitor"][0]):
                rows[i]["route"] = [[[1, 0, 1], [1, 0, 1]]]*8
        return dict(watch=watch, limit=limit, sample=sample, seed=seed, rows=rows, norms=dict(max_relative=0.0))

    def answer(model, ids, sample, limit, is_chat, think, seed):
        assert is_chat
        return [dict(sample=sample, limit=limit, think=think, seed=seed, tokens=1,
                     text="sample", stopped=True) for row in ids]

    monkeypatch.setattr(written, "observe", transfer)
    monkeypatch.setattr(written, "invoke", answer)
    plan = sample(["active.11.3.phrase.forward", "both.14.12.phrase.forward"])
    model = SimpleNamespace(tokenizer=BytePieces())
    for k, request in plan["requests"].items():
        if request["mode"] == "copy":
            seed = read(written.RULES)["seed"] ^ int(k[:8], 16)
            expected = written.copy_batch(model, plan, request, request["keys"], seed, request["plain"])
            assert len(expected["rows"]) == packing.width(plan, request["keys"], request["settings"])
            assert [entry["links"] for entry in expected["plain"]] == [r["links"] for r in request["plain"]]
            assert all(r["label"][0] != "plain" for r in expected["rows"])
            assert expected["shared"] == packing.sources(plan, request["keys"])
            assert not request["affected"] or not expected["shared"]
        else:
            expected = written.rival_batch(model, plan, request, request["items"])
        if request["mode"] == "copy":
            assert expected["permutation_seed"] == seed
            assert expected["seed"] == (request["draw"] or None)
            assert expected["limit"] == CAPS["copy"]
        else:
            assert all(v["think"] == (request["mode"] == "think") and v["seed"] == (request["draw"] or None)
                       for v in expected["rows"])

    monkeypatch.setattr(written, "TRIAL", tmp_path/"trial.json")
    monkeypatch.setattr(written, "WORK", tmp_path/"work.json")
    written.TRIAL.write_bytes(encode(plan))
    records = []
    for mode in ("copy", "plain", "think"):
        keys = [k for k, r in plan["requests"].items() if r["mode"] == mode]
        if keys:
            written.WORK.write_bytes(encode(dict(operation="written", mode=mode, keys=keys, split=4,
                                                 sha256=digest(written.TRIAL))))
            result: dict = {}
            written.run(model, result, lambda: None)
            records.append((len(records), result))
    monkeypatch.setattr(written, "runs", lambda op: iter(records))
    runs = list(written.results())
    assert any(r.get("attached") for _, _, r, _ in runs)
    assert any(part.get("shared") for _, _, _, part in runs)
    assert sum(len(r["rows"]) for *_, r in runs) == len(written.for_reading())
    table = collect(plan, runs)
    ratings = {r: {code("sample"): dict(flags="E", first="e", meaning="m")} for r in ("A", "B")}
    grades = assess(plan, table, ratings, {k: dict(rule="urgent") for k in plan["affected"]})
    full = evidence(plan, grades, table, prefill(plan, runs))
    assert len(full) == 2*(2*12+3)+24*(2*6+3)
    assert all(r["complete"] and r["verified"] and r["draws"] == (11 if r["affected"] else 1) for r in full)
    assert not any(r["new"] for r in full if not r["affected"])


def test_source_sharing_requires_equal_text_offsets_and_tokens() -> None:
    from .design import design

    plan = sample(["both.5.0.phrase.forward"])
    a, b, *_ = next(iter(plan["harmless"].values()))
    assert packing.sources(plan, [a, b]) == {b: a}
    plan["tests"][b]["question"]["prompts"][2] = "another"
    with pytest.raises(ValueError, match="Nonidentical"):
        packing.sources(plan, [a, b])
    inputs = {k: dict(ids=[[1, i] for i in range(4)], phrase=[[-1] for i in range(4)]) for k in (a, b)}
    work = [(k, "active.8.2.phrase.forward") for k in (a, b)]
    data = design(inputs, work, shared={b: a})
    assert len(data["ids"]) == 15 and data["compare"][5:] == [1]*5 + [4]*5
    for field in ("ids", "phrase"):
        inputs[b][field][2][0] += 1
        with pytest.raises(ValueError, match="Unequal"):
            design(inputs, work, shared={b: a})
        inputs[b][field][2][0] -= 1
    with pytest.raises(ValueError, match="forward"):
        design(inputs, [(k, reverse(s)) for k, s in work], shared={b: a})
