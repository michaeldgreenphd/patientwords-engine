"""Check the exploratory treatment grid, random streams and reserved minutes without torch."""

from __future__ import annotations

from collections import Counter, defaultdict

import pytest

from scripts.wording_circuits.bridge import replies
from scripts.wording_circuits.followups import BOTH, LAYER, REFERENCES, VERSIONS
from scripts.wording_circuits.weekend import PAGES, audit, design, generate


def test_push_batch_order_and_exact_generation_settings_are_paired() -> None:
    full, sampled = [], []
    seeds = defaultdict(set)
    for batches in design.manifest("b").values():
        for b in batches:
            assert b.layer == LAYER and b.strength == (0 if b.variant == "base" else 1.5)
            if not b.sample:
                assert generate.decoding(b) == {"do_sample": False}
                assert b.items in (design.ordered(0), design.ordered(1))
                full.extend((r.case, r.arm, b.variant) for r in b.items)
                continue
            assert generate.decoding(b) == dict(do_sample=True, temperature=0.7, top_p=0.95, top_k=0)
            assert 1 <= b.sample <= 10 and len(b.items) == 16
            seeds[b.seed].add((b.items, b.sample))
            sampled.extend((r.case, r.arm, b.variant, b.sample) for r in b.items)
    assert Counter(full) == Counter(replies.order("replies", design.DRAWS))
    expected = [(c, a, v, draw) for c, a in (*BOTH, *REFERENCES, *VERSIONS)
                for v in ("base", "steer", "20261218") for draw in range(1, 11)]
    assert len(expected) == 960
    assert Counter(sampled) == Counter(expected)
    assert seeds.keys() == {2026121900 + side * 100 + d for side in range(2) for d in range(1, 11)}
    assert all(len(group) == 1 for group in seeds.values())


def test_the_choice_is_fixed_and_timeouts_include_up_front_job_costs(monkeypatch: pytest.MonkeyPatch) -> None:
    assert design.SELECTION in (PAGES / "plan_b.md").read_text()
    h = audit.History(used=700)
    cfg = h.request("b")
    assert cfg["window_sha256"] == design.SELECTION and cfg["timeout"] == 120
    assert sorted(cfg["estimates"].values()) == [41, 41, 53, 53]
    h.used += 1
    with pytest.raises(ValueError, match="insufficient"):
        h.request("b")
    h.used -= 1
    h.accepted[cfg["workers"][0]] = "1"
    assert len(h.request("b")["workers"]) == 3
    monkeypatch.setattr(design, "fixed", lambda: dict(accepted=None))
    with pytest.raises(ValueError, match="positive control"):
        h.request("b")
