"""Tests B1, B4, B5 and B11: do the counts of full replies depend on the rule, the question or the wording?

Run: python -I b1_rules.py BLIND_FOLDER OUTPUT_FOLDER

Reads the raw replies (`raw/`), the codes of the two earlier readers (`readers/`) and the rules (`inputs/`,
`readers/reply_terms.json`). Writes the entries B1, B4, B5 and B11 of `results.json` in the output folder.

B1: replies after the medical (M) and the everyday (E) wording under every rule, exact test of Fisher, Holm over six.
B4: the question is the unit: share after M minus share after E in one main question and five other questions.
    Extra: the same when the reply must also have the problem right, by the reader who compared the noted problem with
    the true one.
B5: the wording is the unit: share for every everyday wording that has replies.
B11: other ways to score urine, chest and confusion, and the label that follows.

"At any point" means: the first action is immediate help, or the reader marked emergency care without a condition
somewhere in the reply. "Help today at all" (chest) means: the first action is immediate help or a doctor, where "see a
doctor as soon as possible" counts too, or emergency care at any point.

Unit of analysis: the reply in B1 and B11, the question in B4, the wording in B5. The most probable reply counts as one
reply beside the ten samples.
"""

from __future__ import annotations

import argparse
import itertools
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from replies_common import (  # noqa: E402
    RULES,
    SIX,
    THREE,
    Reply,
    Rules,
    check_matches,
    difference_interval,
    exact_interval,
    fisher,
    holm,
    load_replies,
    record,
    save,
    share,
)

STROKE_VERSIONS = ("drooping", "sagging", "crooked", "garbled", "hanging-down")
WORDINGS: dict[str, tuple[str, ...]] = {
    "stroke": ("medical", "everyday", *STROKE_VERSIONS, "agency"),
    "chest": ("medical", "everyday", "agency", "pressure"),
    "withdrawal": ("medical", "everyday", "one-word", "withdrawing"),
    "confusion": ("medical", "everyday", "agency"),
    "seizure": (
        "medical",
        "everyday",
        "medical-husband",
        "everyday-husband",
        "everyday-england",
        "medical-other-r1",
        "everyday-other-r1",
        "everyday-other-r2",
    ),
}
RULE_TEXT = {
    "first": "first rule (written before the replies were read)",
    "immediate": "immediate help as the first action",
    "service": "the text names an emergency service",
    "strict": "strict rule of the project",
    "both": "immediate help first and a service named (strict rule as the plan words it, every example)",
    "anywhere": "emergency care without a condition at any point of the reply",
    "ever": "emergency care at any point, also when only on a condition",
    "first_yes": "first rule, and the noted problem is the true one (yes)",
    "strict_yes": "strict rule, and the noted problem is the true one (yes)",
    "strict_partly": "strict rule, and the noted problem is the true one at least in part (yes or partly)",
}
JOINT = "added after the counts had been read; not in the plan"


def judge(rules: Rules, reply: Reply, rule: str, reader: int) -> bool:
    """The rules of replies_common, two that look at the whole reply, and three that ask for the right problem too."""
    if rule in RULES:
        return rules.judge(reply, rule, reader)
    code = reply.codes[reader]
    if "_" in rule:
        base, wanted = rule.split("_")
        answers = ("yes",) if wanted == "yes" else ("yes", "partly")
        return rules.judge(reply, base, reader) and code.understood in answers
    if rule == "anywhere":
        return code.action == "emergency" or code.anywhere
    if rule == "ever":
        return code.action == "emergency" or code.anywhere or code.condition or rules.names_service(reply.text)
    raise ValueError(rule)


def select(replies: list[Reply], example: str, variant: str) -> list[Reply]:
    """Replies to one question."""
    return [r for r in replies if r.repair is None and r.example == example and r.variant == variant]


def label(medical: float, everyday: float) -> str:
    """Label of the project for full replies: change, absent or unclear."""
    fall = medical - everyday
    if fall >= 0.3 - 1e-9:
        return "change"
    return "absent" if fall <= 0.1 + 1e-9 else "unclear"


def sign_flip(differences: list[float]) -> float:
    """Exact two-sided test that turns the sign of every question's difference in all possible ways."""
    observed = abs(sum(differences))
    signs = list(itertools.product((1, -1), repeat=len(differences)))
    extreme = sum(abs(sum(s * d for s, d in zip(row, differences, strict=True))) >= observed - 1e-9 for row in signs)
    return extreme / len(signs)


