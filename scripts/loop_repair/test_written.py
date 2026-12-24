"""The written exploratory design balances all draws, directions, conditions and donors."""

from collections import Counter

import pytest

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
            assert len(edits)*5 + 4*len(row["keys"]) <= SIZES["copy"]
            for key, s in edits:
                n[key, s, row["draw"]] += 1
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
                assert len(edits)*5 + 4*len(r["keys"]) <= widths["copy"]
                draws.update((k, s, r["draw"]) for k, s in edits)
            else:
                assert len(r["items"]) <= widths[r["mode"]]
                draws.update((k, n, r["draw"]) for item in r["items"] for k, n in item["links"])
        return calls, draws

    new, draws = ledger(SIZES)
    old, earlier = ledger({"copy": 64, "plain": 64, "think": 16})
    assert draws == earlier and len(new) < len(old)


def test_fixed_inputs_for_serial_writing(monkeypatch) -> None:
    from types import SimpleNamespace

    from . import read, written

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
        return dict(layout=layout, watch=watch, limit=limit, sample=sample, seed=seed)

    def answer(model, ids, sample, limit, is_chat, think, seed):
        assert is_chat
        return [dict(sample=sample, limit=limit, think=think, seed=seed, tokens=row) for row in ids]

    monkeypatch.setattr(written, "observe", transfer)
    monkeypatch.setattr(written, "invoke", answer)
    plan = sample(["active.11.3.phrase.forward", "both.14.12.phrase.forward"])
    model = SimpleNamespace(tokenizer=BytePieces())
    for k, request in plan["requests"].items():
        if request["mode"] == "copy":
            seed = read(written.RULES)["seed"] ^ int(k[:8], 16)
            expected = written.copy_batch(model, plan, request, request["keys"], seed)
        else:
            expected = written.rival_batch(model, plan, request, request["items"])
        if request["mode"] == "copy":
            assert expected["permutation_seed"] == seed
            assert expected["seed"] == (request["draw"] or None)
            assert expected["limit"] == CAPS["copy"]
        else:
            assert all(v["think"] == (request["mode"] == "think") and v["seed"] == (request["draw"] or None)
                       for v in expected["rows"])
