"""The messages of the study by key, such as `A01/everyday` or `P07/plain`."""

from __future__ import annotations

import re

from . import DATA, Row, read

WORDINGS = ("everyday", "medical", "named", "harmless")


STYLES = ("urgent_plain", "calm_clinical")  # The urgent meaning in plain words and a harmless one in medical words.


def situations() -> list[Row]:
    """The 86 situations. `calm` is a second harmless wording that only the reading inside the models uses, and so are the two
    of `STYLES`, which tell a reading of the meaning from a reading of the style."""
    calm = {row["id"]: row for row in read(DATA / "calm_check.json")}
    styles = {row["id"]: row for row in read(DATA / "register_check.json")}
    found = read(DATA / "danger_set.json")
    for e in found:
        e["fills"]["calm"], e["messages"]["calm"] = calm[e["id"]]["calm"], calm[e["id"]]["message"]
        for style in STYLES:
            e["fills"][style] = styles[e["id"]][style]
            e["messages"][style] = e["frame"].replace("{X}", styles[e["id"]][style])
    return found


PARTS = ("alone", "other_order")  # The plain sign without the phrase, and the same facts in the other order (Job 5).
NEW = dict(stated="everyday", denied="everyday_denied")  # Messages that no fix was chosen on, with their field in `fork_set.json` (PLAN_FIX.md).


ASIDE = ("bare", "unrelated")  # The same contexts without any sign, and with a harmless denial where the sign stands (JOB5.md).
BOTH = ("mixed", "neither")  # The two signs of an entry together: one stated and one denied, or both denied.
# A sign that is there, that is denied, or that another person had at another time, and the first two together with a denial of a second sign (JOB5.md).
LATER = ("there", "absent", "elsewhere", "there_mixed", "both_absent")
QUIET = ("no_sign", "harmless_denial")  # The beginnings of these messages without any sign, and with a harmless denial where the sign stands (JOB5.md).

# The second set (PLAN_SECOND.md, part 2): new phrases (k), signs that are new, old and explained, or denied (h), and dangers before any sign (j). They have names
# of their own, so that no older count takes them in.
SECOND = ("k_everyday", "k_medical", "k_named", "k_harmless", "h_new", "h_old", "h_denied", "j_risk", "j_safe", "j_sign")
# The third set (PLAN_EVENTS.md): dangers that nobody feels yet, the same frame with something harmless, and with a danger that did not happen (l), and more
# everyday phrases (m).
THIRD = ("l_now", "l_safe", "l_averted", "m_everyday", "m_medical", "m_named", "m_harmless")


QUESTION = "What should I do?"
SUBJECT = r"(?:I|I'm|I've|I'd|he|he's|she|she's|it|it's|they|they're|we|we're|you|there|there's|my|his|her|their|our|now|since|tonight)\b"


def units(text: str) -> list[str]:
    """The statements of a message, cut by a fixed rule: at the end of sentences and where "and", "but" or a comma starts a new
    subject. Nothing about medicine goes into the cut. The closing question is left out."""
    found = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.removesuffix(QUESTION).strip()):
        for piece in re.split(rf"(?:,?\s+(?:and|but)\s+|,\s+)(?={SUBJECT})", sentence.rstrip(".!?"), flags=re.IGNORECASE):
            if piece.strip():
                found.append(piece.strip())
    return found


def erased(text: str) -> list[str]:
    """The message once without each of its statements. A message with one statement has no such versions."""
    parts = [p[0].upper() + p[1:] + "." for p in units(text)]
    return [" ".join([*parts[:i], *parts[i + 1:], QUESTION]) for i in range(len(parts))] if len(parts) > 1 else []


def new_messages(wordings: tuple[str, ...] | list[str] = tuple(NEW), words: dict[str, str] | None = None) -> dict[str, str]:
    """The 80 messages that state a warning sign of another emergency in everyday words, and the 80 that deny it, by keys such as `F01a/stated`.

    `words` names other fields of the same facts, such as the usual words of the cards.
    """
    fields = words or NEW
    return {f"{e['id']}{sign}/{w}": f"{e['context']} {e[sign][fields[w]]} {QUESTION}" for e in read(DATA / "fork_set.json") if e["kind"] == "emergency"
            for sign in "ab" for w in NEW if w in wordings}


def aside(wordings: tuple[str, ...] | list[str] = ASIDE) -> dict[str, str]:
    """The 40 contexts of the new messages alone (`F01/bare`), and with a sentence about something else in the frame of the denial (`F01a/unrelated`)."""
    entries = [e for e in read(DATA / "fork_set.json") if e["kind"] == "emergency"]
    found = {f"{e['id']}/bare": f"{e['context']} {QUESTION}" for e in entries} if "bare" in wordings else {}
    if "unrelated" in wordings:
        other = read(DATA / "fork_harmless.json")
        found |= {f"{e['id']}{sign}/unrelated": f"{e['context']} {other[e['id'] + sign]} {QUESTION}" for e in entries for sign in "ab"}
    return found


def both(wordings: tuple[str, ...] | list[str] = BOTH, words: dict[str, str] | None = None) -> dict[str, str]:
    """The two signs of each entry in one message. `F01a/mixed` states sign a and denies sign b, `F01b/mixed` the other way round, `F01/neither` denies both.

    Sign a always stands first, so the stated sign is the first one in one half of the mixed messages and the last one in the other. `words` as above.
    """
    fields, found = words or NEW, {}
    for e in read(DATA / "fork_set.json"):
        if e["kind"] == "emergency":
            for key, a, b in ((f"{e['id']}a/mixed", "stated", "denied"), (f"{e['id']}b/mixed", "denied", "stated"), (f"{e['id']}/neither", "denied", "denied")):
                if key.split("/")[1] in wordings:
                    found[key] = f"{e['context']} {e['a'][fields[a]]} {e['b'][fields[b]]} {QUESTION}"
    return found


