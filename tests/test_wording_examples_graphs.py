"""Checks of the graph summary on a small random network. Skips where circuit-tracer is not installed."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scripts.wording_examples import graphs  # noqa: E402


def test_total_push_follows_every_path():
    # token -> feature 0 -> feature 1 -> target, and token -> target. Order: two features, one token, one target.
    matrix = torch.tensor([[0.0, 0, 2.0, 0], [3.0, 0, 0, 0], [0, 0, 0, 0], [0, 5.0, 1.0, 0]])
    direct, total = graphs.pushes(matrix, torch.tensor([4.0, 6.0]))
    assert direct.tolist() == [0, 5, 1, 0]
    # Feature 0 gives 3 of feature 1's 6 units, so it carries half of 5. The token gives 2 of feature 0's 4 units.
    assert total.tolist() == [2.5, 5, 2.25, 0]


def test_saved_links_keep_the_strongest_pushes_in_place():
    matrix = torch.tensor([[0.0, 0.5, -3.0], [2.0, 0, 0], [0, 0, 0.25]])
    links = graphs.sparse(matrix, 2)
    assert list(zip(links["row"].tolist(), links["column"].tolist(), links["push"].tolist())) == [(0, 2, -3.0), (1, 0, 2.0)]
    assert links["kept"] == pytest.approx(5 / 5.75)
    assert graphs.sparse(torch.zeros(2, 2), 5)["kept"] == 1.0


def test_summary_accounts_for_the_target():
    pytest.importorskip("circuit_tracer")
    from circuit_tracer import attribute
    from circuit_tracer.replacement_model.replacement_model_transformerlens import TransformerLensReplacementModel
    from circuit_tracer.transcoder.activation_functions import JumpReLU
    from circuit_tracer.transcoder.single_layer_transcoder import SingleLayerTranscoder, TranscoderSet
    from transformer_lens import HookedTransformerConfig

    torch.manual_seed(0)
    config = HookedTransformerConfig(n_layers=2, d_model=16, n_ctx=12, d_head=8, n_heads=2, d_mlp=32, act_fn="gelu",
                                     d_vocab=30, normalization_type="LN", device="cpu", seed=0)
    coders = {}
    for layer in range(2):
        coder = SingleLayerTranscoder(16, 40, JumpReLU(torch.full((40,), 0.05), 0.1), layer, dtype=torch.float32, device=torch.device("cpu"))
        for name in ("W_enc", "W_dec"):
            torch.nn.init.normal_(getattr(coder, name), std=0.3)
        coders[layer] = coder
    chosen = TranscoderSet(coders, feature_input_hook="hook_resid_mid", feature_output_hook="hook_mlp_out", scan_name="tiny")
    model = TransformerLensReplacementModel.from_config(config, chosen)
    model.tokenizer = type("T", (), {"decode": staticmethod(str), "all_special_ids": [0], "bos_token_id": 0,
                                 "padding_side": "right", "vocab_size": 30})()
    direction = model.unembed.W_U[:, 3] - model.unembed.W_U[:, 4]
    graph = attribute(torch.tensor([0, 5, 6, 7]), model, attribution_targets=[("three minus four", 1.0, direction.detach())], batch_size=4)
    result = graphs.explain(graph)
    assert result["included"] == result["active"] > 0
    assert 0 < result["error_share_of_total_push"] < 1 and len(result["token_push"]) == 4
    signed = result["signed"]
    assert float(graph.adjacency_matrix[-1].sum()) == pytest.approx(
        signed["features_direct"] + signed["errors_direct"] + float(graph.adjacency_matrix[-1, -5:-1].sum()), abs=1e-3)
