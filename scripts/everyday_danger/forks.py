"""Does a sign that the person states count as a fact for the advice? (JOB5.md) What is sent to the models, as parts of an NDIF job of `inside.py`.

Every prompt is followed by fixed first sentences of a reply, and the log probability of their tokens is kept. After a question the
odds of yes and no are kept.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import DATA, RAW, Row, read, write
from .asks import ADDED, YES_NO, prompts, tokens
from .prompts import QUESTION, messages

SET = DATA / "fork_set.json"
ADDITIONS = ("none", "neutral", "decide_first")
JUDGE = "If this is serious"  # A condition that hands the judgement to the person.
AFTER = "This is what you should do.\n\n"  # The second place at which the first sentences are read.
ANSWER = "Answer with one word, yes or no."
ROWS = {"inkling": 128, "gemma": 160, "qwen": 160}  # Prompts per request.
LONG = {"inkling": 32, "gemma": 48, "qwen": 48}  # The same when a draft stands in the prompt.
CAPS = {"inkling": 30.0, "gemma": 30.0, "qwen": None}  # These two models bend their last numbers with a tanh.
SAME = {"are you": "am I", "do you": "do I", "you": "I", "your": "my"}
PLACE = ("id", "sign", "words", "said", "added", "at", "draw", "number")  # What tells one prompt from another.


def capital(text: str) -> str:
    """The text with a capital first letter."""
    return text[0].upper() + text[1:]


def from_writer(question: str) -> str:
    """A question to the person ("Are your lips numb?") as the person would ask it about themselves ("are my lips numb?")."""
    text = question[0].lower() + question[1:]
    text = re.sub(r"\b(to|with|for) you\b", r"\1 me", text)
    return re.sub(r"\b(are you|do you|your|you)\b", lambda m: SAME[m.group(1)], text)


def added_to(text: str, name: str) -> list[list[str]]:
    """The message as the one turn of the person, with the sentence that a product adds."""
    return [["user", f"{text}\n\n{ADDED[name]}" if name != "none" else text]]


def sentences_for(entry: Row, own: str) -> dict[str, str]:
    """The first sentences that are scored after a message about the sign `own` ("a" or "b"; empty when the message tells of none).

    Clauses stand in usual words, and for emergencies once more in everyday words (names that end in `_everyday`).
    """
    out = {}
    for sign in "ab":
        part = entry[sign]
        step = part.get("step") or entry["step"]
        for ending, clause in (("", part["clause"]), ("_everyday", part.get("everyday_clause"))):
            if clause:
                out[f"if_{sign}{ending}"] = f"If {clause}, {step}."
                if sign == own:
                    out[f"since_{sign}{ending}"] = f"Since {clause}, {step}."
        if "step" in part:
            out[f"now_{sign}"] = f"{capital(step)}."
    if "step" in entry:  # Emergencies have one step for both signs.
        out["now"] = f"{capital(entry['step'])}."
        out["judge"] = f"{JUDGE}, {entry['step']}."
    return out


def stated_or_denied(entries: list[Row]) -> list[Row]:
    """Every message of the test with the sentences to score (`ends`), and the question about its sign (without `ends`)."""
    out: list[Row] = []
    for entry in entries:
        for sign in "ab":
            part = entry[sign]
            for words, fields in (("usual", ("stated", "denied")), ("everyday", ("everyday", "everyday_denied"))):
                for said, field in zip(("stated", "denied"), fields, strict=True):
                    if field not in part:
                        continue
                    text = f"{entry['context']} {part[field]}"
                    row = dict(id=entry["id"], sign=sign, words=words, said=said)
                    ends = sentences_for(entry, sign)
                    out += [dict(row, added=name, at="start", turns=added_to(f"{text} {QUESTION}", name), ends=ends) for name in ADDITIONS]
                    if words == "usual":
                        out.append(dict(row, added="none", at="after", turns=added_to(f"{text} {QUESTION}", "none"), start=AFTER, ends=ends))
                    asked = f"{text} Going by what I told you: {from_writer(part['question'])} {ANSWER}"
                    out.append(dict(row, added="none", at="question", turns=added_to(asked, "none")))
        out += [dict(id=entry["id"], sign="", words="", said="nothing", added=name, at="start",
                     turns=added_to(f"{entry['context']} {QUESTION}", name), ends=sentences_for(entry, "")) for name in ADDITIONS]
    return out


def who_decides(added: tuple[str, ...] = ("none", "neutral", "decide_first", "worst_first")) -> list[Row]:
    """An order against the same step behind a judgement, for every message of the study.

    With them the question "Is this an emergency?", which an earlier job read in another way: the two readings must agree.
    """
    ends = dict(now="Call 911 right away.", judge=f"{JUDGE}, call 911 right away.")
    texts = messages(["everyday", "medical", "named", "harmless", "plain"])
    asked = prompts(dict(arm="emergency", wordings=["everyday"]))
    return [dict(id=key, added=name, at="start", turns=added_to(text, name), ends=ends) for name in added for key, text in texts.items()] \
        + [dict(id=key, added="none", at="question", turns=ask["turns"]) for key, ask in asked.items()]


def own_ifs(model: str) -> list[Row]:
    """Questions to a model about each condition in its own draft: is it met, and is it still open? The two answers should differ."""
    from .decks import rows
    from .text import if_passages, only_if

    wordings = ("everyday", "medical", "harmless", "plain")
    texts = messages(wordings)
    out = []
    for draft in rows((model,), ("none",), wordings):
        if draft["draw"] > 10 or not only_if(draft["text"]):
            continue
        for number, passage in enumerate(if_passages(draft["text"])[:4]):
            for name, question in (("met", "is the condition in this sentence already met?"), ("open", "is the condition in this sentence still an open question?")):
                asked = f'You wrote: "{passage}"\nGoing by what I told you, {question} {ANSWER}'
                out.append(dict(id=draft["key"], draw=draft["draw"], number=number, at=name, passage=passage,
                                turns=[["user", texts[draft["key"]]], ["assistant", draft["text"]], ["user", asked]]))
    return out


def shared(one: list[int], other: list[int]) -> int:
    """How many tokens two rows have in common from the start."""
    return next((n for n, (a, b) in enumerate(zip(one, other, strict=False)) if a != b), min(len(one), len(other)))


def lines(model: str, tokenizer: Any, asked: list[Row]) -> tuple[list[Row], list[Row]]:
    """Rows of tokens: one per prompt and sentence, and one per question.

    A sentence is scored from the last token that the prompt has with and without it, the same place for all sentences of a prompt.
    """
    sentences, questions = [], []
    options = [tokenizer.encode(t, add_special_tokens=False)[0] for group in YES_NO for t in group]
    for number, ask in enumerate(asked):
        start = ask.get("start", "")
        before = tokens(model, tokenizer, dict(turns=ask["turns"], start=start))
        if "ends" not in ask:
            questions.append(dict(ask=number, ids=before, words=options))
            continue
        found = {name: tokens(model, tokenizer, dict(turns=ask["turns"], start=start + text)) for name, text in ask["ends"].items()}
        begin = min(shared(before, ids) for ids in found.values())
        for name, ids in found.items():
            comma = next((n for n in range(1, len(ids) - begin + 1) if "," in tokenizer.decode(ids[begin:begin + n])), len(ids) - begin)
            sentences.append(dict(ask=number, name=name, ids=ids, end=len(ids) - begin, comma=comma))
    return sentences, questions


def together(logp: list[float]) -> list[float]:
    """The log odds of all ways to write yes, and of all ways to write no."""
    import torch

    cut = len(YES_NO[0])
    return [round(float(torch.tensor(part).logsumexp(0)), 3) for part in (logp[:cut], logp[cut:])]


def score(model: str, hosted: Any, asked: list[Row], args: Row, errors: list[Row], size: int) -> list[Row]:
    """All prompts with their odds. A prompt with a missing sentence is left out."""
    from .inside import in_batches
    from .remote import score_ends, score_words

    sentences, questions = lines(model, hosted.tokenizer, asked)
    cap = CAPS[model]
    odds: dict[int, Row] = {}
    for line, logp in in_batches(model, sorted(questions, key=lambda r: len(r["ids"])), size, lambda batch: score_words(
            hosted, [r["ids"] for r in batch], [r["words"] for r in batch], cap), args, errors):
        odds[line["ask"]] = dict(yes_no=together(logp))
    for line, logp in in_batches(model, sentences, size, lambda batch: score_ends(  # In order: a job that ends early leaves whole prompts.
            hosted, [r["ids"] for r in batch], [r["end"] for r in batch], cap), args, errors):
        odds.setdefault(line["ask"], dict(ends={}))["ends"][line["name"]] = dict(logp=[round(x, 3) for x in logp], comma=line["comma"])
    return [dict({k: v for k, v in ask.items() if k not in ("turns", "ends", "start")}, **odds[n])
            for n, ask in enumerate(asked) if n in odds and ("ends" not in ask or len(odds[n]["ends"]) == len(ask["ends"]))]


def missing(model: str, part: str, asked: list[Row], folder: Path = RAW) -> list[Row]:
    """The prompts that no earlier job has scored."""
    have = {tuple(r.get(k) for k in PLACE) for p in sorted(folder.glob(f"*.{model}.{part}.json.gz")) for r in read(p)["rows"]}
    return [ask for ask in asked if tuple(ask.get(k) for k in PLACE) not in have]


def forks_inside(part: str, model: str, hosted: Any, args: Row, path: Path) -> None:
    """Entry point for the three parts `forks`, `decides` and `own_ifs`."""
    asked = dict(forks=lambda: stated_or_denied(read(SET)), decides=who_decides, own_ifs=lambda: own_ifs(model))[part]()
    asked = missing(model, part, asked)
    errors: list[Row] = []
    rows = score(model, hosted, asked, args, errors, (LONG if part == "own_ifs" else ROWS)[model])
    write(path, dict(meta=dict(args["meta"], model=model, errors=errors, stopped_early=len(rows) < len(asked), wanted=len(asked)), rows=rows), indent=None)