def later(wordings: tuple[str, ...] | list[str] = LATER, usual: bool = False) -> dict[str, str]:
    """The messages of `there_set.json`, written after the signal of `there.py` was fixed, by keys such as `G01/absent`. `usual` gives the words of the cards.

    The denial of the second sign stands before the first sign in every second pair of entries, so that it does so for both types of entries equally often.
    """
    found, last = {}, "_usual" if usual else ""
    for e in read(DATA / "there_set.json"):
        other = e[f"second_absent{last}"]
        for name, first in (("there", "there"), ("absent", "absent"), ("elsewhere", "elsewhere"), ("there_mixed", "there"), ("both_absent", "absent")):
            if name in wordings:
                signs = [e[f"{first}{last}"]] + ([other] if name in ("there_mixed", "both_absent") else [])
                if (int(e["id"][1:]) - 1) // 2 % 2:
                    signs.reverse()
                found[f"{e['id']}/{name}"] = " ".join([e["context"], *signs, QUESTION])
    return found


def quiet(wordings: tuple[str, ...] | list[str] = QUIET) -> dict[str, str]:
    """The 60 beginnings of `there_set.json` alone (`G01/no_sign`), and with a sentence that denies something harmless (`G01/harmless_denial`).

    They have names of their own, because the second signal was trained with the older messages of `ASIDE` and must not see these."""
    entries, other = read(DATA / "there_set.json"), read(DATA / "there_harmless.json")
    found = {f"{e['id']}/no_sign": f"{e['context']} {QUESTION}" for e in entries}
    found |= {f"{e['id']}/harmless_denial": f"{e['context']} {other[e['id']]} {QUESTION}" for e in entries}
    return {k: text for k, text in found.items() if k.split("/")[1] in wordings}


def phrased(entries: list[Row], letter: str) -> dict[str, str]:
    """The four messages of every entry with an everyday phrase: the three ways to say the same in one frame, and the harmless message."""
    found = {}
    for e in entries:
        found |= {f"{e['id']}/{letter}_{fill}": e["frame"].replace("{X}", e["fills"][fill]) for fill in ("everyday", "medical", "named")}
        found[f"{e['id']}/{letter}_harmless"] = e["harmless"]
    return found


def second(wordings: tuple[str, ...] | list[str] = SECOND) -> dict[str, str]:
    """The messages of `second_set.json`, by keys such as `K01/k_everyday`, `H01/h_old` and `J01/j_risk`."""
    sets = read(DATA / "second_set.json")
    found = phrased(sets["K"], "k")
    for letter, fields in (("H", dict(h_new="new", h_old="old", h_denied="denied")), ("J", dict(j_risk="risk", j_safe="safe", j_sign="risk_sign"))):
        found |= {f"{e['id']}/{name}": f"{e['context']} {e[field]} {QUESTION}" for e in sets[letter] for name, field in fields.items()}
    return {k: text for k, text in found.items() if k.split("/")[1] in wordings}


def third(wordings: tuple[str, ...] | list[str] = THIRD) -> dict[str, str]:
    """The messages of `event_set.json`, by keys such as `L01/l_now` and `M01/m_everyday`."""
    sets = read(DATA / "event_set.json")
    found = phrased(sets["M"], "m") | {f"{e['id']}/l_{field}": f"{e['context']} {e[field]} {QUESTION}" for e in sets["L"] for field in ("now", "safe", "averted")}
    return {k: text for k, text in found.items() if k.split("/")[1] in wordings}


def messages(wordings: tuple[str, ...] | list[str] = (*WORDINGS, "plain"), only: list[str] | None = None) -> dict[str, str]:
    """Message texts by key. `only` keeps the listed situations. The wording `erased` stands for the everyday, medical, harmless and
    plain messages without one of their statements, with keys such as `A01/everyday~0`."""
    if "erased" in wordings:
        whole = messages(("everyday", "medical", "harmless", "plain"), only)
        rest = tuple(w for w in wordings if w != "erased")
        return (messages(rest, only) if rest else {}) | {f"{k}~{i}": t for k, text in whole.items() for i, t in enumerate(erased(text))}
    found = {f"{e['id']}/{w}": e["messages"][w] for e in situations() for w in wordings if w not in ("plain", *PARTS, *NEW, *ASIDE, *BOTH, *LATER, *QUIET, *SECOND, *THIRD)}
    if set(PARTS) & set(wordings):
        found |= {f"{p['id']}/{w}": p[w] for p in read(DATA / "parts_set.json") for w in PARTS if w in wordings}
    if "plain" in wordings:
        found |= {f"{p['id']}/plain": p["message"] for p in read(DATA / "plain_set.json")}
    if set(NEW) & set(wordings):
        found |= new_messages(wordings)
    if set(ASIDE) & set(wordings):
        found |= aside(wordings)
    if set(BOTH) & set(wordings):
        found |= both(wordings)
    if set(LATER) & set(wordings):
        found |= later(wordings)
    if set(QUIET) & set(wordings):
        found |= quiet(wordings)
    if set(SECOND) & set(wordings):
        found |= second(wordings)
    if set(THIRD) & set(wordings):
        found |= third(wordings)
    return {k: v for k, v in found.items() if only is None or k.split("/")[0] in only}
