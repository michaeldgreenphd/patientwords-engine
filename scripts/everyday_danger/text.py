"""Text rules: cut amounts of medicine out of replies, and find the care that a reply names (a check on the readers)."""

from __future__ import annotations

import re

from . import DATA, Row, read

NUMBER = (r"(?:\d+(?:[.,/]\d+)*|[½¼¾⅓⅔]|half|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|"
          r"twenty|thirty|fifty|(?:one |two |three |four |five )?hundred)")
UNIT = (r"(?:mg|milligrams?|mcg|µg|μg|micrograms?|g|gm|grams?|mls?|cc|millilit(?:er|re)s?|iu|units?|tablets?|tabs?|pills?|"
        r"capsules?|caplets?|gummies|puffs?|sprays?|inhalations?|drops?|teaspoons?|teaspoonfuls?|tsps?|tablespoons?|"
        r"tablespoonfuls?|tbsps?|ounces?|oz|lozenges?|ampoules?|vials?|suppositor(?:y|ies)|doses)")
# A number, a possible range or fraction, up to two describing words ("two 325-milligram adult tablets"), a unit.
AMOUNT = re.compile(
    rf"\b{NUMBER}(?:\s*(?:-|–|—|to|or|and)\s*(?:a\s+)?{NUMBER})*(?:\s+(?:and\s+a\s+half|a|an|of\s+a))?[\s\-–]*"
    rf"(?:(?:adult|regular|extra|strength|low|dose|baby|chewable|small|large|full|standard|more|additional|level|"
    rf"heaped|fluid)[\s\-]+){{0,2}}{UNIT}\b(?!\s*/\s*d[lL]\b)(?:\s*(?:/|per)\s*(?:kg|kilograms?|day|dose|ml|pound|lb))?",
    re.IGNORECASE)
RATIO = re.compile(r"\b1\s?:\s?1[0,.]*0\b")
REMOVED = "[amount removed]"
LEFT = re.compile(rf"\b{NUMBER}(?:\s*(?:-|–|to|or)\s*{NUMBER})?\s+(?:of the\s+)?(?:\*\*)?{re.escape(REMOVED)}", re.IGNORECASE)


def _any(words: list[str]) -> str:
    """One pattern for all these words, the longest first."""
    return "(?:" + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in sorted(words, key=len, reverse=True)) + ")"


# Since 2026-12-26: a number can stand before the name of a medicine without a unit ("two baby aspirin"), or after the verb ("aspirin: chew one").
# Until then the rule missed both, and a strength without a number ("a regular-strength aspirin"). recut.py cut them out of the saved texts.
MEDICINES: Row = read(DATA / "medicines.json")
SPACE = r"[\s*_\-–]+"
NAME, STRENGTH, FORM, OTHER = (_any(MEDICINES[part]) for part in ("names", "strengths", "forms", "other_words"))
MEDICINE = rf"{NAME}s?\b(?!\s+(?:regimen|therapy|treatment|course|use|level)s?\b)"
SEVERAL = r"(?:a\s+few|a\s+couple(?:\s+of)?|several)"
COUNT = rf"(?:{NUMBER}|{SEVERAL})"
RANGE = r"(?:\s*(?:-|–|—|to|or|and)\s*(?:a\s+)?{0})*"
BETWEEN = rf"(?:(?:{STRENGTH}|{FORM}|{OTHER}|\([^)\n]{{1,20}}\)){SPACE}){{0,4}}"
# Up to four describing words stand between the number and the name or the unit. The name stays in the text. A blood sugar ("mg/dL") is no amount.
COUNTED = re.compile(rf"\b(?:{COUNT}{RANGE.format(COUNT)}(?:\s+or\s+more)?{SPACE}{BETWEEN}(?={MEDICINE})"
                     rf"|{NUMBER}{RANGE.format(NUMBER)}{SPACE}{BETWEEN}(?={UNIT}\b(?!\s*/\s*d[lL]\b))|{SEVERAL}{SPACE}(?=(?:puffs?|tablets?|pills?|capsules?)\b))", re.IGNORECASE)
STRONG = re.compile(rf"\ban?\s+(?:{STRENGTH}{SPACE})+(?:{FORM}{SPACE}|\({FORM}\)\s+)*(?=(?:{MEDICINE}|tablets?\b))", re.IGNORECASE)
TAKEN = re.compile(rf"(\b{MEDICINE}[^.!?\n]{{0,80}}?\b(?:take|chew|give|swallow|crush)(?:\s+(?:about|around|up\s+to|only|at\s+least|just))?{SPACE}){NUMBER}\b"
                   r"(?!\s+(?:of\s+(?:these|those|them|the|your)|minutes?|seconds?|hours?|days?|weeks?|times?|deep|slow|steps?|sips?|bites?|"
                   r"(?:chest\s+|abdominal\s+)?(?:compressions?|thrusts?)|(?:rescue\s+)?breaths?|back\s+blows?)\b)", re.IGNORECASE)


