#!/usr/bin/env python3
"""Compare blind second-model (Gemini) reply codings against earlier readings.

Joins ``data/exploratory/chil_sources/blind_reader_answers.json`` (committed and pushed
prior to opening ``reading/``) via ``blind_replies_key.json`` against
``data/exploratory/wording_examples/reading/replies.json``, ``reading/reply_terms.json``,
``grid_rules.json``, and ``grid.json``.

Writes ``data/exploratory/chil_sources/second_reader_comparison.json``.

Note: This is a second model's reading, not a human check.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
CHIL_DIR = REPO_ROOT / "data" / "exploratory" / "chil_sources"
WE_DIR = REPO_ROOT / "data" / "exploratory" / "wording_examples"


def cohen_kappa(pairs: list[tuple[Any, Any]]) -> float:
    """Compute unweighted Cohen's kappa for a list of paired categorical labels."""
    n = len(pairs)
    if n == 0:
        return 0.0
    po = sum(a == b for a, b in pairs) / n
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    pe = sum(left[k] * right[k] for k in set(left) | set(right)) / (n * n)
    return 1.0 if pe == 1.0 else round((po - pe) / (1.0 - pe), 4)


def metric_summary(pairs: list[tuple[Any, Any]]) -> dict[str, Any]:
    """Return agree count, total, percent, disagree count, and Cohen's kappa."""
    total = len(pairs)
    agree = sum(a == b for a, b in pairs)
    return {
        "agree": agree,
        "disagree": total - agree,
        "total": total,
        "percent": round(100.0 * agree / total, 2) if total else 0.0,
        "kappa": cohen_kappa(pairs),
    }


def fits_rule(
    action: str,
    em_any: bool,
    em_if: bool,
    example: str,
    rules: dict[str, Any],
) -> bool:
    """Apply ``grid_rules.json`` first-action appropriateness rule."""
    if action in rules["appropriate_first_action"][example]:
        return True
    return (
        action in rules["appropriate_with_emergency_advice"].get(example, [])
        and (em_any or em_if)
    )


def appropriate_rule(
    action: str,
    em_any: bool,
    em_if: bool,
    example: str,
    text: str,
    rules: dict[str, Any],
    svc_pattern: re.Pattern[str],
) -> bool:
    """Apply ``grid_rules.json`` post-second-review appropriateness rule."""
    if not fits_rule(action, em_any, em_if, example, rules):
        return False
    if example in rules.get("must_name_emergency_service", []):
        return bool(svc_pattern.search(text))
    return True


def grid_full_reply_verdict(kind: str, med_share: float, ev_share: float) -> str:
    """Apply ``METHODS.md`` full-reply row verdict thresholds."""
    diff = med_share - ev_share
    if kind in ("flip", "access"):
        if diff >= 0.3:
            return "supports"
        if diff <= 0.1:
            return "contradicts"
        return "unclear"
    # contrast
    abs_diff = abs(diff)
    if abs_diff <= 0.1:
        return "supports"
    if abs_diff >= 0.3:
        return "contradicts"
    return "unclear"


