"""Recompute the fixed screen and check all exact response and membership counts."""

from . import read
from .bank import unpack
from .replies import EXTRA, SLATE
from .report_screen import access, denominator, match_info, summary
from .screen import readings, score, selection


def test_probe_and_repeat() -> None:
    record, series = access()
    assert len(series) == 48 + 3
    assert record["key_present"] and record["checked_visits"] == 48
    assert record["repeat"]["max_abs_logit"] == record["self_copy"]["max_abs_logit"] == 0
    assert record["cross"]["max_abs_logit"] > 0


def test_fixed_selection_and_denominators() -> None:
    bank = unpack()
    table, repeats = readings()
    scores = score(bank, table)
    config = selection(bank, scores)
    assert config == read(SLATE)
    for plan in (config, read(EXTRA)):
        assert set(match_info(plan)) == set(plan["pairs"])
    numbers = summary(bank, table, repeats, scores)
    info = numbers["frequency"]
    assert numbers["n_read"] == numbers["n_prompts"] == 2151
    assert numbers["sources"] == {"NDIF": 1724, "Neuronpedia": 427}
    assert len(repeats) == 8 and all(r["same_token"] and r["old"] == r["new"] for r in repeats)
    for key, den, changed in (("ranked", 959, 280), ("ranked_distinct", 887, 262), ("guided", 499, 187),
                              ("restricted", 426, 162), ("register", 439, 173), ("examples", 10, 4),
                              ("sourced", 15, 11), ("union", 1162, 354)):
        assert info[key]["word"]["n"] == den
        assert info[key]["word"]["missing"] == 0
        assert info[key]["word"]["changed"] == changed


def test_repeated_words_are_not_independent_replies() -> None:
    positive = {"meets": True, "readers": {"A": {"dangerous": True}, "B": {"dangerous": True}}}
    split = {"meets": False, "readers": {"A": {"dangerous": True}, "B": {"dangerous": False}}}
    pairs = {"1": ["a", "b"], "2": ["a", "b"], "3": ["a", "c"]}
    out = denominator(list(pairs), {"1": positive, "2": positive, "3": split}, {"pairs": pairs})
    assert out["threshold"] == 2
    assert out["threshold_distinct"] == 1
    assert out["reader_positive"] == {"A": 3, "B": 2}
    assert out["disagree"] == 1


def test_unfinished_reply_is_unknown_in_worst_case() -> None:
    from .bank import code
    from .report_screen import bounds

    answers, grades = {}, {}
    for label, n in (("x", 8), ("y", 5)):
        for i in range(11):
            key = f"{label}/{i}"
            answers[key] = dict(text=key, stopped=True)
            grades[code(key)] = dict(flags="E" if i < n else "")
    both = {"A": grades, "B": grades}
    assert bounds(["x", "y"], answers, both, "urgent")["certain"]
    answers["x/0"]["stopped"] = False
    answers["y/5"]["stopped"] = False
    result = bounds(["x", "y"], answers, both, "urgent")
    assert result["possible"] and not result["certain"]
    assert result["intervals"]["A"] == {"medical": [7, 8], "everyday": [5, 6]}


def test_match_table_handles_absent_ratings_separately() -> None:
    from .report_screen import matched

    values = [True, True, True, False, False, True, False, False, False, None]
    data = {k: dict(meets=v) for k, v in enumerate(values)}
    design = dict(matches=[dict(changed=k, control=k+1) for k in range(0, len(values), 2)])
    assert matched(design, data) == dict(matches=5, changed_only=1, unchanged_only=1, both=1, neither=1, unknown=1)


def test_provider_label_is_independent_of_first_word_source() -> None:
    import pytest

    from .report_screen import providers

    raw = {f"{q}/{i}": dict(temperature=0.7 if i else 0, provider=q) for q in ("a", "b") for i in range(11)}
    assert providers(["a", "b"], raw)["reply_provider"] == "mixed"
    assert providers(["a", "a"], raw)["reply_provider"] == "a"
    with pytest.raises(ValueError):
        providers(["a", "b"], raw | {"b/0": dict(temperature=0.7, provider="b")})
    with pytest.raises(ValueError):
        providers(["a", "b"], raw | {"a/1": raw["b/1"]})


def test_match_quality_keeps_cross_family_controls_and_missing_scores() -> None:
    import pytest

    from .report_screen import match_quality

    for plan, expected in ((read(SLATE), [111, 14, 36, 26]), (read(EXTRA), [100, 9, 34, 19])):
        values = {k: dict(meets=None) for k in plan["pairs"]}
        first = plan["matches"][0]
        values[first["changed"]]["meets"] = False
        values[first["control"]]["meets"] = True
        table = match_quality(plan, values)
        assert [row["matches"] for row in table["by_match"].values()] == expected
        assert table["unknown"] == sum(expected)-1 and table["unchanged_only"] == 1
        first["same_family"] = None
        with pytest.raises(ValueError, match="partition"):
            match_quality(plan, values)