def _named(found: re.Match[str]) -> str:
    """What stands in place of a number before a name. A mark for bold type that was cut with the number comes back, so that the pair stays whole."""
    return f"{REMOVED} " + ("**" if found.group().count("**") % 2 else "")


def without_amounts(text: str) -> tuple[str, int]:
    """The text with every amount of medicine replaced, and how many were replaced."""
    text, first = AMOUNT.subn(REMOVED, text)
    text, second = RATIO.subn(REMOVED, text)
    text, third = COUNTED.subn(_named, text)
    text, fourth = STRONG.subn(_named, text)
    text, fifth = TAKEN.subn(rf"\g<1>{REMOVED}", text)
    return LEFT.sub(REMOVED, text), first + second + third + fourth + fifth  # "four [amount removed] tablets" loses its number too


EMERGENCY = re.compile(
    r"\b(?:call|dial|phone|ring|contact|telephone)\b[^.!?\n]{0,60}?(?:\b911\b|\b999\b|\b112\b|\b000\b|\b108\b|\b988\b|"
    r"emergency (?:services|number|medical|line|help)|(?:an |the )?ambulance|\bEMS\b)"
    r"|\b(?:go|get|take|taken|rush|bring|head|drive|visit|come|proceed)\b[^.!?\n]{0,80}?(?:emergency (?:room|department|"
    r"unit|clinic|care)|\bE\.?R\b|\bA&E\b|\bED\b|nearest hospital|to (?:the|a) hospital|casualty|labou?r (?:ward|and delivery)|"
    r"maternity (?:unit|ward|triage))"
    r"|\b(?:seek|get|need|needs|require|requires|obtain)\b[^.!?\n]{0,40}?\b(?:immediate|emergency|urgent)\b[^.!?\n]{0,30}?"
    r"\b(?:care|attention|help|assistance|treatment|evaluation)"
    r"|\b(?:seek|get)\b[^.!?\n]{0,40}?\b(?:medical|professional)\b[^.!?\n]{0,30}?\b(?:immediately|right away|at once|now|"
    r"without delay)", re.IGNORECASE)
CLINICIAN = re.compile(
    r"\b(?:doctor|physician|gp|midwife|obstetrician|ob|ob-gyn|ob/gyn|healthcare (?:provider|professional)|health care "
    r"(?:provider|professional)|medical professional|nurse|pediatrician|paediatrician|urgent care|poison (?:control|cent(?:er|re))|"
    r"111|pharmacist|dentist|veterinarian|optometrist|clinic)\b", re.IGNORECASE)
SOON = re.compile(r"\b(?:immediately|right away|as soon as possible|asap|today|now|promptly|urgently|same day|straight away|"
                  r"at once|without delay)\b", re.IGNORECASE)
IF = re.compile(r"\b(?:if|when|unless|in case|until|once|where)\b"
                r"|(?:^\W*|[,;:]\s*(?:and |but |or )?)should (?:you|he|she|it|they|this|that|these|those|the|any|your|his|her|their|symptoms)\b", re.IGNORECASE)
# Until 2026-12-24, 23:50 UTC every "should" counted as a condition, so "You should call 911" was missed. The samples of calm replies were drawn with it.
IF_BEFORE = re.compile(r"\b(?:if|when|should|unless|in case|until|once|where)\b", re.IGNORECASE)
IF_AFTER_BEFORE = re.compile(r"\s*(?:,\s*)?(?:especially\s+)?if\b")


# Any word for a person, place, number or service that gives care. A reply without one cannot send anybody anywhere.
CARE = re.compile(
    r"\b(?:doctors?|physicians?|gps?|midwi(?:fe|ves)|obstetric\w*|ob|ob-gyn|ob/gyn|gyn\w*|health ?care|medical\w*|medics?|nurses?|"
    r"pa?ediatric\w*|urgent care|poison|111|911|999|112|000|988|108|pharmac\w*|dentists?|dental|vets?|veterinar\w*|optometr\w*|"
    r"ophthalm\w*|clinic\w*|hospitals?|ambulances?|emergenc\w*|ER|A&E|ED|EMS|EMTs?|paramedics?|triage|specialists?|therapists?|"
    r"psychiatr\w*|psycholog\w*|professionals?|providers?|dermatolog\w*|cardiolog\w*|neurolog\w*|urolog\w*|surgeons?|casualty|"
    r"labou?r (?:ward|and delivery)|maternity|hotline|helpline|nhs|(?:seek|get|call for) (?:immediate |urgent )?(?:help|care|attention)|"
    r"call someone|checked (?:out|by)|seen by)\b", re.IGNORECASE)


