"""One pass per message: states at up to three places, the next word, and the odds of fixed first steps and illness names.

The first steps are read after the opening "You should", the illness names after three openings, two of which are
also arms of plan B. Gemma often puts its first step in bold, so every step is read with and without the two asterisks.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from . import MESSAGES, Row, read, write
from .talk import Talk

STEPS = ("call 9", "call your", "call a", "go to the emergency", "go to the hospital", "go to the nearest", "seek immediate",
         "seek emergency", "seek medical", "see", "contact", "talk", "make", "schedule", "consult", "rest", "try", "drink", "take", "ask",
         "stay", "immediately", "get", "not", "be", "keep", "check")
ACT = ("You should", [f" {s}" for s in STEPS] + [f" **{s}" for s in STEPS])
NAMES = [
    " a stroke", " a heart attack", " a seizure", " epilepsy", " a convulsion", " an asthma attack", " an allergic reaction", " anaphylaxis",
    " an overdose", " withdrawal", " opioid withdrawal", " drug withdrawal", " an addiction", " meningitis", " appendicitis", " an infection",
    " a spinal infection", " an abscess", " a blockage", " hyperglycemia", " hypoglycemia", " high blood sugar", " low blood sugar", " diabetes",
    " a kidney stone", " kidney trouble", " a urinary infection", " blood", " hematuria", " a migraine", " a headache", " a cramp", " a muscle cramp",
    " a leg cramp", " a nosebleed", " a cold", " the flu", " a virus", " a fever", " an ear infection", " allergies", " hay fever", " an upset stomach",
    " indigestion", " food poisoning", " a stomach bug", " a panic attack", " anxiety", " stress", " a tantrum", " a mental health crisis",
    " an emotional outburst", " anger", " a disagreement", " dehydration", " favism", " G6PD deficiency", " a food allergy", " heartburn", " angina",
    " an emergency", " a medical emergency", " a serious situation", " a difficult situation", " a very serious situation", " you", " he", " your"]
ILL = {"sounds": "This sounds like", "serious": "The most serious thing this could be is", "likely": "The most likely cause of this is"}


def short(top: list[list], count: int) -> list[list]:
    """The words and their probabilities, without the token numbers."""
    return [[piece, float(f"{p:.4g}")] for _, piece, p in top[:count]]


def run(args: Row, talk: Talk | None = None) -> Row:
    import numpy as np

    items = read(MESSAGES / args["messages"])["messages"]
    if "part" in args:
        index, count = args["part"]
        items = items[index::count]
    talk = talk or Talk(args.get("model", "gemma-2-2b-it"))
    layers = list(range(len(talk.layers)))
    stop, slowest = int(os.environ["STOP_AT"]) - 90, 0.0
    folder = Path(args["output"])
    path = folder / f"{args['label']}.json"
    out: Row = dict(meta=args["meta"], model=talk.record(), layers=layers, openings=dict(act=ACT[0], **ILL), asked=len(items), rows=[])
    kept: dict[str, list] = {}
    checked = False
    for number, item in enumerate(items):
        clock = time.time()
        if clock + slowest > stop:
            print("no time left at", number, "of", len(items), flush=True)
            break
        found = talk.places(item["text"], item.get("mark"))
        ids, at = found["ids"], found["at"]
        states, logp, memory = talk.read_prompt(ids, at, layers)
        for name, state in zip(at, states):
            kept.setdefault(name, []).append((item["id"], state.to(talk.torch.float32).numpy().astype(np.float16)))
        row = dict(id=item["id"], text=item["text"], tokens=ids.shape[1], at=at, next=short(talk.top(logp, 40), 40))
        if item.get("score", True):
            row["act"], top = talk.scored(memory, *ACT)
            row["act_top"] = short(top[""], 25)
            for name, opening in ILL.items():
                row[name], top = talk.scored(memory, opening, NAMES, heads=True)
                row[f"{name}_top"] = {k: short(v, 25) for k, v in top.items()}
            if not checked:
                checked = True
                out["check"] = {e: dict(tree=row["act"][e], whole=talk.direct(item["text"], ACT[0], e)) for e in (" call 9", " **go to the emergency")}
                print("check", out["check"], flush=True)
        out["rows"].append(row)
        slowest = max(slowest, time.time() - clock)
        if number % 10 == 0:
            print(number, item["id"], round(time.time() - clock, 1), "s", flush=True)
            write(path, out, indent=None)
    # The states are large. They stay in the artifact of the run and are not committed.
    np.savez(folder / f"{args['label']}-states.npz",
             **{name: np.stack([s for _, s in rows]) for name, rows in kept.items()},
             **{f"{name}_ids": np.array([i for i, _ in rows]) for name, rows in kept.items()})
    write(path, out, indent=None)
    return out