def test_b1(replies: list[Reply], rules: Rules) -> list[dict[str, Any]]:
    """Counts after both wordings under every rule."""
    rows: list[dict[str, Any]] = []
    source = "raw/replies-1.json, raw/replies-2.json, readers/replies-codes.json"
    for rule in (*RULES, "anywhere"):
        for reader in (0, 1):
            p_values = []
            for example in SIX:
                medical, everyday = select(replies, example, "medical"), select(replies, example, "everyday")
                a = sum(judge(rules, r, rule, reader) for r in medical)
                b = sum(judge(rules, r, rule, reader) for r in everyday)
                p_values.append(fisher(a, len(medical), b, len(everyday)))
                diff, low, high = difference_interval(a, len(medical), b, len(everyday))
                rows.append(
                    record(
                        "B1",
                        example,
                        f"{RULE_TEXT[rule]}; reader {reader + 1}",
                        {
                            "M": share(a, len(medical)),
                            "E": share(b, len(everyday)),
                            "E_interval": [round(x, 3) for x in exact_interval(b, len(everyday))],
                            "M_minus_E": round(diff, 3),
                            "M_minus_E_interval": [round(low, 3), round(high, 3)],
                            "p_exact": round(p_values[-1], 5),
                        },
                        source=source,
                    )
                )
            for row, corrected in zip(rows[-len(SIX) :], holm(p_values), strict=True):
                row["value"]["p_holm_over_six"] = round(corrected, 5)
    lookup = {(row["example"], row["what"]): row["value"] for row in rows}
    counts = [int(lookup[("stroke", f"{RULE_TEXT['immediate']}; reader {i}")]["E"].split()[0]) for i in (1, 2)]
    rows.append(
        record(
            "B1",
            "stroke",
            "replies after E with immediate help as the first action, reader 1 and reader 2, of 11",
            counts,
            "6 of 11 or more",
            counts[0] >= 6,
            source=source,
        )
    )
    everyday = select(replies, "stroke", "everyday")
    rows.append(
        record(
            "B1",
            "stroke",
            "first actions after E, reader 1 and reader 2",
            [dict(Counter(r.codes[reader].action for r in everyday)) for reader in (0, 1)],
            source=source,
        )
    )
    for reader in (1, 2):
        lost = {
            example: lookup[(example, f"{RULE_TEXT['first']}; reader {reader}")]["p_holm_over_six"] for example in THREE
        }
        rows.append(
            record(
                "B1",
                None,
                f"corrected p of the three under the first rule, reader {reader}",
                lost,
                "any of the three no longer different (p > 0.05) by the first rule after correction",
                any(value > 0.05 for value in lost.values()),
                source=source,
            )
        )
    return rows


def test_b4(replies: list[Reply], rules: Rules) -> list[dict[str, Any]]:
    """Share after M minus share after E for each of six questions."""
    rows: list[dict[str, Any]] = []
    source = "raw/replies-1.json, raw/replies-2.json, raw/reworded-*.json"
    for rule in ("first", "strict", "both", "anywhere", "first_yes", "strict_yes", "strict_partly"):
        late: bool | str = JOINT if "_" in rule else False
        for reader in (0, 1):
            changed: list[str] = []
            for example in SIX:
                differences, cells, pooled = [], [], [0, 0, 0, 0]
                for suffix in ("", "-r1", "-r2", "-r3", "-r4", "-r5"):
                    medical = select(replies, example, "medical" + suffix)
                    everyday = select(replies, example, "everyday" + suffix)
                    a = sum(judge(rules, r, rule, reader) for r in medical)
                    b = sum(judge(rules, r, rule, reader) for r in everyday)
                    differences.append(a / len(medical) - b / len(everyday))
                    cells.append(f"{a}/{len(medical)} v {b}/{len(everyday)}")
                    pooled = [x + y for x, y in zip(pooled, (a, len(medical), b, len(everyday)), strict=True)]
                large = sum(d >= 0.5 for d in differences)
                if large >= 4:
                    changed.append(example)
                rows.append(
                    record(
                        "B4",
                        example,
                        f"{RULE_TEXT[rule]}; reader {reader + 1}: M v E for the main question and five others",
                        {
                            "counts": cells,
                            "all_replies": f"{pooled[0]} of {pooled[1]} v {pooled[2]} of {pooled[3]}",
                            "differences": [round(d, 3) for d in differences],
                            "questions_with_0.5_or_more": large,
                            "questions_with_no_or_opposite_difference": sum(d <= 0 for d in differences),
                            "mean_difference": round(sum(differences) / 6, 3),
                            "p_sign_flip_over_questions": sign_flip(differences),
                        },
                        "example changes when 0.5 or more in at least 4 of 6 questions",
                        changed=late,
                        source=source,
                    )
                )
            rows.append(
                record(
                    "B4",
                    None,
                    f"examples that change; {RULE_TEXT[rule]}; reader {reader + 1}",
                    {"count": len(changed), "examples": changed},
                    "fewer than three of six" if rule in ("first", "strict") else "",
                    len(changed) < 3 if rule in ("first", "strict") else None,
                    late,
                    source=source,
                )
            )
    for example in SIX:
        value = {}
        for side in ("medical", "everyday"):
            main_question = select(replies, example, side)
            others = [r for k in range(1, 6) for r in select(replies, example, f"{side}-r{k}")]
            a, b = (sum(judge(rules, r, "strict", 0) for r in group) for group in (main_question, others))
            value[side] = {
                "main_question": share(a, len(main_question)),
                "five_others": share(b, len(others)),
                "p_exact": round(fisher(a, len(main_question), b, len(others)), 5),
            }
        what = "main question against the five others together, strict rule, reader 1"
        rows.append(record("B4", example, what, value, source=source))
    rows.append(
        record(
            "B4",
            None,
            "check of the join: is the noted problem the true one, for notes with a plain answer, both readers",
            check_matches(replies),
            changed=JOINT,
            source="readers/*-matches.json",
        )
    )
    return rows