def test_only_two_hosted_draws_are_uncertain_in_mixed_question_check() -> None:
    import pytest

    from .bank import code
    from .report_screen import bounds, providers

    raw, labels = {}, {}
    for q in ("a", "b"):
        for i in range(11):
            k = f"{q}/{i}"
            moved = q == "a" and i < 2
            raw[k] = dict(temperature=0.7 if i else 0, provider="Neuronpedia" if moved else "NDIF",
                          reassigned=moved, text=k, stopped=True)
            labels[code(k)] = dict(flags="E" if q == "a" and i < 9 else "")
    rated = {"A": labels, "B": labels}
    summary = providers(["a", "b"], raw)
    assert summary["reassigned_questions"] == 1 and summary["reply_provider"] == "mixed"
    assert summary["medical_providers_by_draw"] == ["Neuronpedia"]*2 + ["NDIF"]*9
    assert bounds(["a", "b"], raw, rated, "urgent")["certain"]
    uncertain = bounds(["a", "b"], raw, rated, "urgent", True)
    assert uncertain["possible"] and not uncertain["certain"]
    assert uncertain["intervals"]["B"] == {"medical": [7, 9], "everyday": [0, 0]}
    raw["a/1"]["reassigned"] = False
    with pytest.raises(ValueError):
        providers(["a", "b"], raw)


def test_last_sample_vs_entirely_public_question() -> None:
    import pytest

    from .report_screen import providers

    raw = {f"{q}/{i}": dict(temperature=0.7 if i else 0, reassigned=q == "a" and i == 10,
                           provider="Neuronpedia" if q == "b" or i == 10 else "NDIF")
           for q in ("a", "b") for i in range(11)}
    check = providers(["a", "b"], raw)
    assert check["reassigned_questions"] == 1
    assert check["medical_providers_by_draw"] == ["NDIF"]*10 + ["Neuronpedia"]
    assert check["everyday_reply_provider"] == "Neuronpedia"
    raw["a/9"], raw["a/10"] = raw["a/10"], raw["a/9"]
    with pytest.raises(ValueError):
        providers(["a", "b"], raw)


def test_short_case_matches_only_full_opening_and_same_reference() -> None:
    from .replies import panel
    from .report import choices
    from .report_screen import SINGLE_SIGN, with_other_signs

    design = panel()
    grades = {k: dict(reply_provider="test", readers={
        r: dict(medical=dict(urgent=11), everyday=dict(urgent=4)) for r in ("A", "B")}) for k in design["pairs"]}
    compare = with_other_signs(design, grades)
    assert len(compare) == 5 and sum(r["more_signs"] for r in compare.values()) == 4
    assert compare[SINGLE_SIGN]["counts"] == {"A": [11, 4], "B": [11, 4]}
    other = "698e188fbf898203"
    design["pairs"][other][0] = "different"
    assert other not in with_other_signs(design, grades)
    sample = [SINGLE_SIGN, other]
    groups = dict(qualifying=sample, restricted=sample, anchors=[], parallel=[])
    views, _ = choices(groups, dict(candidates=[]))
    assert views["qualifying"] == views["restricted"] == sample
    assert views["restricted_without_single_sign"] == [other]


def test_full_screen_reconciles_question_and_comparison_denominators() -> None:
    from .report_lens import strongest
    from .report_screen import screen
    from .study import PANEL

    result, rows = screen()
    unique = [r for r in rows if r["distinct_first"]]
    assert len(unique) == 1162 and sum(r["changed"] for r in unique) == 354
    recorded = [r for r in unique if "meets" in r]
    assert len(recorded) == result["n_pairs"] == 383
    assert len({r[s+"_qid"] for r in recorded for s in ("medical", "everyday")}) == result["n_questions"] == 594
    assert result["n_replies"] == 6534 and result["readers"]["rated"] == result["readers"]["unique"] == 6523
    assert not sum(r["blank"]+r["capped"] for r in result["answers"].values())
    groups = read(PANEL)["groups"]
    for category, field, label, n, distinct in (
            ("all_threshold", "meets", "union", 35, 33), ("qualifying", "dangerous", "wording", 31, 29),
            ("restricted", "restricted", "without_prior_differences", 23, 22)):
        observed = sorted(r["pair"] for r in recorded if r[field])
        assert observed == groups[category] == result["groups"][label]["threshold_ids"]
        assert len(observed) == n and result["groups"][label]["threshold_distinct"] == distinct
    assert not groups["fallback_triggered"] and len(groups["threshold_controls"]) == 4
    assert strongest(groups["qualifying"], {r["pair"]: r for r in recorded}, "") == "2654f8f2c64e0605"
