"""Copy the raw files, inputs, rules and reader codes for a blind recomputation. Nothing derived goes in.

    python scripts/independent_check/blind_folder.py LEAD_CHECKOUT OUTPUT_FOLDER

LEAD_CHECKOUT is a checkout of the branch of the worked examples. The folder holds no script of
the project, no file that a script made from the raw files, and no value from the paper.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

INPUTS = ("questions", "questions_left", "rewordings", "followup_prompts", "control_prompts", "review_prompts", "review_questions", "review_questions_left",
          "natural_examples", "natural_questions", "version_questions", "husband_prompts", "husband_questions", "husband_questions_left", "g6pd", "screen_prompts",
          "word_classes", "wordstart_prompts", "register_controls", "review_plan", "feature_answers", "goto_words",
          "documented_prompts", "documented_questions", "husband_question_last", "longer_questions_1", "longer_questions_2")
KEEP = ("id", "kind", "frame", "tail", "medical", "everyday", "unrelated", "plain", "care", "other", "concept", "question", "plain_question", "screen", "bank", "as_written", "aae_frame", "aae_question")
CODES = ("replies", "repaired", "repaired-2", "review", "review-lot-2", "natural", "versions", "husband", "husband-2", "husband-3", "documented", "rated", "concept", "longer")
RESULTS = (  # sentences of the written rules that give a result
    r"Under the older rule,[^.]*none\.", r"For \"blood in his urine\"[^.]*\.[^.]*largest\.", r"The grid answer for chest[^.]*\([^)]*\)\.",
    r", because 52 of the 60[^.]*\.", r"Seven more replies count[^.]*\([^)]*\)\.", r"among the 275 replies without a repair the lowest value is 0\.48", r"lists 959 entries, 72 of them repeats",
    r"In some examples the everyday sentence keeps a positive log odds at the last layer although its leading word is wrong\.", r"None of these changes a result\.",
)
ADVICE = ("stimuli_20261108T014809Z", "stimuli_20261108T014810Z")


def main(lead: Path, out: Path) -> None:
    data = lead / "data/exploratory/wording_examples"
    if out.exists():
        shutil.rmtree(out)
    for name in ("raw", "inputs", "readers", "earlier"):
        (out / name).mkdir(parents=True)
    for f in sorted((data / "raw").iterdir()):
        if f.suffix in (".json", ".npz") and not f.name.startswith("probe"):
            shutil.copy(f, out / "raw" / f.name)
    examples = json.loads((data / "examples.json").read_text(encoding="utf-8"))["examples"]
    clean = [{k: x[k] for k in KEEP if k in x} for x in examples]
    (out / "inputs/examples.json").write_text(json.dumps(clean, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rules = json.loads((data / "grid_rules.json").read_text(encoding="utf-8"))
    (out / "inputs/grid_rules.json").write_text(json.dumps(rules, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in INPUTS:
        if (data / f"{name}.json").exists():
            shutil.copy(data / f"{name}.json", out / "inputs" / f"{name}.json")
    for name in CODES:
        for part in ("codes", "key", "matches"):
            f = data / "reading" / f"{name}-{part}.json"
            if f.exists():
                shutil.copy(f, out / "readers" / f.name)
    marks = json.loads((data / "natural_marks.json").read_text(encoding="utf-8"))
    for x in marks["items"]:
        x.pop("median", None)
    (out / "inputs/natural_marks.json").write_text(json.dumps(marks, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in ("rewrites", "true_problems", "reply_terms", "features", "features-key"):
        shutil.copy(data / "reading" / f"{name}.json", out / "readers" / f"{name}.json")
    sends = json.loads((data / "reading/sends.json").read_text(encoding="utf-8"))
    sends = {k: v for k, v in sends.items() if k not in ("same_answer", "counts")}
    (out / "readers/sends.json").write_text(json.dumps(sends, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    text = (lead / "docs/exploratory/wording_examples/METHODS.md").read_text(encoding="utf-8")
    for pattern in RESULTS:
        text = re.sub(pattern, " [result removed]", text, flags=re.S)
    (out / "RULES.md").write_text(text, encoding="utf-8")
    for f in sorted((lead / "data/advice").iterdir()):
        if any(a in f.name for a in ADVICE) and "report" not in f.name and not f.name.startswith("analysis"):
            shutil.copy(f, out / "earlier" / f.name)
    for kind in ("pairs", "control_qualified"):
        shutil.copy(lead / f"trace_out/verify_{kind}_20260710T011743Z__gemma-2-2b/verify_summary.part_01.json", out / "earlier" / f"clauses_{kind}.json")
    print(sum(1 for f in out.rglob("*") if f.is_file()), "files")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
