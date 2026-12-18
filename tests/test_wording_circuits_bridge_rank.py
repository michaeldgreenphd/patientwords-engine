"""Offline numerical checks for the exploratory projection and its paired decision."""

from __future__ import annotations

import numpy as np
import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.bridge import rank_score as score
from scripts.wording_circuits.bridge import subspace
from scripts.wording_circuits.followups import SEEDS, TARGETS, TRAIN, VERSIONS, midpoint
from scripts.wording_circuits.lessons import probes


def test_keep_common_contrast_and_project_only_specified_coordinates() -> None:
    x = np.array([[4, 1, 0], [4, -1, 0]], dtype=np.float32)
    u, s = subspace.principal(list(x), 2)
    assert np.allclose(u[:, :1] @ u[:, :1].T, np.diag([1, 0, 0])) and s[0] > s[1]
    with pytest.raises(ValueError, match="Insufficient"):
        subspace.principal([x[0], x[0]], 2)
    v = np.array([2, -1, 15], dtype=np.float32)
    m = np.array([-1, 3], dtype=np.float32)
    p = subspace.Projection(u, m)
    assert np.allclose(u.T @ p.apply(v), m) and p.apply(v)[2] == v[2]
    assert np.allclose(p.apply(p.apply(v)), p.apply(v))
    assert np.array_equal(subspace.Projection(u[:, :1], m[:1]).apply(v), midpoint.replace(v, u[:, 0], m[0]))


def test_only_training_contrasts_determine_the_basis_and_omitted_case_cannot_move_the_midpoint() -> None:
    rng = np.random.default_rng(32)
    arms = ("clinical", "N1", "N2", "N3")
    training = {c: {a: rng.normal(size=28).astype(np.float32) for a in arms} for c in TRAIN}
    labels = probes.labels(None)
    assert [labels[c, "clinical"] for c in TRAIN] == [0, 1, 0, 1]
    within, between = subspace.contrasts(training)
    assert len(within) == 12 and len(between) == 16
    assert np.array_equal(within[0], training["S1"]["clinical"] - training["S1"]["N1"])
    assert np.array_equal(between[0], training["S6"]["clinical"] - training["S1"]["clinical"])
    random = {str(s): np.linalg.qr(rng.normal(size=(28, 8)).astype(np.float32))[0] for s in SEEDS}
    stats: Row = dict(seeds=list(SEEDS))
    projections = subspace.fit(training, random, stats)
    subspace.check(stats)
    assert list(projections) == score.variants() and len(projections) == 8 * 22
    clinical = np.stack([v["clinical"] for v in training.values()]).mean(0)
    everyday = np.stack([v[a] for v in training.values() for a in arms[1:]]).mean(0)
    mean = (clinical + everyday) / 2
    for k in score.SIZES:
        for method in midpoint.NAMES:
            p = projections[score.name("full", k, method)]
            assert np.allclose(p.basis, projections[score.name("full", 8, method)].basis[:, :k])
            assert np.allclose(p.basis.T @ mean, p.target, atol=1e-6)
            assert p.apply(mean).dtype == np.float32
    key = score.name("omit-S6", 4, "wording")
    training["S6"]["clinical"] += 1
    other = subspace.fit(training, random, {})
    assert np.array_equal(other[key].basis, projections[key].basis)
    assert np.array_equal(other[key].target, projections[key].target)
    stats["bases"][key]["error"] = 0.1
    with pytest.raises(ValueError, match="subspace"):
        subspace.check(stats)


def number_rows() -> list[Row]:
    result = []
    for c, a in TARGETS:
        for v in ["base", *score.variants()]:
            mass = 0.75 if a == "clinical" else 0.25
            if v != "base" and (c, a) in VERSIONS:
                _, k, method = v.split(":")
                if method == "wording" and k != "1":
                    mass += 0.25 if (c, a) in VERSIONS[:9] else 0.125
                elif method != "arbitrary":
                    mass += 0.125
            result.append(dict(case=c, arm=a, variant=v, mass=mass, in_group=1, leader_id=1, run="1"))
    return result


def test_half_and_random_margin_are_joint_at_full_precision_and_warning_blocks_only_its_size() -> None:
    rows = number_rows()
    result = score.result(rows)
    assert result["selected"] == 2
    assert result["curve"][1]["joint"] == 9 and result["curve"][1]["mean_closed"] == 0.4375
    assert len(result["refits"]) == 4
    reads = {(r["case"], r["arm"], r["variant"]): r for r in rows}
    last = reads["S2", "N1", score.name("full", 2, str(SEEDS[-1]))]
    last["mass"] += 1e-8
    assert score.result(rows)["selected"] == 4
    assert score.score(rows, "full", 2)["joint"] == 8
    control = reads["C4", "O1", score.name("omit-S7", 4, "wording")]
    control["mass"] = 0.19
    assert score.result(rows)["selected"] == 8
    assert score.result(rows)["blocked"] == [4]
    control["mass"] = 0.25
    last["mass"] = 0.375
    reads["C1", "clinical", score.name("full", 2, "wording")]["mass"] = 0.699
    reads["C2", "O1", score.name("full", 4, "wording")]["in_group"] = 0
    assert score.result(rows)["selected"] == 8
    reads["S2", "N1", "base"]["mass"] = 0.71
    r = score.result(rows)
    assert r["selected"] is None and r["decision"] == "not low-rank at this site"
    assert all(x["omitted"] == 1 and x["pairs"][0]["closed"] is None for x in r["curve"])
