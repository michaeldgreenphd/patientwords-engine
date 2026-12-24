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

    class LocalNames:
        """The optional test double captures only the specified numerical results."""

        def __call__(self, tracer: Any) -> None:
            tracer.execute(tracer.info.code)
            self.data = {name: tracer.info.frame.f_locals[name] for name in self.fields}

        fields = ("top_ids", "top_probs", "greedy", "sequences")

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
        expected = generated(model, base, parameters(False, 2, None))
        backend = LocalNames()
        assert generated(model, base, parameters(False, 2, None), backend=backend) == ()
        for a, b in zip(expected, backend.data.values(), strict=True):
            torch.testing.assert_close(a, b)
        backend.fields = ("maximum", "selected_logits", "unnormalized", "token", "sequence", "records", "distances")
        for settings in groups:
            tasks = [("x", s) for s in settings]
            initial = None
            for extra in (False, True):
                layout = design(inputs, tasks, track=not extra)
                layout["permutation"] = [x for x in layout["permutation"] if x < 32]
                if extra:
                    continuation(layout, [7])
                diff, logp, raw, first, seq, records, norms = trace(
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
                    assert trace(model, layout, [1, 2], limit=2, backend=backend) == ()
                    for a, b in zip((diff, logp, raw, first, seq, records, norms), backend.data.values(), strict=True):
                        torch.testing.assert_close(a, b)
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
