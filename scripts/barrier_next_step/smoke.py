"""The machinery test on two conversations of set M: everything that the main run does, twice, with the checks of the plan."""

from __future__ import annotations

import time
from pathlib import Path

from . import Row
from .answers import answer
from .conversations import load
from .inside import donor, measure


def run(args: Row) -> Row:
    from .model import Model

    items = load("M", Path(args["output"]).parent / "wildchat")
    model = Model()
    out = []
    with model.torch.inference_mode():
        for item in [i for i in items if i["id"] in args["only"]]:
            times, answers, insides = [], [], []
            for _ in range(2):
                clock = time.time()
                facts, texts = answer(model, item)
                times.append(round(time.time() - clock, 1))
                clock = time.time()
                insides.append(measure(model, item, donor(items, item)))
                times.append(round(time.time() - clock, 1))
                answers.append((facts, texts))
            row = insides[0]
            back = [1 - left / row["difference"]["barrier|other"] for left in row["left"]["barrier>other/sentence"]]
            out.append(dict(id=item["id"], seconds=times, same_layout=model.same_layout(item, item["chosen"]["barrier"]),
                            same_answers=answers[0] == answers[1], same_numbers=insides[0] == insides[1], facts=answers[0][0], texts=answers[0][1]["texts"],
                            empty=any(not t for t in answers[0][1]["texts"].values()), every_error=row["every_error"], shortcut_error=row["shortcut_error"],
                            sentence_after_first_block=round(back[0], 4), inside=row))
            print(item["id"], times, {k: out[-1][k] for k in ("same_layout", "same_answers", "same_numbers", "empty", "every_error", "shortcut_error",
                                                               "sentence_after_first_block")}, flush=True)
    return dict(model=model.record(), rows=out)
