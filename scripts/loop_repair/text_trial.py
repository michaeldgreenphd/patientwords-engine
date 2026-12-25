"""Exploratory text-only trial after the clinical copy stop. No edits, hooks or screen repeats."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import Any

from . import DATA, Row, digest, encode, read
from . import written
from .bank import code
from .clinical import wrap
from .collect import preserve
from .depth import vocabulary
from .design import locate
from .work import WORK, outstanding

PANEL = DATA / "cases.json"
RANK = DATA / "candidates.json"
REFUSAL = 51707702689
MODES = ("plain", "think")


def groups(plan: Row) -> Row:
    """Make matched groups. Only harmless prompts have a new no-instruction baseline."""
    if not plan.get("text_only") or plan["selected"]:
        raise ValueError("Internal interventions are retired")
    batches: Row = {}
    screen = set(read(DATA / "selection.json")["questions"])
    tests = plan["tests"]
    order = sorted(tests, key=lambda k: (not tests[k]["affected"], k))
    for mode in MODES:
        for draw in range(11):
            seen: set[str] = set()
            batch: list[Row] = []

            def emit(rows: list[Row], operation: str = mode, index: int = draw) -> None:
                data = dict(mode=operation, draw=index, items=rows)
                key = code(encode(data).decode())
                if not rows or key in batches or len(rows) > written.SIZES[operation]:
                    raise ValueError("Invalid instruction batch")
                batches[key] = data

            for k in order:
                case = tests[k]
                affected = case["affected"]
                if draw and not affected:
                    continue
                names = (["name", "explain"] if affected else ["base", "name", "explain"])
                if mode == "think":
                    names = ["think"]
                if len(batch) + len(names) > written.SIZES[mode]:
                    emit(batch)
                    batch = []
                for name in names:
                    text = case["rivals"][name]
                    if (text in seen or not text.strip() or "<|" in text
                            or (mode == "plain" and code(text) in screen)):
                        raise ValueError("Unchanged screen request, repeated or invalid text")
                    seen.add(text)
                    batch.append(dict(key=k, name=name, links=[[k, name]]))
            emit(batch)
    return batches


def freeze() -> tuple[Row, Row]:
    """The screen, cases, baseline assignment and intervention decision must remain fixed."""
    panel = read(PANEL)
    g = panel["groups"]
    ledger = read(DATA / "runs.json")["runs"]
    receipt, = (r for r in ledger if r["id"] == REFUSAL)
    if (receipt["operation"] != "copy" or receipt["artifact"]["outcome"] != "sandbox_refusal"
            or any(r["operation"] == "copy" for r in ledger[ledger.index(receipt)+1:])):
        raise ValueError("Unexpected clinical copy record")
    plan = written.compose(panel["cases"], g["examined"], [], g["threshold_controls"], text_only=True)
    selection = dict(status="exploratory", panel=digest(PANEL), refusal=REFUSAL, tested=[], candidates=[],
                     primary_advanced=None, internal_outcome=None,
                     reason="No clinical copy returned. Ranking, reversal and repair comparison unavailable.")
    return selection, plan


def guard() -> None:
    """Only distinct text trials can reach the client. A denied job may never be repeated."""
    work = read(WORK)
    if (work.get("operation") != "written" or work.get("mode") not in MODES or work.get("overlap")
            or work.get("sha256") != digest(written.TRIAL)):
        raise ValueError("Expected a serial plain-text trial")
    ranked, plan = freeze()
    if read(written.TRIAL) != plan or read(RANK) != ranked:
        raise ValueError("Changed instructions or recipients")
    keys = work["keys"]
    if (not keys or any(plan["requests"][k]["mode"] != work["mode"] for k in keys)
            or not 1 <= work["split"] <= written.SIZES[work["mode"]]
            or len(set(keys)) != len(keys) or outstanding("written", keys) != keys):
        raise ValueError("Invalid text assignment")
    for receipt in read(DATA / "runs.json")["runs"]:
        if receipt["operation"] != "written":
            continue
        artifact = receipt["artifact"]
        if not artifact or artifact["outcome"] not in ("complete", "timeout", "network", "out_of_memory"):
            raise ValueError("No further written generations after a refusal or unknown failure")


def lexicon(tokenizer: Any) -> Row:
    """Input metadata only. Neither control-state donors nor word lists are model requests."""
    table = {}
    for k, case in read(PANEL)["cases"].items():
        entry = dict(vocabulary=vocabulary(tokenizer, case["meanings"]))
        for kind, frame in (("raw", case["raw"]), ("questions", wrap(case["questions"]))):
            items = [locate(tokenizer, text, span)
                     for text, span in zip(frame["prompts"][:2], frame["spans"][:2], strict=True)]
            entry[kind] = dict(ids=[i[0] for i in items], phrase=[i[1] for i in items])
        table[k] = entry
    return table


def run(model: Any, out: Row, save: Callable) -> None:
    guard()
    out.update(phase="tokenization", lexical=lexicon(model.tokenizer))
    save()
    written.run(model, out, save)


if __name__ == "__main__":
    from .study import panel

    if read(PANEL) != panel():
        raise ValueError("Case list changed")
    ranked, layout = freeze()
    preserve(RANK, encode(ranked))
    preserve(written.TRIAL, encode(layout))
    print("batches", Counter(r["mode"] for r in layout["requests"].values()))
    print("rows", Counter(i["name"] for r in layout["requests"].values() for i in r["items"]))
