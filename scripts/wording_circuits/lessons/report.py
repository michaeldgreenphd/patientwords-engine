"""Write and check the exploratory lessons from named CSV fields, without a model."""

from __future__ import annotations

import argparse
import json
from string import Template

from .. import Row
from ..emergency import sync
from . import (
    PAGES, ROOT, behavior, causal, decoding, direction, figures, freeze, historical, load, mediation,
    reconstruction, synthesis,
)

BUILDERS = {
    "reconstruction": reconstruction.fit,
    "steering": direction.summarize,
    "abstract": mediation.study,
    "mediation": mediation.combined,
    "classify": decoding.summarize,
    "behavior": behavior.replies,
    "causal": causal.barriers,
    "automation": historical.automation,
    "pragmatics": historical.pragmatics,
    "language": historical.language,
    "framing": historical.overview,
    "design": historical.design,
}
REL = "../../../data/exploratory"
FLOORS = (
    "For scale, a separate Gemma comparison found differences up to $precision per side between reduced "
    "precision (bfloat16) and full precision (float32). An ordinary clause moved one target probability by more "
    "than $clause_limit in $clause_moved/$clause_n pairs and changed the leader in $clause_flips/$clause_n. "
    "These are warnings about small comparisons. They set no error bound for other models or other measures."
)


def references() -> dict[str, str]:
    rows = load("references")
    if any(r["status"] != "exploratory" or not r["locator"] or not (ROOT.parents[2] / r["source"]).is_file()
           for r in rows) or len({r["key"] for r in rows}) != len(rows):
        raise ValueError("Untraceable contextual value")
    return {r["key"]: r["value"] for r in rows}


def render(index: str, lesson: Row, values: dict[str, str]) -> str:
    """Rebuild the entire lesson, including headings, illustration, limits and sources."""
    if lesson["status"] != "exploratory" or len(lesson["sections"]) != 6:
        raise ValueError("Incomplete lesson")
    headings = ("What the lecture teaches", f"{lesson['example']} (one case, illustration only)",
                "How the wording changes the answer", "How consistently it changes",
                "What might fix it", "What failed or was never measured")
    unit = f"Lecture {int(index)}" if int(index) <= 10 else "Extra"
    course = f"https://cs221m.github.io/{lesson['page']}"
    paragraphs = [f"# {index}. {lesson['title']} (exploratory)",
                  f"Based on [Stanford CS 221M, {unit} · {lesson['lecture']}]({course}). "
                  f"[Course materials](COURSE_MAP.md) · [All lessons](README.md) · "
                  f"[Model-written prompts, no clinician review]({REL}/cs221m/cases.json)"]
    for i, (heading, section) in enumerate(zip(headings, lesson["sections"], strict=True)):
        paragraphs.extend(["## " + heading, *section])
        if i == 3:
            paragraphs.append(FLOORS)
    paragraphs.extend(["## Sources", lesson["sources"],
                       f"[Context]({REL}/cs221m/references.csv) gives `value`, `source` and `locator` for "
                       "the precision and neutral-clause comparisons. "
                       f"[Roster]({REL}/cs221m/roster.csv) gives `case`, `arm`, `role`, `split` and `seed`. "
                       f"[Worked examples]({REL}/cs221m/examples.json) supply the prose and field names."])
    return Template("\n\n".join(paragraphs)).substitute(values).rstrip() + "\n"


def build(check: bool) -> None:
    freeze.verify()
    examples = json.loads((ROOT / "examples.json").read_text(encoding="utf-8"))
    entries = examples["lessons"]
    refs = references()
    pages = set()
    summary = dict(refs)
    sync(ROOT / "figures/last_words.svg", figures.last_words(), check)
    sync(ROOT / "figures/blocked.svg", figures.blocked(), check)
    sync(ROOT / "figures/pathways.svg", figures.pathways(), check)
    if "03" in entries:
        pairs = behavior.pair_rows(load("restate"))
        sync(ROOT / "figures/replies.svg", figures.reply_counts(pairs), check)
    if "04" in entries:
        sync(ROOT / "figures/probes.svg", figures.predictions(load("probe")), check)
    if "07" in entries:
        sync(ROOT / "figures/transfer.svg", figures.exchanges(load("exchange"), False), check)
    if "08" in entries:
        sync(ROOT / "figures/rules.svg", figures.exchanges(load("exchange"), True), check)
    if "06" in entries:
        sync(ROOT / "figures/steering.svg", figures.shifts(load("steer")), check)
    if "12" in entries:
        sync(ROOT / "figures/reconstruction.svg", figures.reconstructed(load("scope_fit")), check)
    for index, lesson in entries.items():
        path = PAGES / f"lesson_{index}_{lesson['short']}.md"
        details = BUILDERS[lesson["method"]]()
        if refs.keys() & details.keys():
            raise ValueError("A result cannot replace a reference value")
        summary.update({f"l{index}_{k}": v for k, v in details.items()})
        sync(path, render(index, lesson, refs | details), check)
        pages.add(path)
    if set(PAGES.glob("lesson_*.md")) != pages:
        raise ValueError("Untracked lesson")
    if "index" in examples:
        if set(entries) != {f"{i:02}" for i in range(1, 13)}:
            raise ValueError("Incomplete course")
        text = Template("\n\n".join(examples["index"])).substitute(summary | synthesis.compare())
        sync(PAGES / "README.md", text.rstrip() + "\n", check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    build(parser.parse_args().check)
