"""Exploratory design invariants with synthetic tensors or source text only."""

from __future__ import annotations

import pytest

from scripts.wording_circuits.emergency import inputs
from scripts.wording_examples.examples import SIDES, load

from . import runtime
from .geometry import apply_layer
from .inputs import examples, fallback, sentence
from .runtime import basis, noise


@pytest.mark.parametrize("repeat_drift", [0., 0.00034523])
def test_an_unstable_self_copy_cannot_pass_by_repeating_the_baseline(
        monkeypatch: pytest.MonkeyPatch, repeat_drift: float) -> None:
    torch = pytest.importorskip("torch")
    baseline = torch.tensor([0., -1.])
    run = dict(states=[torch.ones(1, 2)], ids=None, logp=baseline)
    calls = []

    def fake_forward(model: object, ids: object, edits: dict) -> object:
        calls.append(bool(edits))
        return (baseline + (0.00034523 if edits else repeat_drift))[None, :]

    monkeypatch.setattr(runtime, "forward", fake_forward)
    with pytest.raises(ValueError, match="Self-copy.*Clean repeat drift"):
        runtime.self_check(None, run, [0], [0])
    assert calls == [True, False]


def test_exact_inputs() -> None:
    old = {e["id"]: e for e in load()}
    cases = examples()
    assert len({r["id"] for r in cases}) == 9
    assert [r["category"] for r in cases] == ["wording_changes"] * 6 + ["contrasts"] * 2 + ["unknown"]
    for row in cases:
        e = old[row["id"]]
        for s in SIDES:
            for field in ("frame", "question"):
                assert sentence(row, s, field) == e[field].format(term=e[s])
            assert row["care"] == e["care"] and row["other"] == e["other"]
    ref = [(s["clinical"], text) for s in inputs()["cases"][:4] for text in s["old"] + s["new"]]
    assert len(ref) == 22
    assert [(sentence(r, "medical"), sentence(r, "everyday")) for r in fallback()] == ref


@pytest.mark.parametrize("protected", [True, False])
@pytest.mark.parametrize("erase", [True, False])
def test_write_and_erase(protected: bool, erase: bool) -> None:
    torch = pytest.importorskip("torch")
    unit = noise(12, "unit", 1, 3, 35)
    unit /= unit.norm(dim=-1, keepdim=True)
    q = basis(noise(1, "answer", 1, 5, 35))
    draws = noise(2, "control", 1, 20, 35)
    state = noise(3, "state", 1, 24 * 6, 35).reshape(24, 6, 35).float()
    donor = noise(4, "source", 1, 2, 35)
    slots = [3, 2]
    log, capture = {}, {}
    change = apply_layer(unit, q, donor, slots, erase, protected, 1., draws, log, capture)
    output = change(state)
    assert output.shape == state.shape
    assert torch.equal(output[:, [0, 1, 4, 5]], state[:, [0, 1, 4, 5]])
    assert torch.equal(output[-1, slots], donor.float())
    delta = (output - state).double()[:, slots]
    if protected:
        assert (delta[:-1] @ q).abs().max() < 1e-6
        assert log["max_overlap"] < 1e-12
    else:
        for i in range(3):
            requested = torch.zeros(2, dtype=torch.float64) if erase else donor @ unit[i]
            torch.testing.assert_close(output[i, slots].double() @ unit[i], requested, rtol=0, atol=1e-6)
    torch.testing.assert_close(delta[3:23].norm(dim=-1), delta[0].norm(dim=-1).expand(20, -1), rtol=0, atol=1e-6)
    for label, idx in (("condition", 0), ("unrelated", 1), ("random-01", 3)):
        assert torch.equal(state[idx, slots] + capture[label], output[idx, slots])
    assert torch.equal(capture["whole"], donor.float())
