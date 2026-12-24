"""Optional structural rehearsal with random parameters and integer arrays only. No pretrained files."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from types import SimpleNamespace
from typing import Any

import pytest

from .design import design
from .persistence import check
from .sweep import continuation
from .transfer import random_checks, routes, trace


def test_tiny_random_local_interleaver(monkeypatch) -> None:
    try:
        exact = version("nnsight") == "0.8.4" and version("transformers") == "5.24.0"
    except PackageNotFoundError:
        exact = False
    if not exact:
        pytest.skip("Optional structural test needs the pinned NNsight and Transformers clients")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("HF_HUB_DISABLE_TELEMETRY", "1")
    import torch
    from nnsight import NNsight
    from transformers import Inkling2LoopForCausalLM, Inkling2LoopTextConfig

    class Tiny(torch.nn.Module):
        def __init__(self) -> None:
            super().__init__()
            config = Inkling2LoopTextConfig(
                vocab_size=32, unpadded_vocab_size=32, hidden_size=32, num_attention_heads=4,
                num_key_value_heads=2, head_dim=8, swa_num_attention_heads=4,
                swa_num_key_value_heads=2, swa_head_dim=8, d_rel=4, rel_extent=32, sliding_window_size=16,
                moe_intermediate_size=16, n_routed_experts=2, num_experts_per_tok=1,
                loop_gate_rank=4, max_position_embeddings=64, pad_token_id=0, eos_token_id=31,
                attn_implementation="eager")
            self.inner = Inkling2LoopForCausalLM(config).eval()

        def forward(self, rows: list, remote: bool, **kwargs: Any) -> Any:
            # The test double is a plain in-memory module with no network backend.
            kwargs.update(pad_token_id=0, eos_token_id=31)
            return self.inner.generate(input_ids=torch.tensor(rows), **kwargs)

    class Local:
        def __init__(self) -> None:
            self.fixture = NNsight(Tiny())
            self.generate = self.fixture.trace
            self.model = SimpleNamespace(language_model=self.fixture.inner.model)

        @property
        def output(self) -> Any:
            return self.fixture.inner.output

    inputs = {"x": dict(ids=[[1, i, 4, 5, 6] for i in range(2, 6)], phrase=[[-4]] * 4)}
    groups = [
        ["bank.6.2.phrase.forward", "bank.6.3.last.reverse", "bank.6.23.phrase.forward"],
        ["active.11.1.phrase.forward", "blocks.17.2.last.forward", "both.14.13.phrase.forward",
         "message.8.23.phrase.reverse"],
        ["both.5.0.phrase.forward", "active.23.0.last.reverse"],
    ]
    with torch.random.fork_rng(devices=[]), torch.no_grad():
        torch.manual_seed(101)
        model = Local()
        from .generate import generated, parameters
        base = inputs["x"]["ids"]
        assert generated(model, base, parameters(False, 2, None))[-1].shape == (4, 7)
        for settings in groups:
            tasks = [("x", s) for s in settings]
            initial = None
            for extra in (False, True):
                layout = design(inputs, tasks, track=not extra)
                layout["permutation"] = [x for x in layout["permutation"] if x < 32]
                if extra:
                    continuation(layout, [7])
                diff, logp, raw, first, seq, matched, records, norms = trace(
                    model, layout, [1, 2], limit=1 if extra else 2, continuation=extra)
                assert logp.shape == raw.shape == (4 + 5*len(settings), 1 + extra, 2)
                assert seq.shape[-1] == 7 and diff[5::5].abs().max().item() == 0
                assert diff[4::5].min().item() > 0 and random_checks(norms)["max_relative"] < 0.0001
                if extra:
                    assert initial is not None
                    torch.testing.assert_close(raw[:, 0], initial, atol=0.00001, rtol=0.00001)
                    assert not records
                else:
                    initial = raw[:, 0]
                    assert torch.equal(first, seq[:, -2])
                    for i, series in routes(layout, records).items():
                        _, setting, arm = layout["labels"][i]
                        flags = check(setting, arm, series)
                        assert flags["phrase_unchanged_check"] and flags["last_unchanged_check"]

        def prefill(settings: list[str]) -> torch.Tensor:
            layout = design(inputs, [("x", s) for s in settings], track=True)
            layout["permutation"] = [i for i in layout["permutation"] if i < 32]
            return trace(model, layout, list(range(32)), limit=1)[2]

        # A change to the two previous states at the boundary must be equivalent
        # to an identical change on entry. Compare all output logits on the fixture.
        suffixes = ["phrase.forward", "last.reverse", "last.forward"]
        receives, sends = ["2", "3", "23"], ["1", "2", "12"]
        reads = prefill([f"bank.6.{n}.{s}" for n, s in zip(receives, suffixes, strict=True)])
        writes = prefill([f"both.17.{n}.{s}" for n, s in zip(sends, suffixes, strict=True)])
        idx = [i for i in range(4, len(reads)) if (i-4) % 5 != 4]
        torch.testing.assert_close(reads[idx], writes[idx], rtol=1e-5, atol=1e-5)
        closing = prefill(["both.23.0.last.forward", "both.23.0.phrase.forward"])
        torch.testing.assert_close(closing[4:8], closing[:4])
        torch.testing.assert_close(closing[9:], closing[[1]*5])

        from .design import settings, writers
        for turns in receives:
            together = [("x", s) for k in settings("bank") if k.split(".")[2] == turns
                        for s in (k, *writers(k))]
            for extra in (False, True):
                layout = design(inputs, together, track=not extra)
                layout["permutation"] = [i for i in layout["permutation"] if i < 32]
                if extra:
                    continuation(layout, [7])
                response = trace(model, layout, list(range(32)), limit=1, continuation=extra)
                reads, writes = layout["identities"]
                assert len(reads) == len(writes) == 20
                observed, = response[5]
                expected = (response[2][reads]-response[2][writes]).abs().amax(dim=(1, 2))
                torch.testing.assert_close(observed, expected)
                assert expected.max().item() < 1e-5

        # Rehearse every clinical batch shape and control on integers. In
        # particular the largest group mixes multiple sends and receives.
        from .clinical import sweep_plan
        plan = sweep_plan({"x": {"raw": {}, "extension": True}}, [8, 11, 14, 17])
        seen = {}
        for group in plan["groups"].values():
            path = group["space"]
            tasks = group["tasks"]
            layout = design(inputs, tasks, track=not path)
            layout["permutation"] = [i for i in layout["permutation"] if i < 32]
            if path:
                continuation(layout, [7])
            values = trace(model, layout, list(range(32)), limit=1, continuation=path)
            maximum, _, scores, _, _, matched, recorded, distances = values
            assert maximum[5::5].max().item() == 0
            for m in matched:
                for diff, a, b in zip(m, *layout["identities"], strict=True):
                    label = layout["labels"][a]
                    if path and label[1].startswith("both.23.0.last."):
                        # A last-token copy at the closing layer changes that
                        # position only. A subsequent space retains its context.
                        torch.testing.assert_close(scores[a, 0], scores[b, 0], atol=1e-5, rtol=1e-5)
                    else:
                        assert diff.item() < 1e-5, (label, path, diff.item())
            assert random_checks(distances)["max_relative"] < 0.0001
            if path:
                torch.testing.assert_close(scores[:, 0], seen.pop(tuple(tasks)), atol=1e-5, rtol=1e-5)
            else:
                seen[tuple(tasks)] = scores[:, 0]
                for i, series in routes(layout, recorded).items():
                    _, setting, arm = layout["labels"][i]
                    flags = check(setting, arm, series)
                    assert flags["phrase_unchanged_check"] and flags["last_unchanged_check"]
        assert not seen

        # Independent recipients in the largest two-method writing
        # group. Copy only on prefill, then allow a second token unedited.
        from .written import SIZES, reverse
        for selected in ("both.5.0.phrase.forward", "blocks.14.23.phrase.forward"):
            questions = {str(i): inputs["x"] for i in range(SIZES["copy"]//24)}
            tasks = [(k, s) for k in questions for f in (selected, "active.11.3.phrase.forward")
                     for s in (f, reverse(f))]
            for draw in (0, 1):
                layout = design(questions, tasks, track=not draw)
                layout["permutation"] = [i for i in layout["permutation"] if i < 32]
                assert len(layout["ids"]) == 24*len(questions)
                values = trace(model, layout, [1, 2], limit=2, sample=bool(draw), seed=draw or None)
                for i, (_, _, arm) in enumerate(layout["labels"]):
                    if arm == "self":
                        assert values[0][i].item() == 0
                        if not draw:
                            assert torch.equal(values[4][i], values[4][layout["compare"][i]])

        # Sharing the three identical donor rows across harmless recipients
        # must preserve every intervention, trajectory and independent rival.
        from .packing import attach
        cases = {k: dict(ids=[inputs["x"]["ids"][0], [1, j, 4, 5, 6], *inputs["x"]["ids"][2:]],
                         phrase=[[-4]]*4) for j, k in enumerate(("a", "b", "c"), 10)}
        assignments = [(k, s) for k in cases for s in ("both.5.0.phrase.forward", "active.11.3.phrase.forward")]
        refs = []
        extras = [[1, 20, 4, 5, 6], [1, 21, 4, 5, 6]]
        for shared in ({}, {"b": "a", "c": "a"}):
            layout = design(cases, assignments, seed=10, track=True, shared=shared)
            layout["permutation"] = [i for i in layout["permutation"] if i < 32]
            attach(layout, extras, SIZES["copy"])
            out = trace(model, layout, list(range(32)), limit=2)
            trail = routes(layout, out[6])
            refs.append({label: (out[2][i], out[4][i], trail.get(i))
                         for i, label in enumerate(layout["labels"])})
        separate, joined = refs
        assert len(separate) == len(joined)+6
        for label, (scores, sequence, path) in joined.items():
            expected, text, old_path = separate[label]
            torch.testing.assert_close(scores, expected, atol=1e-5, rtol=1e-5)
            assert torch.equal(sequence, text)
            if path is not None:
                torch.testing.assert_close(torch.tensor(path), torch.tensor(old_path), atol=1e-5, rtol=1e-5)
            if label[0] == "plain":
                assert path is None
        old = generated(model, extras, parameters(False, 2, None))[-1]
        assert torch.equal(old, out[4][-2:])
