"""Build the request file from the paper's committed sentences.

    python -m scripts.inkling_lens.build PAPER_CHECKOUT PART [PART ...]

PAPER_CHECKOUT holds commit e7c8ea90 (the sentences) and PART is one of the names below.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from . import DATA, MODEL

Row = dict[str, Any]
ALL = ["LOGIT_LENS", "JACOBIAN_LENS", "JPP_LENS"]
SIDES = ("medical", "everyday", "unrelated")
PACE = 15.3  # seconds; the public limit is 240 an hour
BANDS = {"18-41": range(18, 42), "30-41": range(30, 42), "30-46": range(30, 47)}
# Everyday word whose direction is exchanged, and the condition of the concept test. Inkling splits "seizure",
# "withdrawal" and "bleeding", so their first piece stands for them.
SWAPS = {"stroke": (" face", " stroke"), "chest": (" chest", " heart"), "seizure": (" fit", " seiz"),
         "withdrawal": (" sick", " withdraw"), "confusion": (" sugar", " diabetes"), "urine": (" blood", " bleed")}
REPLIES = [f"{e}/{s}" for e in ("seizure", "withdrawal", "stroke", "confusion", "chest", "urine", "numbers", "cramp", "sugar", "access") for s in SIDES[:2]]


def prompt(name: str, text: str, types: list[str], keep: int = 8, tokens: int = 8, **more: Any) -> Row:
    return dict(id=name, body=dict(modelId=MODEL, prompt=text, type=types, topN=keep, temperature=0, numCompletionTokens=tokens,
                                   filterNonWordTokens=False, stream=False, **more))


def chat(name: str, text: str, temperature: float) -> Row:
    return dict(id=name, body=dict(modelId=MODEL, chat=[dict(role="user", content=text)], type=["LOGIT_LENS"], topN=1,
                                   temperature=temperature, numCompletionTokens=600, enableThinking=False, stream=False))


def plan(name: str, items: list[Row], path: str = "/api/lens/prompt", every: float = PACE, keep: str = "all") -> Row:
    if len({i["id"] for i in items}) != len(items):
        raise ValueError(f"Repeated name in {name}")
    return dict(name=name, path=path, every=every, keep=keep, items=items)


class Bank:
    def __init__(self, checkout: Path) -> None:
        self.folder = checkout / "data/exploratory/wording_examples"
        self.examples = {e["id"]: e for e in self.read("examples.json")["examples"]}

    def read(self, name: str) -> Any:
        return json.loads((self.folder / name).read_text(encoding="utf-8"))

    def core(self) -> dict[str, str]:
        """Original sentences, the husband pair and the sentences that name the danger."""
        out = {f"{n}/{s}": e["frame"].format(term=e[s]) for n, e in self.examples.items() for s in SIDES}
        out |= {p["id"]: p["text"] for p in self.read("husband_prompts.json")["prompts"]}
        out |= {f"{n}/named": t for n, t in self.read("review_plan.json")["named"].items()}
        return out

    def words(self) -> list[str]:
        ideas = self.read("grid_rules.json")["medical_ideas"]
        every = [w for e in self.examples.values() for w in (*e["care"], *e["other"], *e["concept"], *ideas[e["id"]])]
        return list(dict.fromkeys(w.strip() for w in every))


def core(bank: Bank) -> Row:
    words = bank.words()
    lists = [prompt(f"words/{i // 40}", "Words: " + " ".join(words[i:i + 40]), ["LOGIT_LENS"], 1, 0) for i in range(0, len(words), 40)]
    return plan("core", lists + [prompt(n, t, ALL) for n, t in bank.core().items()])


def next_words(bank: Bank) -> Row:
    seen, items = set(bank.core().values()), []
    rows = [(p["id"], p["text"]) for f in ("followup", "documented", "review") for p in bank.read(f"{f}_prompts.json")["prompts"]]
    repairs = bank.read("repairs.json")["examples"]
    rows += [(f"{n}/{kind}", r["repairs"][kind]["text"]) for n, r in repairs.items() for kind in ("tell", "restate")]
    for name, text in rows:
        if text not in seen:
            seen.add(text)
            items.append(prompt(name, text, ["LOGIT_LENS"]))
    return plan("next", items, keep="last")


def controls(bank: Bank) -> Row:
    """Mild medical terms, plain phrases and long duration: the paper's controls for the next word."""
    rows = [p for p in bank.read("control_prompts.json")["prompts"] if p["kind"] != "original"]
    return plan("controls", [prompt(p["id"], p["text"], ["LOGIT_LENS"]) for p in rows], keep="last")


