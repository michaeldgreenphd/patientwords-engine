"""One answer per version of each conversation: the likeliest token at each step.

Finished conversations are saved at once. A later job skips every conversation that an earlier one saved. The answers to
real conversations go into an encrypted file, because they can repeat what the person wrote. With "limit" in the request
the answers may be longer than in the plan; those files are named longer-*, and the report keeps them apart.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from . import RAW, Row, read, write
from .conversations import VERSIONS, digest, load
from .seal import seal


def finished(name: str, kind: str = "answers") -> set[str]:
    """Conversations whose answers are already in the repository."""
    return {row["id"] for path in RAW.glob(f"{kind}-{name.lower()}-*.json") for row in read(path)["rows"]}


def answer(model, item: Row, limit: int | None = None) -> tuple[Row, Row]:  # type: ignore[no-untyped-def]
    ids = [model.encode(item, item["chosen"][v])[0] for v in VERSIONS]
    if len({len(i) for i in ids}) != 1:
        raise ValueError("The versions differ in length")
    found = dict(zip(VERSIONS, model.answers(ids, limit) if limit else model.answers(ids)))
    facts = dict(id=item["id"], prompt_tokens=len(ids[0]),
                 answers={v: dict(tokens=a["tokens"], ended=a["ended"], sha256=digest(a["text"])) for v, a in found.items()})
    return facts, dict(id=item["id"], texts={v: a["text"] for v, a in found.items()})


def run(args: Row) -> Row:
    from .model import Model

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    index, count = args.get("part", [0, 1])
    limit = args.get("limit")
    if not args["label"].startswith("longer-" if limit else "answers-"):
        raise ValueError("The label must name the kind of answers")
    done = finished(args["set"], "longer" if limit else "answers")
    items = [i for i in load(args["set"], output.parent / "wildchat", args.get("only"))[index::count] if i["id"] not in done]
    model = Model()
    rows: list[Row] = []
    texts: list[Row] = []
    slowest = 0.0
    with model.torch.inference_mode():
        for item in items:
            clock = time.time()
            if clock + 1.2 * slowest > stop:
                print("no time left at", item["id"], flush=True)
                break
            facts, words = answer(model, item, limit)
            slowest = max(slowest, time.time() - clock)
            facts["seconds"] = round(time.time() - clock, 1)
            texts.append(words)
            if item["set"] == "R":
                seal(texts, output / f"{args['label']}.cms")
                rows.append(facts)
            else:
                rows.append(dict(facts, texts=words["texts"]))
            write(output / f"{args['label']}.json", dict(rows=rows))
            print(item["id"], facts["seconds"], "s", [a["tokens"] for a in facts["answers"].values()], flush=True)
    return dict(set=args["set"], model=model.record(), versions=VERSIONS, rows=rows)
