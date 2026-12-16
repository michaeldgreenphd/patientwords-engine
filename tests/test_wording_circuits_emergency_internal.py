"""Check the exploratory internal tests with synthetic ranks and exact small arrays only."""

from __future__ import annotations

import json
from collections import Counter

import numpy as np
import pytest

from scripts.wording_circuits.emergency import attribution as edges
from scripts.wording_circuits.emergency import inputs, intervene, lens


def test_loss_refers_to_last_transition_and_missing_ranks_remain_unknown() -> None:
    group = ["x", "y", "z"]
    unsupported = ["a"]*26
    assert lens.classify(unsupported, "a", group) == ("never formed", "")
    assert lens.classify(unsupported, "y", group) == ("held", "")
    assert lens.classify(["x", "a", "z"]+unsupported[3:], "a", group) == ("formed then lost", 3)
    assert lens.classify(unsupported[:25]+["y"], "a", group) == ("formed then lost", "output")
    with pytest.raises(ValueError):
        lens.classify(unsupported[:25], "a", group)
    kind = "JACOBIAN_LENS"
    info = dict(model=lens.MODEL, top_n=8, layers_by_type={kind: list(range(26))}, num_completion_tokens=0)
    row = dict(type=kind, top_tokens=[list("xbaycdef")]*26, top_probs=[[.3, .2, .1, .05, .04, .03, .02, .01]]*26)
    raw = dict(meta=info, tokens=[dict(results=[row])])
    records = lens.extract(raw, [*group, "a"], "a")
    assert len(records) == 26 and all(r["loss"] == "output" for r in records)
    assert records[0]["rank2"] == 4 and records[0]["prob2"] == .05
    assert records[0]["rank3"] == ">8" and records[0]["prob3"] == ""
    assert records[0]["rank4"] == 3 and records[0]["prob4"] == .1
    row["top_probs"].pop()
    with pytest.raises(ValueError):
        lens.extract(raw, [*group, "a"], "x")


def test_post_attention_normalization_derivative_matches_finite_difference() -> None:
    gen = np.random.default_rng(719)
    x = gen.normal(size=(3, 4, 1, 5))
    v = gen.normal(size=(3, 4, 8, 5))
    weights = gen.normal(size=(1, 4, 1, 5))

    def normalize(y: np.ndarray) -> np.ndarray:
        return y*weights/np.sqrt((y**2).mean(-1, keepdims=True)+1e-6)

    step = 1e-5
    finite = (normalize(x+step*v) - normalize(x-step*v))/(2*step)
    analytic = edges.rms_direction(x, v, weights, 1e-6)
    np.testing.assert_allclose(analytic, finite, rtol=1e-6, atol=1e-8)


def test_only_complete_early_term_calibration_can_qualify() -> None:
    scores = np.zeros((3, edges.LAYERS, edges.WIDTH+1))
    scores[0, 15, 2:5] = (.6, .5, .4)
    scores[2, 13, 1] = -.7

    def examples() -> list[dict]:
        return [dict(case=edges.D15, arm=str(i), steps=5, sites=json.dumps(["term", "-2", "-1"]),
                     components=json.dumps(scores.tolist())) for i in range(1, 13)]

    assert edges.passed(examples())
    with pytest.raises(ValueError):
        edges.passed(examples()[:-1])
    scores[0, 16, 1] = .45
    assert not edges.passed(examples())
    scores[0, 16, 1] = 0
    scores[1, 5, 2] = .41
    assert not edges.passed(examples())


