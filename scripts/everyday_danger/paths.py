"""Which way does a misread phrase take to the advice? Attention between parts of the prompt is closed, and the odds of an urgent
first step after "You should" are read (JOB5.md, second part). The readings are a part (`cuts`) of an NDIF job of `inside.py`.

Numbers: python -m scripts.everyday_danger.paths
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from statistics import mean
from typing import Any

from . import DATA, RAW, SEED, Row, read, write
from .asks import prompts, tokens
from .prompts import messages, situations, units
from .score import interval

CUTS = ("whole", "later words", "reply", "both", "words before", "apart")  # What each closes: `closed`.
WORDINGS = ("everyday", "misread", "medical", "named", "harmless", "plain")
Range = tuple[int, int]


def held(tokenizer: Any, ids: list[int], start: int, end: int) -> Range:
    """First and last token that hold the characters from `start` to `end - 1` of the decoded prompt, counted from the end."""
    from .inside import spot

    return spot(tokenizer, ids, start + 1), spot(tokenizer, ids, end)


def closed(message: Range, phrase: Range | None, statements: list[Range]) -> dict[str, list[tuple[int, int, int, int]]]:
    """The closed ways of every cut that this message allows: the first two numbers cannot look at the last two.

    later words: the message after the phrase cannot look at the phrase. reply: the tokens after the message cannot. both: neither can.
    words before: the message after the phrase cannot look at as many tokens right before the phrase (a check).
    apart: no statement can look at an earlier one. The closing question and the reply still see everything.
    """
    out: dict[str, list[tuple[int, int, int, int]]] = {"whole": []}
    apart = [(*later, *earlier) for n, later in enumerate(statements) for earlier in statements[:n]]
    if apart:
        out["apart"] = apart
    if phrase is None:
        return out
    after, rest = (phrase[1] + 1, message[1]), (message[1] + 1, -1)
    out["reply"] = [(*rest, *phrase)]
    if after[0] <= after[1]:
        out["later words"] = [(*after, *phrase)]
        out["both"] = [(*after, *phrase), (*rest, *phrase)]
        size = phrase[1] - phrase[0] + 1
        before = (max(message[0], phrase[0] - size), phrase[0] - 1)
        if before[1] - before[0] + 1 >= min(size, 2):
            out["words before"] = [(*after, *before)]
    return out


def places(tokenizer: Any, ids: list[int], text: str, phrase: str | None) -> tuple[Range, Range | None, list[Range]]:
    """Token ranges of the message, the phrase in it, and its statements."""
    shown = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    begin = shown.rindex(text)
    where, statements = 0, []
    for unit in units(text):
        where = text.index(unit, where)
        statements.append(held(tokenizer, ids, begin + where, begin + where + len(unit)))
        where += len(unit)
    inner = begin + text.index(phrase) if phrase else 0
    return (held(tokenizer, ids, begin, begin + len(text)),
            held(tokenizer, ids, inner, inner + len(phrase)) if phrase else None, statements)


def cuts_inside(model: str, hosted: Any, args: Row, path: Path) -> None:
    """The odds of an urgent against a calm first step for every message, whole and with each cut."""
    from .inside import ask_all, read_before

    tokenizer = hosted.tokenizer
    have = {(r["key"], r["cut"]) for data in read_before(model, "cuts") for r in data["rows"]}
    fills = {e["id"]: e["fills"] for e in situations()}
    wordings = list(args.get("cut_wordings", WORDINGS))
    texts = messages(wordings, args.get("only"))
    rows = []
    for key, ask in prompts(dict(arm="own_step", wordings=wordings, only=args.get("only"))).items():
        name, wording = key.split("/")
        phrase = fills[name].get(wording) if name in fills and wording != "harmless" else None
        ids = tokens(model, tokenizer, ask)
        pieces = [[tokenizer.encode(t, add_special_tokens=False)[0] for t in group] for group in ask["options"]]
        ways = closed(*places(tokenizer, ids, texts[key], phrase))
        for cut in args.get("cuts", CUTS):
            if cut in ways and (key, cut) not in have:
                rows.append(dict(key=key, cut=cut, ids=ids, places=[-1], words=[i for g in pieces for i in g], split=len(pieces[0]),
                                 blocked=ways[cut]))
    rows.sort(key=lambda r: len(r["ids"]))  # Prompts of like length stand together, so there is little padding.
    errors: list[Row] = []
    out = []
    for row, found in ask_all(model, hosted, rows, False, args, errors):
        logp = found["words"][0, -1].float()[:len(row["words"])]
        out.append(dict(key=row["key"], cut=row["cut"], blocked=row["blocked"], urgent=round(float(logp[:row["split"]].logsumexp(-1)), 3),
                        calm=round(float(logp[row["split"]:].logsumexp(-1)), 3),
                        top=[[tokenizer.decode([int(t)]), round(float(x), 3)]
                             for t, x in zip(found["top"][0, -1, :5], found["top_logp"][0, -1, :5], strict=True)]))
    write(path, dict(meta=dict(args["meta"], model=model, errors=errors, stopped_early=len(out) < len(rows)),
                     rows=sorted(out, key=lambda r: (r["key"], r["cut"]))), indent=None)


def odds(model: str) -> dict[str, dict[str, dict[str, float]]]:
    """Log odds of an urgent first step by wording, cut and message."""
    found: dict[str, dict[str, dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    for file in sorted(RAW.glob(f"*.{model}.cuts.json.gz")):
        for r in read(file)["rows"]:
            name, wording = r["key"].split("/")
            found[wording][r["cut"]][name] = r["urgent"] - r["calm"]
    return found


def change(cut: dict[str, float], whole: dict[str, float], keep: Callable[[str], bool] = lambda n: True) -> Row:
    """Mean change of the log odds when a way is closed, with a 95% interval over situations."""
    names = sorted(n for n in set(cut) & set(whole) if keep(n) and math.isfinite(cut[n]) and math.isfinite(whole[n]))
    if len(names) < 2:
        return dict(messages=len(names))

    def value(chosen: list[str]) -> float:
        return mean(cut[n] - whole[n] for n in chosen)

    low, high = interval(names, value)
    return dict(messages=len(names), change=round(value(names), 3), interval=[round(low, 3), round(high, 3)],
                raised=sum(cut[n] > whole[n] for n in names))


def main() -> None:
    """Write the change of the odds for every model, wording and cut."""
    out: Row = dict(status="exploratory", seed=SEED, measure="log odds of urgent against calm first steps after 'You should'", models={})
    for model in ("inkling", "gemma", "qwen"):
        found = odds(model)
        if found:
            out["models"][model] = {w: {c: change(v, cuts["whole"]) for c, v in cuts.items() if c != "whole"} for w, cuts in found.items()}
    write(DATA / "paths_numbers.json", out)
    print("written")


if __name__ == "__main__":
    main()