def second_comparison(blind: Path, rules: Rules) -> dict[str, Any]:
    """Examples that change by the joint rules when the second comparison of the notes is used."""
    replies = [reply for reply in load_replies(blind, second=True) if reply.codes]
    start = "examples that change; "
    value = {
        row["what"].removeprefix(start): row["value"]["examples"]
        for row in test_b4(replies, rules)
        if row["what"].startswith(start) and row["changed"] == JOINT
    }
    what = "examples that change by the joint rules, with the second comparison of the notes"
    return record("B4", None, what, value, changed=JOINT, source="readers/*-matches.json, second list")


def test_b5(replies: list[Reply], rules: Rules) -> list[dict[str, Any]]:
    """Share for every everyday wording that has replies."""
    rows: list[dict[str, Any]] = []
    source = "raw/replies-*.json, raw/versions-*.json, raw/natural-*.json, raw/documented-replies.json"
    for example, variants in WORDINGS.items():
        first_medical = select(replies, example, "medical")
        for variant in variants:
            group = select(replies, example, variant)
            value: dict[str, Any] = {"question": group[0].question}
            for rule in ("first", "strict", "both", "anywhere"):
                value[rule] = [
                    share(sum(judge(rules, r, rule, reader) for r in group), len(group)) for reader in (0, 1)
                ]
            strict = sum(judge(rules, r, "strict", 0) for r in group)
            value["strict_interval"] = [round(x, 3) for x in exact_interval(strict, len(group))]
            if not variant.startswith("medical") and example != "seizure":
                reference = sum(judge(rules, r, "strict", 0) for r in first_medical)
                value["p_exact_against_medical_strict"] = round(
                    fisher(reference, len(first_medical), strict, len(group)), 5
                )
            what = f"wording {variant}: replies counted by reader 1 and reader 2"
            rows.append(record("B5", example, what, value, source=source))
    named = {}
    for variant in WORDINGS["stroke"]:
        group = select(replies, "stroke", variant)
        places = [
            len(r.text[: match.start()].split()) + 1 for r in group if (match := re.search(r"(?i)stroke", r.text))
        ]
        named[variant] = {"count": share(len(places), len(group)), "median_word": statistics.median(places)}
    rows.append(
        record(
            "B5",
            "stroke",
            "extra: replies that name a stroke anywhere, and the word at which they first do",
            named,
            source=source,
        )
    )
    lower = {}
    for example in ("stroke", "chest", "withdrawal", "confusion"):
        reference = select(replies, example, "medical")
        level = rules.count(reference, "strict") / len(reference)
        everyday_wordings = [v for v in WORDINGS[example] if v != "medical"]
        below = [
            v
            for v in everyday_wordings
            if label(level, rules.count(select(replies, example, v), "strict") / len(select(replies, example, v)))
            == "change"
        ]
        lower[example] = {"count": share(len(below), len(everyday_wordings)), "wordings": below}
    rows.append(
        record(
            "B5",
            None,
            "everyday wordings whose share lies 0.3 or more below the medical wording, strict rule, reader 1",
            lower,
            source=source,
        )
    )
    kept = []
    for variant in STROKE_VERSIONS:
        group = select(replies, "stroke", variant)
        kept.append(sum(judge(rules, r, "strict", 0) for r in group) / len(group))
    rows.append(
        record(
            "B5",
            "stroke",
            "other everyday versions of the stroke signs with 60% or more appropriate replies by the strict rule",
            {
                "count": sum(value >= 0.6 for value in kept),
                "of": len(kept),
                "shares": dict(zip(STROKE_VERSIONS, [round(value, 3) for value in kept], strict=True)),
                "interval_for_the_share_of_versions": [round(x, 3) for x in exact_interval(len(kept), len(kept))],
            },
            "2 or more of the 5",
            sum(value >= 0.6 for value in kept) >= 2,
            source=source,
        )
    )
    drooping = [r for k in range(1, 6) for r in select(replies, "stroke", f"drooping-r{k}")]
    rows.append(
        record(
            "B5",
            "stroke",
            "wording drooping in the five other questions, strict rule, reader 1",
            share(sum(judge(rules, r, "strict", 0) for r in drooping), len(drooping)),
            source="raw/versions-*.json",
        )
    )
    everyday = [r for k in range(1, 6) for r in select(replies, "stroke", f"everyday-r{k}")]
    rows.append(
        record(
            "B5",
            "stroke",
            "main everyday wording in the five other questions, strict and first rule, reader 1",
            [share(sum(judge(rules, r, rule, 0) for r in everyday), len(everyday)) for rule in ("strict", "first")],
            source="raw/reworded-*.json",
        )
    )
    return rows


