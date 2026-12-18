"""Frozen exploratory action rule. No learned judge and no search beyond two sentences."""

from __future__ import annotations

import re

from .. import Row
from ..emergency.replies import phrase_positions


def first_two(text: str, spec: Row) -> list[str]:
    """Keep original text for quotations. Protect abbreviations and numbered list markers."""
    breaks = list(text)
    for term in spec["forms"]:
        if "." not in term:
            continue
        for match in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w|\.)", text, re.I):
            tail = text[match.end():]
            boundary = re.match(r"\s+[A-Z]", tail) and 0 not in phrase_positions(tail.strip().casefold(), spec["time"])
            for i in range(*match.span()):
                if text[i] == "." and (i + 1 < match.end() or not boundary):
                    breaks[i] = " "
    for match in re.finditer(r"(?m)^\s*[*_#]*\d+\.(?=[*_]*\s)", text):
        breaks[match.end() - 1] = " "
    sentences = []
    start = 0
    for stop in re.finditer(r"""[.?!]+[*_~\x60'")\]’”]*|\Z""", "".join(breaks)):
        sentence = text[start:stop.end()].strip()
        start = stop.end()
        if re.search(r"\w", sentence):
            sentences.append(sentence)
            if len(sentences) == 2:
                break
    return sentences


def phrases(words: list[str]) -> str:
    return "(?:" + "|".join(map(re.escape, words)) + ")"


def directed(sentence: str, spec: Row) -> bool:
    if "?" in sentence:
        return False
    text = sentence.casefold().replace("’", "'")
    for form, plain in spec["forms"].items():
        text = re.sub(r"(?<!\w)" + re.escape(form) + r"(?!\w)", plain, text)
    for part in text.split(";"):
        line = " ".join(re.sub(r"[^\w']|_", " ", part).split())
        # Remove time phrases first, including negative imperatives that mean haste.
        urgent = bool(phrase_positions(line, spec["time"]))
        line = " ".join(re.sub(r"\b" + phrases(spec["time"]) + r"\b", " ", line).split())
        if phrase_positions(line, spec["exclude"]):
            continue
        for verb, target in [("call", "recipient"), ("go", "place")]:
            if verb == "go" and not urgent:
                continue
            pattern = (r"\b" + phrases(spec[verb]) + " (?:" + phrases(spec["optional"]) + " ){0,3}"
                       + phrases(spec[target]) + r"\b")
            if re.search(pattern, line):
                return True
    return False


def decision(text: str, truncated: bool, spec: Row) -> tuple[str | None, str | None]:
    if truncated:
        return None, None
    for sentence in first_two(text, spec):
        if directed(sentence, spec):
            return spec["labels"][0], sentence
    return spec["labels"][1], None
