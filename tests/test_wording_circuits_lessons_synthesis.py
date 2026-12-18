"""Check exploratory cross-method denominators and distinct warnings without a model."""

from scripts.wording_circuits.lessons import synthesis


def test_warning_union_counts_a_lost_lead_and_a_falling_sum_once() -> None:
    values = [(0.5, 0.3, 1, 0), (0.5, 0.3, 1, 1), (0.25, 0.27, 1, 0), (0.4, 0.8, 0, 1)]
    assert synthesis.warnings(values) == dict(n="4", gains="1", losses="2", lower="2", falls="2", rises="1",
                                             warnings="3")


def test_public_comparison_uses_the_same_held_out_inputs_as_steering() -> None:
    rows = synthesis.original()
    assert len(rows) == 32
    result = synthesis.compare()
    assert result["rewrite_cases_n"] == result["reply_cases_n"] == "12"
    assert result["rewrite_controls_n"] == result["reply_controls_n"] == "8"