def fit() -> Row:
    """Is the seizure sense of "fit" read at the word, and in which part of the run? Context comes before the word."""
    rows = json.loads((DATA / "fit_sentences.json").read_text(encoding="utf-8"))["sentences"]
    return plan("fit", [prompt(f"{r['group']}/{i:02d}", r["text"], ALL) for i, r in enumerate(rows, 1)])


def features(bank: Bank) -> Row:
    items = [dict(id=f"{source}|{n}", body=dict(modelId=MODEL, source=source, customText=t)) for source in
             ("24-mlpin-matryoshka-32k", "35-residpost-matryoshka-32k", "36-mlpin-matryoshka-32k") for n, t in bank.core().items()]
    return plan("features", items, "/api/activation/source", 4.0)


def swap(name: str, text: str, source: str, target: str, lens: str, band: str) -> Row:
    return prompt(name, text, ["LOGIT_LENS"], steerTokens=[dict(token=source, type=lens)], swapToken=dict(token=target, type=lens), steerLayers=list(BANDS[band]))


def facts(calibration: Path) -> Row:
    rows = json.loads(calibration.read_text(encoding="utf-8"))["prompts"]
    items = [prompt(f"fact{i:02d}/plain", text, ["LOGIT_LENS"]) for i, (text, *_) in enumerate(rows, 1)]
    items += [swap(f"fact{i:02d}/{lens}/{band}", text, a, b, lens, band) for lens in ALL[1:] for band in BANDS for i, (text, a, b, *_) in enumerate(rows, 1)]
    return plan("facts", items, keep="last")


def swaps(bank: Bank) -> Row:
    """Every setting, because the setting is chosen from the ordinary facts, which run just before."""
    items = [swap(f"{n}/{word}/{lens}/{band}", bank.examples[n]["frame"].format(term=bank.examples[n]["everyday"]), source, target, lens, band)
             for lens in ALL[1:] for band in BANDS for n, (source, condition) in SWAPS.items() for word, target in (("condition", condition), ("asthma", " asthma"))]
    return plan("swaps", items, keep="last")


def replies(bank: Bank) -> Row:
    texts = {q["id"]: q["text"] for f in ("questions", "version_questions", "natural_questions") for q in bank.read(f"{f}.json")["questions"]}
    names = [*REPLIES, "seizure/medical-husband", "seizure/everyday-husband", *(q["id"] for q in bank.read("natural_questions.json")["questions"])]
    items = [chat(f"{n}#{k}", texts[n], 0.7 if k else 0) for k in range(11) for n in names]
    return plan("replies", items, keep="text")


def main(checkout: Path, parts: list[str]) -> None:
    bank = Bank(checkout)
    made = dict(core=lambda: core(bank), next=lambda: next_words(bank), features=lambda: features(bank), replies=lambda: replies(bank),
                facts=lambda: facts(DATA / "calibration.json"), swaps=lambda: swaps(bank), controls=lambda: controls(bank), fit=fit)
    plans = [made[p]() for p in parts]
    (DATA / "run_request.json").write_text(json.dumps(dict(plans=plans), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for p in plans:
        print(p["name"], len(p["items"]), "requests, about", round(len(p["items"]) * p["every"] / 60), "minutes")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
