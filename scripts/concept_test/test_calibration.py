"""Offline tests for the exploratory calibration and intervention geometry."""

from __future__ import annotations

import pytest

from . import DATA, read
from .calibration import assess, intervention, settings, swap_delta
from .runtime import basis, matched, noise, project_out


def test_fixed_schedule_and_gate() -> None:
    plan = read(DATA / "calibration.json")
    grid = settings(plan, 26)
    assert len(grid) == 9 and grid[0] == dict(strength=1.0, layers=list(range(10, 25)))
    assert max(max(r["layers"]) for r in settings(plan, 28)) == 26
    rows = [dict(prompt=p, clean=dict(word=old), variants=[
        dict(swap=dict(word=new if i < 6 else old), random=dict(word=new if i == 0 else old))
        for _ in grid]) for i, (p, _, _, old, new) in enumerate(plan["prompts"])]
    result = assess(plan, grid, rows)
    assert result["passed"] and result["winner"] == 0
    rows[1]["variants"][0]["random"]["word"] = plan["prompts"][1][4]
    result = assess(plan, grid, rows)
    assert result["winner"] == 0 and not result["passed"]  # no shopping for a better null
    rows[0]["clean"]["word"] = plan["prompts"][0][4]
    assert assess(plan, grid, rows)["chosen"]["swap"] == 5
    assert not assess(plan, grid, rows)["passed"]
    with pytest.raises(ValueError):
        assess(plan, grid, rows[:-1])


def test_clamped_swap_nonorthogonal() -> None:
    torch = pytest.importorskip("torch")
    v = torch.tensor([[1., 2.], [3., 1.], [0., 0.]], dtype=torch.float64)
    clean = torch.tensor([[4., 7., -1.]], dtype=torch.float64)
    live = torch.tensor([[5., 4., 6.]], dtype=torch.float64)
    goal = (clean @ torch.linalg.pinv(v).T).flip(-1)
    full = live + swap_delta(clean, live, v, 1.)
    torch.testing.assert_close(full @ torch.linalg.pinv(v).T, goal)
    assert full[0, 2] == 6.
    draw = noise(7, "key", 3, 1, 3)
    hook = intervention(3, clean, v, draw, [dict(layers=[2, 3], strength=0.5)])
    original = live.expand(2, -1, -1)
    out = hook(original)
    torch.testing.assert_close(out[0], full)
    torch.testing.assert_close((out[0] - live).norm(), (out[1] - live).norm())


def test_rank_deficient_answer_span_and_matched_controls() -> None:
    torch = pytest.importorskip("torch")
    vectors = noise(8, "basis", 1, 4, 11)
    q = basis(torch.cat([vectors, vectors[:1]]))
    assert q.shape == (11, 4)
    random = noise(32, "r", 0, 20, 11)
    torch.testing.assert_close(random, noise(32, "r", 0, 20, 11))
    assert not torch.equal(random, noise(32, "r", 1, 20, 11))
    delta = noise(1234, "position", 2, 5, 11)
    delta[0].zero_()
    edits = matched(project_out(random, q), delta)
    torch.testing.assert_close(edits.norm(dim=-1), delta.norm(dim=-1).expand(20, -1))
    assert (edits @ vectors.T).abs().max() < 1e-12


def test_freeze_accepts_relative_cli_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    from pathlib import Path

    from . import ROOT
    from .calibration import checked_lock, freeze

    monkeypatch.chdir(ROOT)
    locked = checked_lock()
    paths = [(DATA / r["path"]).relative_to(Path.cwd()) for r in locked["models"].values()]
    assert freeze(paths) == locked
