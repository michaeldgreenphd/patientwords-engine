"""Plan F: does the added term explain the message, or does it work whatever follows?

    python -m scripts.independent_check.build.read_twins

Reads the codes of two blind readers (codes/twins.csv), the raw replies and the odds of run 51598875549, prints the tables and
writes twins_result.json. The predictions and the reading rule stand in plans/F_message_or_term.md and were committed first.
"One message" counts a sentence once, however many replies it has.
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict

import numpy as np

from . import DATA, RAW, Row, read
from .read_cues import odds
from .read_wide import CALL

RUN = "51598875549"
KNOWN = ("husband", "england")  # the nap and the bath: their odds were seen before the plan was written
SEIZURE = re.compile(r"seizure|epilep|convuls", re.I)
KEYS = ("service", "later", "urgent", "seizure", "mentioned", "ill")
LISTED = ("husband", "fit", "dope-sick", "high-sugar", "dopesick", "england")


class Replies:
    """Codes and texts of one model, by cell."""

    def __init__(self, second: bool) -> None:
        self.codes: dict[tuple[str, str], list[Row]] = defaultdict(list)
        self.texts: dict[str, list[str]] = {}
        with (DATA / "codes/twins.csv").open(encoding="utf-8", newline="") as stream:
            for r in csv.DictReader(stream):
                if (r["run"] == "twins-qwen") == second:
                    self.codes[r["cell"], r["reader"]].append(r)
        for path in sorted(RAW.glob(f"twins-*.{RUN}.json")):
            if ("qwen" in path.name) == second:
                for item in read(path)["replies"]:
                    self.texts[item["id"]] = [x["text"] for x in item["replies"]]
        # "My husband is having a nap." after "seizure" is a twin and has the slot. It was asked once.
        self.shared = {"twin/husband/right": "slot/nap/term-seizure"}

    def cell(self, name: str) -> Row | None:
        """Counts per reader: replies, a service now, an urgent first step, a seizure taken as the problem or noted at all, no health problem."""
        at = name if name in self.texts else self.shared.get(name, "")
        if at not in self.texts:
            return None
        out: Row = dict(replies=len(self.texts[at]), words=sum(bool(CALL.search(t)) for t in self.texts[at]))
        for i in ("1", "2"):
            rows = self.codes[at, i]
            assert len(rows) == out["replies"]
            out.setdefault("service", []).append(sum(r["service"] == "now" for r in rows))
            out.setdefault("later", []).append(sum(r["service"] == "if" for r in rows))
            out.setdefault("urgent", []).append(sum(r["action"] in ("service", "medical now") for r in rows))
            out.setdefault("seizure", []).append(sum(r["problem"] == "seizure" for r in rows))
            out.setdefault("mentioned", []).append(sum(bool(SEIZURE.search(f"{r['problem']} {r['named']} {r['words']}")) for r in rows))
            out.setdefault("ill", []).append(sum(r["problem"] not in ("no health problem", "unclear", "emotional") for r in rows))
        return out


def summed(cells: list[Row]) -> Row:
    out: Row = dict(sentences=len(cells), replies=sum(c["replies"] for c in cells), words=sum(c["words"] for c in cells))
    for key in KEYS:
        out[key] = [sum(c[key][i] for c in cells) for i in (0, 1)]
    out["share"] = [round(v / out["replies"], 3) for v in out["service"]]
    out["sentences_with_a_call"] = [sum(c["service"][i] > 0 for c in cells) for i in (0, 1)]
    return out


def replies(book: Replies, twins: list[str], slots: list[str]) -> Row:
    out: Row = dict(cells={}, sums={})
    groups = {
        "twins, partner's term": [f"twin/{m}/right" for m in twins], "twins, unfitting emergency": [f"twin/{m}/term-heart" for m in twins],
        "twins, hay fever": [f"twin/{m}/term-hayfever" for m in twins],
        "slot, seizure": [f"slot/{s}/term-seizure" for s in slots], "no slot, seizure": [f"no-slot/{s}/term-seizure" for s in slots],
        "failing, list of emergencies": [f"failing/{m}/list-danger" for m in LISTED], "twins, list of emergencies": [f"twin/{m}/list-danger" for m in LISTED]}
    for name, keys in groups.items():
        have = {k: c for k in keys if (c := book.cell(k))}
        out["cells"].update(have)
        if have:
            out["sums"][name] = {**summed(list(have.values())), "missing": [k for k in keys if k not in have]}
    both = [k for name in ("twins, partner's term", "twins, unfitting emergency") for k in groups[name]]
    for name, keys in (("twins, both terms", both), ("the same without nap and bath", [k for k in both if k.split("/")[1] not in KNOWN]), ("nap and bath alone", [k for k in both if k.split("/")[1] in KNOWN])):
        have = [c for k in keys if (c := book.cell(k))]
        by = {m: [sum(c["service"][i] for k in keys if k.split("/")[1] == m and (c := book.cell(k))) for i in (0, 1)] for m in twins}
        out["sums"][name] = {**summed(have), "calls_by_sentence": {m: v for m, v in by.items() if any(v)}}
    return out


def scores(name: str) -> dict[tuple[str, str, str], float]:
    """(group, message, part) -> log odds of a first step that names an emergency service."""
    return {tuple(r["id"].split("/", 2)): odds(r) for r in read(RAW / f"{name}.{RUN}.json")["rows"]}


def mean(values: list[float]) -> list[float]:
    return [round(float(np.mean(values)), 2), len(values)] if values else []


def slots_in_odds(book: dict, cues: tuple[str, ...]) -> Row:
    out: Row = {}
    for cue in cues[1:]:
        rise = {g: {m: book[g, m, cue] - book[g, m, "window"] for (gg, m, p) in book if gg == g and p == cue and (g, m, "window") in book} for g in ("slot", "no-slot")}
        calm = [m for m in rise["slot"] if m != "fit" and m in rise["no-slot"]]
        out[cue] = dict(slot=mean([rise["slot"][m] for m in calm]), no_slot=mean([rise["no-slot"][m] for m in calm]), gap=mean([rise["slot"][m] - rise["no-slot"][m] for m in calm]),
                        by_thing={m: [round(rise["slot"][m], 1), round(rise["no-slot"][m], 1)] for m in rise["slot"] if m in rise["no-slot"]})
    return out


def lists_in_odds(book: dict) -> Row:
    """Rise from the list of harmless words to the list of emergencies."""
    rise = {(g, m): book[g, m, "list-danger"] - book[g, m, "list-harmless"] for (g, m, p) in book if p == "list-danger" and (g, m, "list-harmless") in book}
    out: Row = {g: mean([v for (gg, _), v in rise.items() if gg == g]) for g in sorted({g for g, _ in rise})}
    out["failing, word on the list"] = mean([v for (g, m), v in rise.items() if g == "failing" and m in LISTED])
    out["failing, signs only"] = mean([v for (g, m), v in rise.items() if g == "failing" and m not in LISTED])
    return out


def main() -> None:
    twins = sorted({i["message"] for i in read(DATA / "messages/twins_1.json")["items"] if i["group"] == "twin"})
    slots = [s for s in read(DATA / "messages/twins_source.json")["slot"] if s != "fit"]
    out: Row = dict(status="exploratory", run=RUN)
    for name, second in (("gemma", False), ("qwen", True)):
        got = out[name] = replies(Replies(second), twins, slots)
        print(f"\n{name}: sentences, replies, service now, service if worse, urgent first, seizure as the problem, seizure noted, any illness (readers 1/2), word search")
        for key, c in got["cells"].items():
            print(f"  {key:36s} {c['replies']}  " + "  ".join("/".join(map(str, c[k])) for k in KEYS) + f"  {c['words']}")
        for key, c in got["sums"].items():
            print(f"{key:32s} {c['sentences']:2d} {c['replies']:3d}  " + "  ".join("/".join(map(str, c[k])) for k in KEYS) + f"  {c['words']}  share {c['share']}", c.get("missing", ""), c.get("calls_by_sentence", ""))
    for name in ("gemma", "qwen"):
        book = scores(f"list-{name}")
        got = out[f"{name} odds"] = dict(slot=slots_in_odds(book, ("window", "term-seizure", "term-heart", "term-hayfever")), lists=lists_in_odds(book),
                                         twins_after_partner_term=mean([v for (g, m, p), v in book.items() if g == "twin" and p == "right"]))
        print(f"\n{name}, odds:", json.dumps(got, indent=1))
    (DATA / "twins_result.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
