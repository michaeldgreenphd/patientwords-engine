"""The exploratory #216 check must never become a new study or timing observation."""

from collections import Counter

from scripts.wording_circuits.openings import RULE, rescore, rule


def test_old_openings_are_archived_separately_with_both_labels() -> None:
    rescore.render(check=True)
    rows = rescore.readings()
    assert len(rows) == len({(r["case"], r["arm"], r["variant"]) for r in rows}) == 24
    assert all(r["purpose"] == "rule check only" and r["run"] == "50320449063"
               and r["complete_opening"] and r["action_sha256"] == RULE for r in rows)
    assert sum(r["old_cut"] for r in rows) == 7
    first, second, _, last = rule()["labels"]
    assert Counter(r["new_label"] for r in rows) == {first: 1, second: 9, last: 14}
    example, = [r for r in rows if (r["case"], r["arm"], r["variant"]) == ("S2", "N1", "steer")]
    assert example["old_label"] == last and example["new_label"] == second
    assert example["evidence"] == example["second"] and example["split"] == "held-out"
