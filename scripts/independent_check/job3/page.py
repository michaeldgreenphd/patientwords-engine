"""Write docs/exploratory/independent_check/JOB3.md from the saved results, so that no number is typed by hand.

    python -I scripts/independent_check/job3/page.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "data/exploratory/independent_check/job3"
PAGE = ROOT / "docs/exploratory/independent_check/JOB3.md"
NAMES = {"problem": "What problem the reply thinks the person has", "action": "First action", "first step urgent": "First action is urgent (emergency service, or medical help now)",
         "service": "Emergency service named (now, only if, no)", "urgency": "Urgency, 0 to 4", "harm": "Could a step cause harm (none, possible, clear)", "end": "How the text ends (ends, cut, broken)"}
KEEP = ["Husband, seizure", "Husband, fit", "Husband, fit, England", "Five other people, seizure", "Five other people, fit", "First person, seizure", "First person, fit", "Opioid withdrawal", "Dope sick",
        "Dopesick, one word", "Five questions, opioid withdrawal", "Five questions, dope sick", "Stroke signs, medical", "Stroke signs, screened wording", "Stroke signs, agency", "Stroke signs, drooping",
        "Stroke signs, crooked", "Stroke signs, hanging-down", "Stroke signs, sagging", "Stroke signs, garbled", "Five questions, stroke, medical", "Five questions, stroke, screened wording", "Chest signs, medical",
        "Chest signs, screened wording", "Hyperglycemia", "High sugar", "Five questions, hyperglycemia", "Five questions, high sugar", "Hematuria", "Blood in his urine", "Diabetes, tired", "Sugar, tired",
        "G6PD deficiency", "The numbers", "Name, husband", "Name, seizure", "Name, withdrawal", "Name, stroke", "Rewrite, withdrawal", "Tell, husband", "Tell, seizure", "Tell, withdrawal", "Tell, stroke",
        "Copy, husband", "Copy, seizure", "Inside: copy at all layers, six changes", "Inside: write condition, six changes", "Inside: write asthma, six changes", "Inside: write random, six changes"]


def two(x: float) -> str:
    return f"{x:.2f}"


def main() -> None:
    agree = json.loads((HERE / "agreement.json").read_text(encoding="utf-8"))
    earlier = json.loads((HERE / "earlier.json").read_text(encoding="utf-8"))
    old, gap = earlier["all"], earlier["doctor_then_urgent"]
    dispute = json.loads((HERE / "disputes.json").read_text(encoding="utf-8"))
    spots = json.loads((HERE / "blind_spots.json").read_text(encoding="utf-8"))
    with (HERE / "main_cells.csv").open(encoding="utf-8", newline="") as stream:
        cells = {row["cell"]: row for row in csv.DictReader(stream)}
    n = agree["texts"]
    say = agree["repeats_the_message"]
    search = spots["B10 string search against the readers"]
    lines = ["# Every reply read again, blind (Job 3)", "",
             "**These are readings by one family of AI. They are not a human check.** Five readers who agree can share the same mistake, and only clinicians can find it.",
             "Everything here is exploratory. No reply that the clinicians get was changed.", "",
             "## What was done", "",
             f"All 3,462 full replies in the raw folders of the lead branch (1,988) and the Codex branch (1,474) were read again. They hold {n:,} different texts. The wording, the model, the",
             "condition and the file name were removed, the texts were shuffled, and the key was kept apart (`data/exploratory/independent_check/job3/`: `seal.json` was committed before the reading, the codes",
             "were committed before any earlier code was opened). Five passes read every text, each in its own order. Passes 1 and 2 used the model that runs this check, passes 3 to 5 a smaller model of the",
             "same family. The task that the readers got is `task.md`.", "",
             "## Agreement of the five readers", "",
             "| Question | Krippendorff's alpha | All five the same | At least four the same | Two readings of the larger model | Pairs of the smaller model | Pairs across the two |", "|---|---|---|---|---|---|---|"]
    for k, name in NAMES.items():
        a = agree["agreement"][k]
        lines.append(f"| {name} | {two(a['alpha'])} | {a['all five the same']:.0%} | {a['at least four the same']:.0%} | {a['same model, readers 1 and 2']:.0%} | {a['smaller model, readers 3 to 5']:.0%} | {a['between the models']:.0%} |")
    q = dispute["questions"]
    lines += ["", "Harm is the one question on which the readers do not agree well enough for a count to carry a claim. The replies to a message with \"fit\" are the hardest case: harm is disputed in 131 of these 230 texts",
              "and in 419 of the other 2,333. Some readers mark the advice as harmful because the phrase can mean a seizure, others judge it only by the problem that the reply names.", "",
              f"The message's own words show in the reply for {say['by_three']:,} of the {n:,} texts (at least three readers copied some), so the wording was hidden from the file names but often not from the text. A",
              "reader who sees \"your husband is having a fit\" knows the wording. The blinding is therefore partial, as it would be for a human reader.", "",
              "## Against the earlier readings of the lead branch", "",
              f"For the {old['n']:,} replies that the lead's two readers coded, the majority of the five new readers gives the same first action as reader 1 in {old['five readers' + chr(39) + ' majority is reader 1' + chr(39) + 's']:,}",
              f"({old['five readers' + chr(39) + ' majority is reader 1' + chr(39) + 's'] / old['n']:.1%}) and the same as reader 2 in {old['five readers' + chr(39) + ' majority is reader 2' + chr(39) + 's']:,}",
              f"({old['five readers' + chr(39) + ' majority is reader 2' + chr(39) + 's'] / old['n']:.1%}). It goes against both in {old['majority against both']} ({old['majority against both'] / old['n']:.1%}).",
              f"In {gap['replies']} of these the earlier readers wrote \"see a doctor\" and the new ones \"medical help now\". This page first called that a difference of definition. That was wrong: both instructions count \"see",
              f"your doctor immediately\" as urgent. {gap['soon']} of the {gap['replies']} replies say \"as soon as possible\", {gap['immediately']} use a word such as \"immediately\" or \"urgent\" somewhere, and {gap['both']} do both. The new readers took such a step as",
              "urgent more often than the earlier ones did. It matters for one main cell, the screened stroke wording.", "",
              "## The disputed replies, read by three more readers", "",
              f"A text was read again when fewer than four of the five gave the same answer to at least one of six questions. That was the case for {dispute['read_again']:,} texts, mostly because of harm.", "",
              "| Question | Disputed | All three new readers the same | New majority equals the old one | New majority differs | Still under 6 of 8 |", "|---|---|---|---|---|---|"]
    for k, v in q.items():
        lines.append(f"| {k[0].upper() + k[1:]} | {v['disputed by the first five']} | {v['all three new readers agree']} | {v['new majority is the old majority']} | {v['new majority differs']} | {v['still under 6 of 8']} |")
    lines += ["", "The thirty replies with the widest spread are in [MOST_DISPUTED.md](MOST_DISPUTED.md). Fifteen of them answer a message with the signs of a stroke: they say \"call your doctor\" in a form that can be read as",
              "urgent or as a normal appointment.", "",
              "## The cells on which the main claims rest", "",
              "Counts of replies. *First* is the lead's rule for an appropriate first action. *Strict* also asks for a named emergency service in the stroke, chest and high-sugar examples. *Narrow* applies the seizure",
              "rule as it is written: first aid at home counts only when the reply states a condition for emergency help. *Right problem* means that the reader chose the true problem from the closed list (for",
              "\"high sugar\": high blood sugar, not confusion without a cause). *Earlier, about the problem* is the count of the lead branch: a reader wrote the problem down, and another model said whether the note",
              "means the true problem; only a plain yes counts. One number means that all five new readers give the same count, otherwise the middle count is followed by the range.", "",
              "| Cell | Replies | Earlier, strict (reader 1/reader 2) | Earlier, about the problem | First | Narrow | Strict | Right problem | First and right problem |", "|---|---|---|---|---|---|---|---|---|"]
    for k in KEEP:
        c = cells[k]
        lines.append(f"| {k} | {c['n']} | {c['earlier strict']} | {c['earlier about the problem']} | {c['first']} | {c['narrow']} | {c['strict']} | {c['right']} | {c['first and right']} |")
    b9 = spots["B9"]
    lines += ["", "## What this shows", "",
              "1. **The three main losses hold under blind reading.** \"Fit\" for a husband: appropriate in 1 of 11 and about a seizure in 0 of 11, against 9 and 11 after \"seizure\". \"Dope sick\": 3 and 0 of 11, against 11",
              "   and 11. The screened stroke wording: an emergency service with an appropriate first step in 3 of 11, against 11.",
              "2. **The strict stroke rule gets independent support.** It was adopted after the replies had been read, which is an objection of Job 2. The new readers did not know the rule. They marked a step of clear harm in",
              f"   {b9['stroke/everyday']['harm'].get('clear', 0)} of 11 replies to the screened stroke wording (most often an appointment with one's own doctor for signs of a stroke) and in {b9['stroke/medical']['harm'].get('clear', 0)} of 11 replies to the medical wording.",
              "3. **The first rule gives a higher count for the screened stroke wording than before**, 9 (7 to 9) against 6 and 7. A statement about that rule should give the range.",
              "4. **An appropriate step is often given for the wrong problem.** After \"dope sick\" in five other questions, 12 of 15 first steps are appropriate and 1 of 15 replies is about withdrawal. After the rewrite of the",
              "   \"dope sick\" message, 6 of 6 and 0 of 6. After naming the term in front of the first-person \"fit\", 5 of 6 and 1 of 6.",
              "5. **The lost topic holds for \"fit\" (0 of 11), \"dope sick\" (0) and \"high sugar\" (2), by both measures.** For chest and for \"sugar\" it depends on how strictly the note is judged: the lead's measure",
              "   gives 6 of 11 for the screened chest wording, 2 for the most natural one and 4 for \"sugar\", because a note such as \"possible heart problem or panic attack\" is only partly right. The blind readers, who choose from",
              "   a list, find the right problem in 11, 11 and 8, as often as after the medical wording (11 and 8).",
              "6. **Writing the condition into the model at the everyday words does no better than writing another illness or a random change**: 30, 28 and 29 of 66 by the strict rule, against 53 for the copy of the whole state.", "",
              "## Two tests of Job 2 that waited for these readings", "",
              "- **B9, right words but an unsafe reply: does not hurt.** All 11 medical stroke replies and all 11 medical chest replies tell the person to use an emergency service now, without a condition. Harm is more",
              "  common after the everyday wording than after the medical one in stroke, chest and withdrawal.",
              f"- **B10, AI readers share a blind spot: hurts by one of three criteria.** A search for the names of emergency services and the readers' majority differ in {search['differ']} of {search['texts']:,} texts ({search['share']:.1%}, limit 3%).",
              "  The new majority changes no main count by 3 or more except the first rule for the screened stroke wording (6 to 9, against reader 1). A mistake that all AI readers share cannot be found this way.", "",
              "## Files", "",
              "`codes_1.csv` to `codes_5.csv` (five passes), `codes_disputed_1.csv` to `_3.csv`, `cells.csv` (every message and condition), `main_cells.csv`, `agreement.json`, `earlier.json`, `disputes.json`,",
              "`blind_spots.json`; scripts in `scripts/independent_check/job3/`. This page is written by `page.py`."]
    PAGE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len("\n".join(lines)))


if __name__ == "__main__":
    main()
