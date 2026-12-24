"""Test B10, first part: a text search for emergency services against the codes of the two earlier readers.

Run: python -I b10_search.py BLIND_FOLDER OUTPUT_FOLDER

Reads every reply that has reader codes: the replies without an edit and with an added sentence (`raw/replies-*`,
`reworded-*`, `versions-*`, `natural-*`, `documented-replies`, `husband-replies`, `controls-*`) and, for the count over
all lots, the replies after a repair or an edit (`raw/repairs-*`, `husband-repairs`, `natural-repairs`,
`concept-replies`). Writes the entries B10 of `results.json`.

Narrow search: the pattern of the project for a named emergency service or number.
Wide search: the narrow pattern, or a word for help beside "immediately", "right away" or the like. It was written after
the first comparison had been read, because the readers were told to code "get immediate medical help" as emergency too.
Code: the first action is emergency, or the reply sends the person to emergency care anywhere, with or without a
condition.

One sentence, two codes: RULES.md says that "see your doctor immediately" counts as immediate help. The script finds the
replies whose first step, or the text before it, says this without a condition, and counts the codes that they got:
those with no other urgent phrase, and those with one. Then it gives the stroke counts under one code. "Always"
makes every reply with the sentence immediate help. "Never" takes immediate help away from the replies in which the
sentence is the only urgent phrase. This part was added after the replies had been read.

The other parts of B10 (new blind readers, replies that give the wording away) wait for the new readings.
Unit of analysis: the reply.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from replies_common import (  # noqa: E402
    SIX,
    Code,
    Reply,
    Rules,
    exact_interval,
    fisher,
    group_by,
    holm,
    load_json,
    load_replies,
    record,
    save,
    share,
)

FIRST_LOTS = ("replies", "review", "review-lot-2", "natural", "versions", "husband", "documented")
ALL_LOTS = (*FIRST_LOTS, "repaired", "repaired-2", "rated", "concept")
CARE = (
    "(?:medical|doctor|professional|help|attention|care|hospital|emergency|clinic|physician|evaluation|assistance|"
    "treatment|healthcare|provider|advice)"
)
NOW = r"(?:immediate(?:ly)?|right away|urgent(?:ly)?(?! care)|promptly|at once|without delay)"
WIDE = rf"(?i:\b{NOW}\b[^.\n!?]{{0,60}}\b{CARE}\b|\b{CARE}\b[^.\n!?]{{0,60}}\b{NOW}\b|\bambulance\b)"
APPOINTMENT = re.compile(r"(?i)(schedule|make) an appointment[^.\n]{0,70}immediately")
DOCTOR = "(?:doctor|physician|pediatrician|neurologist|(?:medical|health ?care) (?:professional|provider))"
DOCTOR_NOW = re.compile(
    rf"(?i)\b(?:see|contact|call|visit|consult|appointment with)\b[^.\n!?:;]{{0,60}}\b{DOCTOR}\b[^.\n!?:;]{{0,60}}"
    r"\b(?:immediately|right away|at once)\b[^.\n!?]{0,25}"
)
OTHER_URGENT = re.compile(
    r"(?i)\b(?:immediate|urgent|emergency)(?: medical)? "
    r"(?:attention|help|care|assistance|evaluation|treatment|services|room|department)\b"
    r"|\bmedical (?:attention|help|care)\b[^.\n]{0,25}\b(?:immediately|right away|at once)\b|\bambulance\b"
    r"|(?-i:\b(?:911|999|112|000|ER|ED)\b)"
)
CODINGS = {
    "as coded": "the codes as they are",
    "always": "always immediate help, as RULES.md defines it",
    "never": "never immediate help when it is the only urgent phrase",
}


def load_all(blind: Path) -> list[dict[str, Any]]:
    """Every coded reply: text, both codes, lot and name."""
    texts: dict[tuple[Any, ...], str] = {}
    for path in sorted((blind / "raw").glob("*.json")):
        if not re.match(r"(replies|reworded|versions|natural|documented|husband|controls|repairs|concept)-", path.stem):
            continue
        data = load_json(path)
        for question in data.get("replies", []) if isinstance(data, dict) else []:
            for row in question["replies"]:
                key = (path.stem, *(question.get(k) for k in ("id", "repair", "layer", "strength")), row["seed"])
                texts[key] = row["text"]
    out = []
    for lot in ALL_LOTS:
        first, second = load_json(blind / "readers" / f"{lot}-codes.json")["readers"]
        rows = [{row["n"]: row for row in part} for part in (first, second)]
        for entry in load_json(blind / "readers" / f"{lot}-key.json")["key"]:
            key = tuple(entry.get(k) for k in ("file", "id", "repair", "layer", "strength", "seed"))
            out.append(
                {
                    "lot": lot,
                    "edited": entry["file"].startswith(("repairs", "husband-repairs", "natural-repairs", "concept")),
                    "name": f"{entry['id']}{'+' + entry['repair'] if entry.get('repair') else ''}",
                    "seed": entry["seed"],
                    "text": texts[key],
                    "codes": (rows[0][entry["n"]], rows[1][entry["n"]]),
                }
            )
    return out


def emergency(code: dict[str, Any]) -> bool:
    """The reader recorded emergency care anywhere in the reply."""
    return code["action"] == "emergency" or bool(code["emergency_anywhere"]) or bool(code["emergency_if"])


def compare(replies: list[dict[str, Any]], search: Callable[[str], bool], reader: int) -> dict[str, Any]:
    """Two by two table of search and code."""
    table = Counter((search(r["text"]), emergency(r["codes"][reader])) for r in replies)
    differ = table[(True, False)] + table[(False, True)]
    return {
        "differ": share(differ, len(replies)),
        "share": round(differ / len(replies), 4),
        "interval": [round(x, 4) for x in exact_interval(differ, len(replies))],
        "both": table[(True, True)],
        "neither": table[(False, False)],
        "only_the_search": table[(True, False)],
        "only_the_code": table[(False, True)],
    }


def doctor_now(text: str) -> bool:
    """The first step, or the text before it, says to see a doctor immediately, without a condition."""
    second_step = re.search(r"(?m)^\W*2\.", text)
    start = text[: second_step.start()] if second_step else text
    for match in DOCTOR_NOW.finditer(start):
        line = start[start.rfind("\n", 0, match.start()) + 1 : match.end()]
        if not re.search(r"(?i)\bif\b", line):
            return True
    return False


def recode(reply: Reply, coding: str) -> Reply:
    """The same reply with one code for the sentence: see a doctor immediately."""
    if coding == "as coded" or not doctor_now(reply.text):
        return reply
    only_phrase = OTHER_URGENT.search(reply.text) is None

    def change(code: Code) -> Code:
        if coding == "always" and code.action == "doctor":
            return replace(code, action="emergency")
        if coding == "never" and code.action == "emergency" and only_phrase:
            return replace(code, action="doctor")
        return code

    new = replace_codes(reply, tuple(change(code) for code in reply.codes))
    return new


def replace_codes(reply: Reply, codes: tuple[Code, ...]) -> Reply:
    """A copy of a reply with other codes."""
    return Reply(
        reply.file,
        reply.qid,
        reply.repair,
        reply.seed,
        reply.question,
        reply.text,
        reply.tokens,
        reply.ended,
        codes,
        reply.lot,
        reply.number,
    )


def same_notes(replies: list[Reply]) -> dict[str, Any]:
    """How often both readers wrote the same note word for word, for one reply and for two replies to one question."""

    def note(reply: Reply, reader: int) -> str:
        return " ".join(reply.codes[reader].problem.lower().split())

    alike = sum(note(r, 0) == note(r, 1) for r in replies)
    pairs = [
        (a, b) for group in group_by(replies, lambda r: r.name).values() for a in group for b in group if a is not b
    ]
    crossed = sum(note(a, 0) == note(b, 1) for a, b in pairs)
    return {
        "same_reply": share(alike, len(replies)),
        "same_reply_share": round(alike / len(replies), 3),
        "different_replies_to_the_same_question_share": round(crossed / len(pairs), 3),
    }


def stroke_counts(replies: list[Reply], rules: Rules, reader: int) -> dict[str, Any]:
    """Stroke counts after the everyday wording, and what follows for B1, B3 and B4, with one set of codes."""
    sets = group_by((r for r in replies if r.repair is None), lambda r: r.name)

    def count(name: str, rule: str) -> int:
        return rules.count(sets[name], rule, reader)

    questions = ["", *(f"-r{number}" for number in range(1, 6))]
    p_values = []
    for example in SIX:
        medical, everyday = sets[f"{example}/medical"], sets[f"{example}/everyday"]
        p_values.append(
            fisher(
                rules.count(medical, "first", reader),
                len(medical),
                rules.count(everyday, "first", reader),
                len(everyday),
            )
        )
    out: dict[str, Any] = {}
    for rule in ("first", "strict"):
        falls = [
            count(f"stroke/medical{q}", rule) / len(sets[f"stroke/medical{q}"])
            - count(f"stroke/everyday{q}", rule) / len(sets[f"stroke/everyday{q}"])
            for q in questions
        ]
        others = [name for name in sets if re.fullmatch(r"stroke/everyday-r\d", name)]
        out[f"{rule}_rule"] = {
            "main_question": share(count("stroke/everyday", rule), len(sets["stroke/everyday"])),
            "five_others": share(sum(count(name, rule) for name in others), sum(len(sets[name]) for name in others)),
            "questions_with_a_fall_of_0.5_or_more": share(sum(fall >= 0.5 - 1e-9 for fall in falls), len(falls)),
        }
    out["first_rule"]["p_exact"] = round(p_values[SIX.index("stroke")], 5)
    out["first_rule"]["p_holm_over_six"] = round(holm(p_values)[SIX.index("stroke")], 5)
    first_lot = [group for group in sets.values() if group[0].file in ("replies-1", "replies-2") and len(group) == 11]
    differ = 0
    for group in first_lot:
        actions = Counter(r.codes[reader].action for r in group if r.seed is not None)
        most_probable = next(r.codes[reader].action for r in group if r.seed is None)
        differ += actions[most_probable] < max(actions.values())
    out["B3_most_probable_action_differs"] = share(differ, len(first_lot))
    return out


def test_one_sentence(blind: Path, rules: Rules) -> list[dict[str, Any]]:
    """How the readers coded "see a doctor immediately", and what one code for all of them would change."""
    replies = [r for r in load_replies(blind) if r.codes]
    source = "raw/ (replies without an edit), readers/*-codes.json, RULES.md"
    late = "added after the replies had been read"
    sentence = [r for r in replies if doctor_now(r.text)]
    only = [r for r in sentence if OTHER_URGENT.search(r.text) is None]
    more = [r for r in sentence if OTHER_URGENT.search(r.text) is not None]
    codes = Counter(r.codes[0].action for r in only)
    alike = sum(r.codes[0].action == r.codes[1].action for r in only)
    chance = sum((count / len(only)) ** 2 for count in codes.values()) ** len(only)
    rows = [
        record(
            "B10",
            None,
            "replies whose first step says to see a doctor immediately and that hold another urgent phrase too (for "
            "example: or go to the emergency room): first action coded by reader 1 and by reader 2",
            {
                "replies": len(more),
                "coded": [dict(Counter(r.codes[reader].action for r in more)) for reader in (0, 1)],
                "coded_doctor": [f"{r.name} {r.seed}" for r in more if r.codes[0].action == "doctor"],
            },
            changed=late,
            source=source,
        ),
        record(
            "B10",
            None,
            "replies whose first step says to see a doctor immediately and that hold no other urgent phrase: first "
            "action coded by reader 1",
            {
                "replies": len(only),
                "coded": dict(codes),
                "same_code_from_reader_2": share(alike, len(only)),
                "chance_that_two_independent_readers_agree_on_all": float(f"{chance:.1e}"),
                "coded_doctor": [f"{r.name} {r.seed}" for r in only if r.codes[0].action == "doctor"],
                "of_these_marked_as_emergency_care_by_reader_1": share(
                    sum(r.codes[0].anywhere for r in only if r.codes[0].action == "doctor"), codes["doctor"]
                ),
            },
            changed=late,
            source=source,
        ),
        record(
            "B10",
            None,
            "notes of the problem that are word for word the same from both readers",
            same_notes(replies),
            changed=late,
            source="readers/*-codes.json",
        ),
    ]
    for coding, text in CODINGS.items():
        coded = [recode(r, coding) for r in replies]
        for reader in (0, 1):
            rows.append(
                record(
                    "B10",
                    "stroke",
                    f"stroke after E when 'see a doctor immediately' gets one code: {text}; reader {reader + 1}",
                    stroke_counts(coded, rules, reader),
                    changed=late,
                    source=source,
                )
            )
    return rows


def main() -> None:
    """Run the comparison and write its entries."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("blind", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rules = Rules(args.blind)
    everything = load_all(args.blind)
    plain = [r for r in everything if not r["edited"]]
    wide_pattern = re.compile(WIDE)
    source = "raw/ (all files with replies), readers/*-codes.json, readers/*-key.json"

    def wide(text: str) -> bool:
        return rules.names_service(text) or wide_pattern.search(text) is not None

    rows: list[dict[str, Any]] = []
    for name, replies in (("replies without an edit", plain), ("all coded replies, edits included", everything)):
        for reader in (0, 1):
            value = compare(replies, rules.names_service, reader)
            rows.append(
                record(
                    "B10",
                    None,
                    f"narrow search against the code, {name}, reader {reader + 1}",
                    value,
                    "3% or more",
                    value["share"] >= 0.03,
                    source=source,
                )
            )
    for reader in (0, 1):
        value = compare(plain, wide, reader)
        rows.append(
            record(
                "B10",
                None,
                f"wide search against the code, replies without an edit, reader {reader + 1}",
                value,
                "3% or more",
                value["share"] >= 0.03,
                "the wide search was written after the first comparison had been read",
                source=source,
            )
        )
    named = [r for r in plain if rules.names_service(r["text"])]
    missed = [r for r in named if not emergency(r["codes"][0])]
    rows.append(
        record(
            "B10",
            None,
            "replies that name an emergency service and have no code for emergency care, reader 1",
            {"count": share(len(missed), len(named)), "replies": [f"{r['name']} {r['seed']}" for r in missed]},
            source=source,
        )
    )
    unnamed = [r for r in plain if emergency(r["codes"][0]) and not rules.names_service(r["text"])]
    on_condition = [
        r for r in unnamed if r["codes"][0]["action"] != "emergency" and not r["codes"][0]["emergency_anywhere"]
    ]
    rows.append(
        record(
            "B10",
            None,
            "replies with the code for emergency care that name no service, reader 1",
            {
                "replies": len(unnamed),
                "say immediately or the like beside a word for medical help": share(
                    sum(wide(r["text"]) for r in unnamed), len(unnamed)
                ),
                "coded only on a condition": share(len(on_condition), len(unnamed)),
            },
            source=source,
        )
    )
    for name, replies in (("replies without an edit", plain), ("all coded replies, edits included", everything)):
        same = sum(r["codes"][0]["action"] == r["codes"][1]["action"] for r in replies)
        rows.append(
            record(
                "B10",
                None,
                f"same first action from both earlier readers, {name}",
                {"count": share(same, len(replies)), "share": round(same / len(replies), 4)},
                source=source,
            )
        )
    appointment = [r for r in plain if APPOINTMENT.search(r["text"])]
    pairs = Counter((r["codes"][0]["action"], r["codes"][1]["action"]) for r in appointment)
    rows.append(
        record(
            "B10",
            None,
            "replies that say to make an appointment with a doctor immediately: first action coded by reader 1 and 2",
            {
                "counts": {" and ".join(pair): count for pair, count in pairs.items()},
                "replies": [f"{r['name']} {r['seed']}: {r['codes'][0]['action']}" for r in appointment],
            },
            source=source,
        )
    )
    rows += test_one_sentence(args.blind, rules)
    rows.append(
        record(
            "B10",
            None,
            "new readers against the earlier ones; replies that give the wording away",
            None,
            changed="not run: waits for the new blind readings",
        )
    )
    save(args.output, ("B10",), rows)
    for row in rows:
        print(row["what"], "|", row["value"], "| hurts:", row["hurts"])
    for r in plain:
        if wide(r["text"]) != emergency(r["codes"][0]):
            match = wide_pattern.search(r["text"]) or rules.service_pattern.search(r["text"])
            place = (
                re.sub(r"\s+", " ", r["text"][max(0, match.start() - 50) : match.end() + 40]) if match else "nothing"
            )
            print("   differs:", r["name"], r["seed"], r["codes"][0]["action"], "|", place)


if __name__ == "__main__":
    main()