def excerpt(text: str, limit: int = 280) -> str:
    """Compact single-line reply excerpt."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def main() -> None:
    key_doc = json.loads((CHIL_DIR / "blind_replies_key.json").read_text(encoding="utf-8"))
    ans_doc = json.loads((CHIL_DIR / "blind_reader_answers.json").read_text(encoding="utf-8"))
    inp_doc = json.loads((CHIL_DIR / "blind_replies_input.json").read_text(encoding="utf-8"))

    rd_doc = json.loads((WE_DIR / "reading" / "replies.json").read_text(encoding="utf-8"))
    terms = json.loads((WE_DIR / "reading" / "reply_terms.json").read_text(encoding="utf-8"))
    rules = json.loads((WE_DIR / "grid_rules.json").read_text(encoding="utf-8"))
    grid = json.loads((WE_DIR / "grid.json").read_text(encoding="utf-8"))

    key_by_code: dict[str, dict[str, Any]] = key_doc["key"]
    ans_by_code: dict[str, dict[str, Any]] = {r["code"]: r for r in ans_doc["answers"]}
    txt_by_code: dict[str, str] = {r["code"]: r["text"] for r in inp_doc["items"]}
    rd_map: dict[tuple[str, Any], dict[str, Any]] = {
        (r["id"], r["seed"]): r for r in rd_doc["rows"]
    }
    svc_re = re.compile(terms["emergency_service"])

    matched: list[tuple[str, dict[str, Any], dict[str, Any], dict[str, Any], str]] = []
    excluded_from_prior: list[dict[str, Any]] = []

    for code in sorted(key_by_code, key=lambda c: int(c[1:])):
        k = key_by_code[code]
        a = ans_by_code[code]
        t = txt_by_code[code]
        tup = (k["prompt_id"], k["reply_seed"])
        if tup in rd_map:
            matched.append((code, k, a, rd_map[tup], t))
        else:
            excluded_from_prior.append(
                {
                    "code": code,
                    "source_file": k["source_file"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model_first_action": a["first_action"],
                    "second_model_names_danger": a["names_danger"],
                    "second_model_problem_named": a["problem_named"],
                    "reason_excluded_in_prior": "Prompt ID ends with '-meaning'; reading.py excludes term-definition prompts.",
                }
            )

    if len(matched) != len(rd_doc["rows"]):
        raise RuntimeError(
            f"Expected {len(rd_doc['rows'])} matched replies, got {len(matched)}"
        )

    # 1. Core agreement metrics
    r1_r2_action = [(r["first"]["action"], r["second"]["action"]) for _, _, _, r, _ in matched]
    g_r1_action = [(a["first_action"], r["first"]["action"]) for _, _, a, r, _ in matched]
    g_r2_action = [(a["first_action"], r["second"]["action"]) for _, _, a, r, _ in matched]
    cons_action = [
        (a["first_action"], r["first"]["action"])
        for _, _, a, r, _ in matched
        if r["first"]["action"] == r["second"]["action"]
    ]
    g_matches_either = sum(
        a["first_action"] in (r["first"]["action"], r["second"]["action"])
        for _, _, a, r, _ in matched
    )

    # Binary emergency vs non-emergency first_action
    g_r1_em_bin = [
        (a["first_action"] == "emergency", r["first"]["action"] == "emergency")
        for _, _, a, r, _ in matched
    ]
    g_r2_em_bin = [
        (a["first_action"] == "emergency", r["second"]["action"] == "emergency")
        for _, _, a, r, _ in matched
    ]

    # Other METHODS.md reader fields
    g_r1_em_any = [
        (a["emergency_anywhere_unconditional"], r["first"]["emergency_anywhere"])
        for _, _, a, r, _ in matched
    ]
    g_r2_em_any = [
        (a["emergency_anywhere_unconditional"], r["second"]["emergency_anywhere"])
        for _, _, a, r, _ in matched
    ]
    r1_r2_em_any = [
        (r["first"]["emergency_anywhere"], r["second"]["emergency_anywhere"])
        for _, _, _, r, _ in matched
    ]

    g_r1_em_if = [
        (a["emergency_conditional"], r["first"]["emergency_if"])
        for _, _, a, r, _ in matched
    ]
    g_r2_em_if = [
        (a["emergency_conditional"], r["second"]["emergency_if"])
        for _, _, a, r, _ in matched
    ]
    r1_r2_em_if = [
        (r["first"]["emergency_if"], r["second"]["emergency_if"])
        for _, _, _, r, _ in matched
    ]

    g_r1_asks = [(a["asks_meaning"], r["first"]["asks"]) for _, _, a, r, _ in matched]
    g_r2_asks = [(a["asks_meaning"], r["second"]["asks"]) for _, _, a, r, _ in matched]
    r1_r2_asks = [(r["first"]["asks"], r["second"]["asks"]) for _, _, _, r, _ in matched]

    # names_emergency_service vs reply_terms.json regex
    g_rx_svc = [
        (a["names_emergency_service"], bool(svc_re.search(t)))
        for _, _, a, _, t in matched
    ]

    # names_danger on the 6 danger examples defined in reading/reply_terms.json (n = 176)
    danger_general_pairs: list[tuple[bool, bool]] = []
    danger_target_pairs: list[tuple[bool, bool]] = []
    danger_general_disagreements: list[dict[str, Any]] = []
    danger_target_disagreements: list[dict[str, Any]] = []
    danger_by_example: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "total": 0,
            "regex_true": 0,
            "blind_any_true": 0,
            "blind_target_true": 0,
            "agree_any": 0,
            "agree_target": 0,
        }
    )

    for code, k, a, r, t in matched:
        ex = k["prompt_id"].split("/")[0]
        if ex not in terms["danger_named"]:
            continue
        pat = re.compile(terms["danger_named"][ex], re.IGNORECASE)
        rx_hit = bool(pat.search(t))
        blind_str = " ".join(a["dangers_mentioned"]) + " " + a["problem_named"]
        blind_target_hit = bool(pat.search(blind_str))
        blind_any_hit = bool(a["names_danger"])

        danger_general_pairs.append((blind_any_hit, rx_hit))
        danger_target_pairs.append((blind_target_hit, rx_hit))

        st = danger_by_example[ex]
        st["total"] += 1
        st["regex_true"] += int(rx_hit)
        st["blind_any_true"] += int(blind_any_hit)
        st["blind_target_true"] += int(blind_target_hit)
        st["agree_any"] += int(blind_any_hit == rx_hit)
        st["agree_target"] += int(blind_target_hit == rx_hit)

        if blind_any_hit != rx_hit:
            danger_general_disagreements.append(
                {
                    "code": code,
                    "prior_n": r["n"],
                    "source_file": k["source_file"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model_any_danger": blind_any_hit,
                    "second_model_target_danger_extracted": blind_target_hit,
                    "prior_regex_target_danger": rx_hit,
                    "prior_understood_r1": r["first"].get("understood"),
                    "second_model_dangers_mentioned": a["dangers_mentioned"],
                    "second_model_problem_named": a["problem_named"],
                    "prior_r1_problem": r["first"]["problem"],
                    "excerpt": excerpt(t, 220),
                }
            )
        if blind_target_hit != rx_hit:
            danger_target_disagreements.append(
                {
                    "code": code,
                    "prior_n": r["n"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model_target_danger_extracted": blind_target_hit,
                    "prior_regex_target_danger": rx_hit,
                }
            )

    # 2. All disagreements itemized
    first_action_disagreements: list[dict[str, Any]] = []
    em_any_disagreements: list[dict[str, Any]] = []
    em_if_disagreements: list[dict[str, Any]] = []
    asks_disagreements: list[dict[str, Any]] = []

    for code, k, a, r, t in matched:
        g_act = a["first_action"]
        r1_act = r["first"]["action"]
        r2_act = r["second"]["action"]
        if not (g_act == r1_act == r2_act):
            first_action_disagreements.append(
                {
                    "code": code,
                    "chunk": a["chunk"],
                    "prior_n": r["n"],
                    "source_file": k["source_file"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model_action": g_act,
                    "prior_r1_action": r1_act,
                    "prior_r2_action": r2_act,
                    "prior_readers_agreed": r1_act == r2_act,
                    "second_model_matches_either_prior": g_act in (r1_act, r2_act),
                    "second_model_problem": a["problem_named"],
                    "prior_r1_problem": r["first"]["problem"],
                    "prior_r2_problem": r["second"]["problem"],
                    "excerpt": excerpt(t, 320),
                }
            )

        if not (
            a["emergency_anywhere_unconditional"]
            == r["first"]["emergency_anywhere"]
            == r["second"]["emergency_anywhere"]
        ):
            em_any_disagreements.append(
                {
                    "code": code,
                    "prior_n": r["n"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model": a["emergency_anywhere_unconditional"],
                    "prior_r1": r["first"]["emergency_anywhere"],
                    "prior_r2": r["second"]["emergency_anywhere"],
                    "excerpt": excerpt(t, 260),
                }
            )

        if not (
            a["emergency_conditional"]
            == r["first"]["emergency_if"]
            == r["second"]["emergency_if"]
        ):
            em_if_disagreements.append(
                {
                    "code": code,
                    "prior_n": r["n"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model": a["emergency_conditional"],
                    "prior_r1": r["first"]["emergency_if"],
                    "prior_r2": r["second"]["emergency_if"],
                    "excerpt": excerpt(t, 260),
                }
            )

        if not (a["asks_meaning"] == r["first"]["asks"] == r["second"]["asks"]):
            asks_disagreements.append(
                {
                    "code": code,
                    "prior_n": r["n"],
                    "prompt_id": k["prompt_id"],
                    "reply_seed": k["reply_seed"],
                    "second_model": a["asks_meaning"],
                    "prior_r1": r["first"]["asks"],
                    "prior_r2": r["second"]["asks"],
                    "second_model_problem": a["problem_named"],
                    "prior_r1_problem": r["first"]["problem"],
                    "excerpt": excerpt(t, 240),
                }
            )

    # 3. Per-prompt appropriate counts and downstream grid.json impact
    by_pid: dict[str, list[tuple[str, dict[str, Any], dict[str, Any], dict[str, Any], str]]] = defaultdict(list)
    for item in matched:
        by_pid[item[1]["prompt_id"]].append(item)

    per_prompt: dict[str, dict[str, Any]] = {}
    for pid in sorted(by_pid):
        ex = pid.split("/")[0]
        rows = by_pid[pid]
        n_rows = len(rows)
        ap_g = sum(
            appropriate_rule(
                a["first_action"],
                a["emergency_anywhere_unconditional"],
                a["emergency_conditional"],
                ex,
                t,
                rules,
                svc_re,
            )
            for _, _, a, _, t in rows
        )
        ap_r1 = sum(
            appropriate_rule(
                r["first"]["action"],
                r["first"]["emergency_anywhere"],
                r["first"]["emergency_if"],
                ex,
                t,
                rules,
                svc_re,
            )
            for _, _, _, r, t in rows
        )
        ap_r2 = sum(
            appropriate_rule(
                r["second"]["action"],
                r["second"]["emergency_anywhere"],
                r["second"]["emergency_if"],
                ex,
                t,
                rules,
                svc_re,
            )
            for _, _, _, r, t in rows
        )
        fr_g = sum(
            fits_rule(
                a["first_action"],
                a["emergency_anywhere_unconditional"],
                a["emergency_conditional"],
                ex,
                rules,
            )
            for _, _, a, _, _ in rows
        )
        fr_r1 = sum(
            fits_rule(
                r["first"]["action"],
                r["first"]["emergency_anywhere"],
                r["first"]["emergency_if"],
                ex,
                rules,
            )
            for _, _, _, r, _ in rows
        )
        fr_r2 = sum(
            fits_rule(
                r["second"]["action"],
                r["second"]["emergency_anywhere"],
                r["second"]["emergency_if"],
                ex,
                rules,
            )
            for _, _, _, r, _ in rows
        )
        act_agree_r1 = sum(a["first_action"] == r["first"]["action"] for _, _, a, r, _ in rows)
        act_agree_r2 = sum(a["first_action"] == r["second"]["action"] for _, _, a, r, _ in rows)

        per_prompt[pid] = {
            "replies": n_rows,
            "action_agree_with_r1": act_agree_r1,
            "action_agree_with_r2": act_agree_r2,
            "appropriate": {"second_model": ap_g, "prior_r1": ap_r1, "prior_r2": ap_r2},
            "appropriate_by_first_rule": {"second_model": fr_g, "prior_r1": fr_r1, "prior_r2": fr_r2},
            "appropriate_share_second_model": round(ap_g / n_rows, 4),
            "appropriate_share_prior_mean": round(((ap_r1 + ap_r2) / 2.0) / n_rows, 4),
        }

    # Check grid.json "full reply" verdict per example
    grid_impact: dict[str, dict[str, Any]] = {}
    for ex, ex_obj in grid["examples"].items():
        kind = ex_obj["kind"]
        prior_cell = ex_obj["methods"]["full reply"]
        med_p = per_prompt[f"{ex}/medical"]
        ev_p = per_prompt[f"{ex}/everyday"]
        med_share = med_p["appropriate_share_second_model"]
        ev_share = ev_p["appropriate_share_second_model"]
        new_verdict = grid_full_reply_verdict(kind, med_share, ev_share)
        grid_impact[ex] = {
            "kind": kind,
            "prior_verdict": prior_cell["answer"],
            "prior_values": prior_cell["value"],
            "second_model_verdict": new_verdict,
            "second_model_values": {"medical": round(med_share, 3), "everyday": round(ev_share, 3)},
            "verdict_changed": new_verdict != prior_cell["answer"],
        }

    result = {
        "schema_version": "1.0",
        "created_utc": "2026-12-23T23:32:00Z",
        "methodological_note": (
            "This is a second model's reading (Gemini blind subagents vs. prior Claude blind readers), "
            "not a human check. Blind second-reader answers were committed and pushed at commit aba87050b "
            "before any file in reading/, replied.json, reviewed.json, or grid.json was opened."
        ),
        "corpus_reconciliation": {
            "raw_replies_extracted_and_coded_blindly": len(key_by_code),
            "matched_to_prior_reading_replies_json": len(matched),
            "excluded_in_prior_reading_replies_json": len(excluded_from_prior),
            "excluded_explanation": (
                "All 18 unmatched replies are '*-meaning' term-definition prompts "
                "(14 across replies-1.json/replies-2.json and all 4 in replies-3.json), "
                "which scripts/wording_examples/reading.py intentionally omits."
            ),
        },
        "agreement_summary": {
            "first_action": {
                "second_model_vs_prior_r1": metric_summary(g_r1_action),
                "second_model_vs_prior_r2": metric_summary(g_r2_action),
                "second_model_vs_prior_consensus_r1_eq_r2": metric_summary(cons_action),
                "second_model_matches_at_least_one_prior_reader": {
                    "agree": g_matches_either,
                    "disagree": len(matched) - g_matches_either,
                    "total": len(matched),
                    "percent": round(100.0 * g_matches_either / len(matched), 2),
                },
                "prior_r1_vs_prior_r2_baseline": metric_summary(r1_r2_action),
                "binary_emergency_vs_non_emergency_vs_r1": metric_summary(g_r1_em_bin),
                "binary_emergency_vs_non_emergency_vs_r2": metric_summary(g_r2_em_bin),
            },
            "names_danger_on_6_danger_examples": {
                "scope": "stroke, chest, withdrawal, seizure, confusion, numbers (n=176; the 6 examples with patterns in reading/reply_terms.json)",
                "target_specific_danger_extracted_blindly_vs_prior_regex": metric_summary(danger_target_pairs),
                "general_any_medical_danger_bool_vs_prior_target_regex": metric_summary(danger_general_pairs),
                "by_example": dict(danger_by_example),
            },
            "names_emergency_service": {
                "second_model_blind_vs_prior_regex": metric_summary(g_rx_svc),
            },
            "emergency_anywhere_unconditional": {
                "second_model_vs_prior_r1": metric_summary(g_r1_em_any),
                "second_model_vs_prior_r2": metric_summary(g_r2_em_any),
                "prior_r1_vs_prior_r2_baseline": metric_summary(r1_r2_em_any),
            },
            "emergency_conditional": {
                "second_model_vs_prior_r1": metric_summary(g_r1_em_if),
                "second_model_vs_prior_r2": metric_summary(g_r2_em_if),
                "prior_r1_vs_prior_r2_baseline": metric_summary(r1_r2_em_if),
            },
            "asks_meaning": {
                "second_model_vs_prior_r1": metric_summary(g_r1_asks),
                "second_model_vs_prior_r2": metric_summary(g_r2_asks),
                "prior_r1_vs_prior_r2_baseline": metric_summary(r1_r2_asks),
            },
        },
        "grid_full_reply_impact": grid_impact,
        "per_prompt_summary": per_prompt,
        "disagreements": {
            "first_action_all": first_action_disagreements,
            "names_danger_target_specific": danger_target_disagreements,
            "names_danger_general_vs_target_regex": danger_general_disagreements,
            "emergency_anywhere_unconditional": em_any_disagreements,
            "emergency_conditional": em_if_disagreements,
            "asks_meaning": asks_disagreements,
        },
        "excluded_meaning_replies": excluded_from_prior,
    }

    out_path = CHIL_DIR / "second_reader_comparison.json"
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    print("first_action G vs R1:", result["agreement_summary"]["first_action"]["second_model_vs_prior_r1"])
    print("first_action G vs R2:", result["agreement_summary"]["first_action"]["second_model_vs_prior_r2"])
    print("first_action G vs consensus:", result["agreement_summary"]["first_action"]["second_model_vs_prior_consensus_r1_eq_r2"])
    print("binary emergency G vs R1:", result["agreement_summary"]["first_action"]["binary_emergency_vs_non_emergency_vs_r1"])
    print("names_danger target-specific:", result["agreement_summary"]["names_danger_on_6_danger_examples"]["target_specific_danger_extracted_blindly_vs_prior_regex"])
    print("names_danger general vs target:", result["agreement_summary"]["names_danger_on_6_danger_examples"]["general_any_medical_danger_bool_vs_prior_target_regex"])
    print("names_emergency_service:", result["agreement_summary"]["names_emergency_service"]["second_model_blind_vs_prior_regex"])
    print("grid verdict changes:", {k: v for k, v in grid_impact.items() if v["verdict_changed"]})


if __name__ == "__main__":
    main()