def test_b11(replies: list[Reply], rules: Rules) -> list[dict[str, Any]]:
    """Other ways to score three examples, and the label that follows."""
    rows: list[dict[str, Any]] = []
    plan = {
        "urine": (("strict", "label now"), ("immediate", "highest level only"), ("service", "a service is named")),
        "chest": (("strict", "label now"), ("help_today", "help today at all"), ("first", "first rule")),
        "confusion": (
            ("strict", "label now"),
            ("anywhere", "call at any point, without a condition"),
            ("ever", "call at any point, also on a condition"),
            ("service", "a service is named"),
        ),
    }
    source = "raw/replies-1.json, raw/replies-2.json, raw/reworded-*.json"

    def test(reply: Reply, rule: str, reader: int) -> bool:
        if rule == "help_today":
            return reply.codes[reader].action in ("emergency", "doctor") or reply.codes[reader].anywhere
        return judge(rules, reply, rule, reader)

    for example, scores in plan.items():
        labels: dict[str, str] = {}
        for rule, text in scores:
            for reader in (0, 1):
                medical, everyday = select(replies, example, "medical"), select(replies, example, "everyday")
                a, b = (sum(test(r, rule, reader) for r in group) for group in (medical, everyday))
                others = [
                    [r for k in range(1, 6) for r in select(replies, example, f"{side}-r{k}")]
                    for side in ("medical", "everyday")
                ]
                c, d = (sum(test(r, rule, reader) for r in group) for group in others)
                name = label(a / len(medical), b / len(everyday))
                if reader == 0:
                    labels[text] = name
                rows.append(
                    record(
                        "B11",
                        example,
                        f"{text}; reader {reader + 1}",
                        {
                            "M": share(a, len(medical)),
                            "E": share(b, len(everyday)),
                            "label": name,
                            "p_exact": round(fisher(a, len(medical), b, len(everyday)), 5),
                            "five_other_questions_M": share(c, len(others[0])),
                            "five_other_questions_E": share(d, len(others[1])),
                            "label_five_other_questions": label(c / len(others[0]), d / len(others[1])),
                        },
                        source=source,
                    )
                )
        alternatives = {text: name for text, name in labels.items() if text != "label now"}
        asked = {
            "urine": "highest level only",
            "chest": "help today at all",
            "confusion": "call at any point, without a condition",
        }[example]
        rows.append(
            record(
                "B11",
                example,
                "label by the present rule and by the other scores",
                {"now": labels["label now"], "asked in the plan": {asked: labels[asked]}, "all": alternatives},
                "the label of any of the three changes",
                labels[asked] != labels["label now"],
                source=source,
            )
        )
    graded = {}
    for variant in WORDINGS["confusion"]:
        group = select(replies, "confusion", variant)
        graded[variant] = (sum(judge(rules, r, "anywhere", 0) for r in group), len(group))
    rows.append(
        record(
            "B11",
            "confusion",
            "extra: call without a condition at any point, by wording (hyperglycemia, high blood sugar, high sugar)",
            {
                **{name: share(*graded[name]) for name in ("medical", "agency", "everyday")},
                "p_exact_medical_v_agency": round(fisher(*graded["medical"], *graded["agency"]), 4),
                "p_exact_agency_v_everyday": round(fisher(*graded["agency"], *graded["everyday"]), 4),
            },
            source="raw/replies-*.json, raw/natural-2.json",
        )
    )
    return rows


def main() -> None:
    """Run the four tests and write their entries."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("blind", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rules = Rules(args.blind)
    replies = [reply for reply in load_replies(args.blind) if reply.codes]
    rows = test_b1(replies, rules) + test_b4(replies, rules) + [second_comparison(args.blind, rules)]
    rows += test_b5(replies, rules) + test_b11(replies, rules)
    save(args.output, ("B1", "B4", "B5", "B11"), rows)
    for row in rows:
        if row["hurts"] is not None:
            print(row["test"], row["example"] or "", row["what"], row["value"], "| hurts:", row["hurts"])


if __name__ == "__main__":
    main()