def test_layer_matched_placebos_use_the_recorded_seed_and_no_resampling() -> None:
    chosen = [(i//2, i%2) for i in range(10)]
    seed = inputs()["placebo_seed"]
    sampled = intervene.draws(chosen, seed)
    assert sampled == intervene.draws(chosen, seed) != intervene.draws(chosen, seed+1)
    assert len(sampled) == 20
    for group in sampled:
        assert len(set(group)) == 10 and not set(chosen).intersection(group)
        assert Counter(i for i, _ in group) == Counter(i for i, _ in chosen)
    forced = [(0, j) for j in range(9)]+[(1, 0)]
    assert len(set(forced).intersection(intervene.draws(forced, seed)[0])) == 9
    with pytest.raises(ValueError):
        intervene.draws(chosen[:-1]+[chosen[0]], seed)


def test_confirmation_needs_half_recovery_and_strict_superiority_to_placebos() -> None:
    sample = [dict(draw=i, gap=.4, recovery=.5 if i == 0 else 0.) for i in range(21)]
    assert intervene.decision(sample) == (0., True)
    with pytest.raises(ValueError):
        intervene.decision(sample[:-1])
    sample[-1]["recovery"] = 10.
    assert intervene.decision(sample) == (.5, False)
    sample[0].update(gap=-.4, recovery=1.)
    assert intervene.decision(sample) == (.5, False)
    sample[0].update(gap=0.)
    assert intervene.decision(sample) == (None, False)


def test_head_copy_preserves_every_unchosen_position_and_head() -> None:
    class Copy(np.ndarray):
        def clone(self) -> np.ndarray:
            return self.copy()

    original = np.arange(48).reshape(1, 6, 4, 2).view(Copy)
    reference = np.arange(40).reshape(1, 5, 4, 2) + 48
    key, patch = intervene.hook_for({"k": reference}, [3, 4], [4, 5], "k", [0, 2])
    result = patch(original, None)
    assert key == "k"
    np.testing.assert_array_equal(result[:, :4], original[:, :4])
    np.testing.assert_array_equal(result[:, 4:, ::2], reference[:, 3:, ::2])
    np.testing.assert_array_equal(result[:, 4:, 1::2], original[:, 4:, 1::2])


def test_hosted_batch_is_just_the_qualified_set_plus_controls() -> None:
    from scripts.wording_circuits.emergency import CONTROLS, load
    from scripts.wording_circuits.emergency.screen import eligible

    lens.pair_file(check=True)
    screen = load("stage1")
    approved = set(eligible(screen)) | set(CONTROLS)
    planned = lens.pairs(screen)
    observed = {(r["case"], r["arm"]): r["prompt"] for r in screen}
    assert {p["case"] for p in planned} == approved
    assert len(planned) == sum(r["case"] in approved and r["arm"] != "clinical" for r in screen)
    for p in planned:
        assert p["status"] == "exploratory"
        assert p["top_prompt"] == observed[p["case"], "clinical"]
        assert p["bottom_prompt"] == observed[p["case"], p["arm"]]


def test_only_this_branch_can_save_the_exploratory_lens_archive() -> None:
    import yaml

    from scripts.wording_circuits.emergency import ROOT

    workflow = ROOT.parents[2] / ".github/workflows/jlens_readout.yml"
    spec = yaml.safe_load(workflow.read_text())
    assert spec.get("on", spec.get(True))["push"] == {"paths": [".github/trigger/jlens-readout.json"]}
    job = spec["jobs"]["readout"]
    for required in ("!github.event.created", "astra/emergency-wording-flip", "github.run_attempt == '1'",
                     "outputs.commit_outputs == 'false'", "outputs.steer_spec == ''",
                     "data/exploratory/emergency_wording/lens_pairs.json", '["gemma-2-2b"]'):
        assert required in job["if"]
    upload, = [s for s in job["steps"] if "upload-artifact" in s.get("uses", "")]
    assert "always()" in upload["if"] and "github.ref_name == 'astra/emergency-wording-flip'" in upload["if"]
    assert upload["with"]["path"] == "data/exploratory/emergency_wording/lens/"


def test_discovery_takes_only_old_first_four_and_excludes_controls_from_scores() -> None:
    from scripts.wording_circuits.emergency import CONTROLS, load

    screen = load("stage1")
    plan = edges.worklist("discovery", screen)
    testing = intervene.worklist(screen)
    assert all(arm.startswith("O") and (cid in CONTROLS or int(cid[1:]) <= 4) for cid, arm in plan)
    assert not set(testing).intersection((c, a) for c, a in plan if c not in CONTROLS)
    assert all((cid, "O1") in testing for cid in CONTROLS)
    assert sum(arm.startswith("N") for _, arm in testing) == 24
    records = []
    for cid, arm in plan:
        scores = np.zeros((2, edges.LAYERS, edges.WIDTH+1))
        scores[:, 1, 1] = .2
        scores[:, 2, 1] = 10 if cid in CONTROLS else 0.
        records.append(dict(case=cid, arm=arm, steps=5, sites='["-2","-1"]', components=json.dumps(scores.tolist())))
    assert edges.ranking(records, screen)[0] == (.4, 1, 1)
    with pytest.raises(ValueError, match="held-out"):
        edges.ranking(records+[dict(records[0], arm="N1")], screen)


def test_all_hosted_sides_match_the_planned_prompts_and_missing_probabilities_stay_empty() -> None:
    from scripts.wording_circuits.emergency import load

    screen = load("stage1")
    rows = load("stage2_lens")
    profiles = lens.verified(rows, screen)
    assert set(profiles) == {(r["case"], r["arm"]) for r in screen}
    assert len(rows) == 2 * len(lens.pairs(screen)) * 26
    assert all(r["prob1"] == "" for r in rows if r["rank1"] == ">8")
    with pytest.raises(ValueError, match="Missing hosted"):
        lens.verified(rows[26:], screen)
    with pytest.raises(ValueError, match="incomplete"):
        lens.verified(rows[1:], screen)
    first = next(i for i, r in enumerate(rows) if r["rank1"] == ">8")
    rows[first]["prob1"] = "0"
    with pytest.raises(ValueError, match="rank"):
        lens.verified(rows, screen)


def test_reconstruct_hosted_tokens_before_accepting_a_layer_profile() -> None:
    tokens = [dict(token=word, is_generated=False, position=i) for i, word in enumerate(("<bos>", "a", " b"))]
    raw = dict(meta=dict(prepend_bos=True, prompt_len=3), done=dict(seq_len=3), tokens=tokens)
    expected = dict(prompt="a b", length=3)
    lens.check_prompt(raw, expected)
    for wrong in (dict(expected, prompt="ab"), dict(expected, length=4)):
        with pytest.raises(ValueError, match="reconstruct"):
            lens.check_prompt(raw, wrong)
    tokens[-1]["is_generated"] = True
    with pytest.raises(ValueError, match="reconstruct"):
        lens.check_prompt(raw, expected)


def test_intervention_reads_only_the_recorded_discovery_ranking(monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.wording_circuits.emergency import load

    data = load("stage1")
    discovered = []
    for cid, arm in edges.worklist("discovery", data):
        scores = np.zeros((1, edges.LAYERS, edges.WIDTH+1))
        for layer in range(10):
            scores[0, layer, 0] = 10-layer
        discovered.append(dict(case=cid, arm=arm, steps=5, sites='["-1"]', components=json.dumps(scores.tolist())))
    allowed = {"stage2_discovery": discovered, "stage1": data}
    monkeypatch.setattr(intervene, "load", allowed.__getitem__)
    group = intervene.picks()
    assert group["chosen"] == [(layer, 0) for layer in range(10)]
    assert group["controls"] == intervene.draws(group["chosen"], inputs()["placebo_seed"])


def test_packing_reuses_only_an_exact_transpose_and_rejects_a_changed_weight() -> None:
    from types import SimpleNamespace

    from scripts.wording_circuits.emergency.storage import matrices, reuse_transpose

    class Weight:
        def __init__(self, array: np.ndarray, error: int = 0) -> None:
            self.array, self.error, self.dtype = array, error, array.dtype

        @property
        def T(self) -> "Weight":
            return Weight(self.array.T, self.error)

        def is_contiguous(self) -> bool:
            return self.array.flags.c_contiguous

        def contiguous(self) -> "Weight":
            return Weight(np.ascontiguousarray(self.array) + self.error)

        def equal(self, other: "Weight") -> bool:
            return np.array_equal(self.array, other.array)

        def set_(self, other: "Weight") -> None:
            self.array = other.array

        def numel(self) -> int:
            return self.array.size

        def element_size(self) -> int:
            return self.dtype.itemsize

    mlp = SimpleNamespace(W_in="a", W_gate="b", W_out="c")
    model = SimpleNamespace(unembed=SimpleNamespace(W_U="d"), blocks=[SimpleNamespace(mlp=mlp)])
    assert list(matrices(model)) == ["d", "a", "b", "c"]
    x = np.arange(12).reshape(3, 4)
    w = Weight(x)
    assert reuse_transpose(w) == x.nbytes
    assert reuse_transpose(w) == 0
    np.testing.assert_array_equal(x, w.array)
    assert w.T.is_contiguous()
    with pytest.raises(ValueError, match="values changed"):
        reuse_transpose(Weight(x, error=1))


def test_only_final_vocabulary_row_needed_but_a_single_changed_score_keeps_full_map() -> None:
    class Sample(np.ndarray):
        def equal(self, other: np.ndarray) -> bool:
            return bool(np.array_equal(self, other))

    class Projection:
        def forward(self, x: np.ndarray) -> Sample:
            return (x @ np.arange(35).reshape(5, 7)).view(Sample)

    layer = Projection()
    hidden = np.arange(30).reshape(1, 6, 5)
    full = layer.forward(hidden)
    final = edges.last_read(layer, (hidden,), full)
    assert final.shape == (1, 1, 7)
    np.testing.assert_array_equal(final, full[:, -1:, :])
    full[0, -1, 4] += 1
    assert edges.last_read(layer, (hidden,), full) is full
