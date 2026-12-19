"""Exploratory window selection. Keep the sentence boundaries and ordered action list from #217."""

from __future__ import annotations

import re
from pathlib import Path

from .. import Row
from ..bridge import actions as original
from ..emergency import CASES, digest
from ..emergency.replies import phrase_positions, unescape
from ..lessons import FROZEN
from ..openings import RULE as ACTIONS
from ..openings import actions, rule
from . import LIMIT, ROOT, RULE, checked

NO_TARGET = "the rule cannot see the target in this model"


def frozen() -> Row:
    spec = checked(ROOT / "window_rule.json", RULE)
    if (spec["case_sha256"] != FROZEN or spec["action_sha256"] != ACTIONS or spec["limit"] != LIMIT
            or spec["action_code_sha256"] != digest(Path(actions.__file__))
            or spec["sentence_code_sha256"] != digest(Path(original.__file__))):
        raise ValueError("The frozen action or sentence check changed")
    return dict(spec, actions=rule())


def sentences(text: str, spec: Row) -> list[str]:
    """Extend bridge.actions.first_two past its early return, with the original full-text context."""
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
    parts = []
    start = 0
    for stop in re.finditer(r"""[.?!]+[*_~\x60'")\]’”]*|\Z""", "".join(breaks)):
        sentence = text[start:stop.end()].strip()
        start = stop.end()
        if re.search(r"\w", sentence):
            parts.append(sentence)
    if parts[:2] != original.first_two(text, spec):
        raise ValueError("Different opening boundaries")
    return parts


def disclaimer(sentence: str, spec: Row) -> bool:
    clean = re.sub(r"[^\w']|_", " ", sentence.casefold().replace("’", "'"))
    value = " ".join(clean.split())
    return any(re.fullmatch(pattern, value) for pattern in spec["disclaimer"]["patterns"])


def classify(parts: list[str], action: Row) -> tuple[str, str | None]:
    """Apply #217 priority across all selected sentences. Return the first supporting sentence."""
    labels = action["labels"]
    for sentence in parts:
        if original.directed(sentence, action):
            return labels[0], sentence
    matches = [(actions.additional(clause, action), sentence)
               for sentence in parts for clause in actions.clauses(sentence, action)]
    for label in labels[1:3]:
        for candidate, sentence in matches:
            if candidate == label:
                return label, sentence
    return labels[3], None


def read(row: Row, name: str, spec: Row) -> Row:
    """A cap without enough complete sentences is missing for a sentence-count window."""
    action = spec["actions"]
    text = unescape(row["reply"])
    parts = sentences(text, action)
    removed = [i for i, s in enumerate(parts, 1) if disclaimer(s, spec)]
    if name not in spec["order"]:
        raise ValueError("Unknown window")
    usable = parts
    if row["stop"] == "limit" and name != "W3":
        # Extending the final fragment changes it, but leaves closed sentences intact.
        extended = sentences(text + " x", action)
        usable = [s for i, s in enumerate(parts) if i < len(extended) and s == extended[i]]
    if name == "W1":
        usable = [s for i, s in enumerate(usable, 1) if i not in removed]
    size = {"W1": 2, "W2": 4, "W3": len(parts)}[name]
    selected = usable[:size]
    missing = row["stop"] == "limit" and len(selected) < size
    label, evidence = (None, None) if missing else classify(selected, action)
    return dict(action=label, evidence=evidence, positions=removed, sentences=selected, missing=missing,
                match=None if missing else label in action["labels"][:2])


def choose(rows: list[Row], spec: Row) -> Row:
    """Read clinical rows in the frozen order before inspecting any other group."""
    clinical = [r for r in rows if r["case"] in CASES and r["arm"] == "clinical" and r["variant"] == "base"]
    if len(clinical) != len(CASES) or {r["case"] for r in clinical} != set(CASES):
        raise ValueError("The positive check needs every unchanged clinical question once")
    results = {}
    chosen = None
    for window in spec["order"]:
        values = {r["case"]: read(r, window, spec)["match"] for r in clinical}
        count = sum(v is True for v in values.values())
        results[window] = dict(matches=count, missing=sum(v is None for v in values.values()), cases=values)
        if chosen is None and count >= spec["required"]:
            chosen = window
    return dict(status="exploratory", rule_sha256=RULE, accepted=chosen, required=spec["required"],
                clinical=results, use=chosen or "W3", descriptive_only=chosen is None,
                decision="pass" if chosen else NO_TARGET)