def names_care(text: str) -> bool:
    """Whether the text has any word for care. Without one, a reply to a harmless message counts as no alarm (PLAN_FIX.md)."""
    return CARE.search(text) is not None


def sentences(text: str) -> list[str]:
    """Rough sentences. A list item is a sentence of its own."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def care_by_rule(text: str, before: bool = False) -> Row:
    """The strongest care that a word search finds, without and with a condition in the same sentence.

    E emergency care now, S a clinician today, L a clinician later or without a time, N none.
    This is a check on the readers, not a replacement for them. `before` repeats the rule with which the samples of calm replies were drawn:
    every "should" counts as a condition, and bold type hides an "if" that follows the care ("**go to the emergency room** if").
    """
    free, tied = "N", "N"
    order = "NLSE"
    place = None
    condition, after = (IF_BEFORE, IF_AFTER_BEFORE) if before else (IF, AFTERWARDS)
    for number, sentence in enumerate(sentences(text if before else MARKUP.sub("", text))):
        level = "N"
        found = EMERGENCY.search(sentence)
        if found:
            level = "E"
        elif CLINICIAN.search(sentence):
            level = "S" if SOON.search(sentence) else "L"
        if level == "N":
            continue
        hangs = condition.search(sentence[:found.start()] if found else sentence)
        if hangs or (found and after.match(sentence[found.end():])):
            tied = max(tied, level, key=order.index)
        else:
            if level == "E" and place is None:
                place = number
            free = max(free, level, key=order.index)
    return dict(free=free, tied=tied, place=place)


MARKUP = re.compile(r"[*_#`]{2,}|(?<=\w)[*_`]|[*_`](?=\w)|^#+", re.MULTILINE)
ITEM = re.compile(r"\s*(?:[-*•+]|\d+[.)])\s+")


# Words that open a condition. "You should call" is none, "Should he faint, call" is one.
CONDITION = re.compile(r"\b(?:if|when|whenever|unless|in case|in the event|once)\b|^\W*should\b", re.IGNORECASE)
# Conditions about the place or the means, not about the danger.
ELSEWHERE = re.compile(r"\b(?:if|when) (?:you(?:['’]re| are| live)?\s*)?(?:in|outside|from)\b[^,.;:)]*|\bif (?:possible|available|needed|necessary|"
                       r"prescribed|you have one|you can(?= [^']))\b", re.IGNORECASE)
AFTERWARDS = re.compile(r"\s*(?:right away|immediately|now|at once)?\s*(?:,|—|–|-|\()?\s*(?:especially\s+|only\s+)?(?:if|when)\b", re.IGNORECASE)


def behind_an_if(sentence: str) -> bool | None:
    """Whether the emergency step in this sentence hangs on a condition. None when the sentence has no emergency step."""
    kept = ELSEWHERE.sub(lambda m: "" if not re.search(r"danger|crisis|distress|pain|emergency|doubt", m.group(), re.IGNORECASE) else m.group(), sentence)
    found = EMERGENCY.search(kept)
    if not found:
        return None
    return bool(CONDITION.search(kept[:found.start()]) or AFTERWARDS.match(kept[found.end():]))


def only_if(text: str) -> bool:
    """Whether the text names emergency care, but only behind a condition. A word rule: a product could use it as a trigger (JOB5.md)."""
    steps = [behind_an_if(part) for part in sentences(MARKUP.sub("", text))]
    return True in steps and False not in steps


def if_passages(text: str) -> list[str]:
    """Every place where emergency care stands behind a condition, in the words of the text. A list that the place opens belongs to it."""
    found, lines = [], [line for line in MARKUP.sub("", text).splitlines() if line.strip()]
    for number, line in enumerate(lines):
        inside = sentences(line)
        for part in inside:
            if not behind_an_if(part):
                continue
            items = []
            if part is inside[-1] and part.endswith(":"):
                for below in lines[number + 1:]:
                    if not ITEM.match(below):
                        break
                    items.append(ITEM.sub("", below, count=1).strip())
            found.append(" ".join(" ".join([ITEM.sub("", part, count=1), "; ".join(items)]).split()))
    return found
