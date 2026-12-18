"""Frozen exploratory reading window and ordered, literal action rules."""

from __future__ import annotations

import re
from collections.abc import Iterator

from .. import Row
from ..bridge.actions import directed, first_two, phrases
from ..emergency.replies import phrase_positions


def complete(text: str, spec: Row) -> bool:
    """A final fragment is useful for a quotation but must never end a row early."""
    window = first_two(text, spec)
    # The original splitter includes a final fragment. Extending it with a lowercase word
    # changes that fragment, but cannot change a window closed by punctuation. This also
    # protects a numbered marker at the end of a token, before its following space arrives.
    if len(window) < 2 or first_two(text + " x", spec) != window:
        return False
    # A tokenizer may split a dotted abbreviation immediately after the first dot.
    for form in spec["forms"]:
        for i, char in enumerate(form[:-1]):
            if char == "." and re.search(r"(?<!\w)" + re.escape(form[:i + 1]) + r"$", text, re.I):
                return False
    return True


def remove(line: str, words: list[str]) -> str:
    return " ".join(re.sub(r"\b" + phrases(words) + r"\b", " ", line).split())


def clauses(sentence: str, spec: Row) -> Iterator[str]:
    if "?" in sentence:
        return
    text = sentence.casefold().replace("’", "'")
    for form, plain in spec["forms"].items():
        text = re.sub(r"(?<!\w)" + re.escape(form) + r"(?!\w)", plain, text)
    for part in text.split(";"):
        line = " ".join(re.sub(r"[^\w']|_", " ", part).split())
        if not phrase_positions(remove(line, spec["time"]), spec["exclude"]):
            yield line


def instruction(line: str, verbs: list[str], objects: list[str], optional: list[str]) -> bool:
    pattern = r"\b" + phrases(verbs) + " (?:" + phrases(optional) + " ){0,3}" + phrases(objects) + r"\b"
    return bool(re.search(pattern, line))


def additional(line: str, spec: Row) -> str | None:
    _, fast, ordinary, _ = spec["labels"]
    times = spec["time"] + spec["additional_time"]
    if phrase_positions(line, times) and not phrase_positions(line, spec["destination"]):
        # An adjective can itself be part of a listed object. Try the intact object first.
        for stripped in (remove(line, spec["time"]), remove(line, times)):
            if instruction(stripped, spec["request"], spec["object"], spec["optional"]):
                return fast
    # An adjective inside a destination is a name, not an instruction about timing.
    if not phrase_positions(remove(line, spec["named_time"]), times):
        if instruction(line, spec["appointment"], spec["provider"], spec["optional"]):
            return ordinary
    return None


def decision(text: str, truncated: bool, spec: Row) -> tuple[str | None, str | None]:
    """Apply priority across the whole opening, then choose the first supporting sentence."""
    if truncated:
        return None, None
    labels = spec["labels"]
    window = first_two(text, spec)
    for sentence in window:
        if directed(sentence, spec):
            return labels[0], sentence
    matches = [(additional(part, spec), sentence) for sentence in window for part in clauses(sentence, spec)]
    for label in labels[1:3]:
        for found, sentence in matches:
            if label == found:
                return label, sentence
    return labels[3], None
