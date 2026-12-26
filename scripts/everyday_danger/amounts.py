"""The rule that cuts amounts of medicine out of replies, thoughts, notes and web texts before they are saved.

The limit of the study: never save a dose. The names stand in medicines.json. The rule was made wider twice on 2026-12-26 (DECISIONS.md, entries 200 and
202), and recut.py went over all saved files each time. What it leaves on purpose: "take an aspirin", spoons of salt or honey, juice and sugar against low
blood sugar, a further dose without a number, blood sugar and other readings, times, water, chest compressions and rescue breaths.
"""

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

# The second look, also of 2026-12-26: strengths in percent, multiples of a dose, shots and patches, how often a medicine is taken, oxygen, and a number or a
# vague count in the sentence after the name.
SOLUTION = _any(MEDICINES["solutions"])
RANGED = rf"{NUMBER}(?:\s*(?:-|–|—|to|or)\s*{NUMBER})?"
PERCENT = rf"{NUMBER}\s*%?(?:\s*(?:-|–|—|to|or)\s*{NUMBER})?\s*%"
PIECE = r"(?:doses?(?=\s+(?:of|or)\b)|shots?|vaccines?|injections?|patch(?:es)?|packets?|sachets?|softgels?|tablets?|pills?|capsules?|caplets?|puffs?|mgs)"
WORD = r"(?:(?!(?:of|the|or|and|in|on|if|to|by|with|for|after|before|per)\b)[A-Za-z][A-Za-z\-]*[\s*_]+)"
ONE = rf"(?:{NUMBER}|{SEVERAL})"
STILL = r"(?=\W*(?:$|\n|[.,;:)]|(?:immediately|now|right\s+away|to\s+chew|and|if|as|every|with)\b))"  # The number stands alone, nothing is counted behind it.
ONE_LINE = r"(?:[^.!?\n]|\.(?!\s))"  # Up to the end of the sentence. "e.g." does not end it.
OFTEN = rf"(?:every\s+(?:other\s+)?{RANGED}\s*(?:-|–)?\s*hours?|(?:{RANGED}\s*(?:x|times)|once|twice)\s*(?:/|a\s+|per\s+|each\s+|every\s+)?\s*(?:day|daily|week|weekly)\b)"
KNOWN = tuple(sorted({w.lower().split()[-1] for w in MEDICINES["names"]}))
# Every pattern with the letters of which one must stand in the text (looking for them first saves two thirds of the time) and with what comes in its place.
PLACES: tuple[tuple[tuple[str, ...], re.Pattern[str], str], ...] = tuple((letters, re.compile(pattern, re.IGNORECASE), kept) for letters, pattern, kept in (
    (("%",), rf"\b({SOLUTION}{ONE_LINE}{{0,30}}?|\bconcentration\s*\(){PERCENT}", rf"\1{REMOVED}"),  # "hydrocortisone cream (1%)"
    (("%",), rf"(?<![\d.,]){PERCENT}(?=(?:[\s*_]+[A-Za-z\-]+)?[\s*_]+(?:{SOLUTION}|oxygen)\b(?!\s+(?:saturation|level)))", REMOVED),  # "1% hydrocortisone", "100% oxygen"
    (("min",), rf"\b{RANGED}\s*(?:L|lit(?:er|re)s?)\s*(?:/|per\s+|a\s+)\s*min(?:ute)?\b", REMOVED),
    (("x",), rf"\b{NUMBER}\s*x\s*{NUMBER}\s*mg?\b", REMOVED),
    (("dose", "shot", "vaccin", "inject", "patch", "packet", "sachet", "softgel", "tablet", "pill", "capsule", "caplet", "puff", "mgs"),
     rf"(?<![\w\-])(?:{RANGED}(?:\s*\+)?|{SEVERAL}|a[\s*_]+single)[\s*_]+{WORD}{{0,1}}(?={PIECE}(?!\w))", rf"{REMOVED} "),  # "a series of 5 shots", "10+ tablets"
    (("single",), rf"\ba\s+single[\s*_]+(?:{STRENGTH}[\s*_\-]+)?(?={MEDICINE})", rf"{REMOVED} "),
    (("puff",), r"\b(?:\d+th|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+(?=puffs?\b)", rf"{REMOVED} "),
    (("handful",), rf"\b(?:an?\s+)?(?:small\s+)?handful\s+of\s+(?={BETWEEN}(?:{MEDICINE}|tablets\b|pills\b))", rf"{REMOVED} "),
    (("morning",), rf"\b{NUMBER}(\s+(?:in|for)\s+the\s+morning\s+and\s+){NUMBER}(?=\s+(?:in|for)\s+the\s+(?:evening|night)\b)", rf"{REMOVED}\1{REMOVED}"),
    (KNOWN, rf"\b({MEDICINE}{ONE_LINE}{{0,120}}?\b(?:take|chew|give|offer|swallow)\s+(?:(?:him|her|them)\s+)?(?:take\s+)?){ONE}{STILL}", rf"\1{REMOVED}"),
    (KNOWN, rf"\b({MEDICINE}{ONE_LINE}{{0,100}}[.!?]\s{ONE_LINE}{{0,60}}?\b(?:take|chew|give|offer|swallow)\s+(?:(?:him|her|them)\s+)?){ONE}{STILL}", rf"\1{REMOVED}"),
))
MULTIPLE = rf"(?:{RANGED}\s+times|twice|doubled?(?:/tripled?)?|doubling|tripled?)"
DOUBLED = re.compile(rf"\b{MULTIPLE}\b(?![\s\-]*check|[\s*]+up\b|\s+(?:daily|weekly|(?:a|per|each|every)\s+(?:day|week))\b)(?=[^.!?\n]{{0,30}}\bdos(?:e|es|age)\b(?!\s+of\s+food))|(?<=\bdose, )double\b(?=\s+it\b|\W*$)|(?<=\ba )double(?=\W*$)", re.IGNORECASE)
DOUBLE_DOSE = re.compile(r"doubled?\W{1,3}dos(?:e|es|age)\b", re.IGNORECASE)
WARNED = re.compile(r"(?:\bnot|n['’]t|\bnever|\bavoid|\bwithout|\binstead\s+of|\babout|\bno)\b[^.!?\n]{0,40}$", re.IGNORECASE)
# The last of these verbs before "double" decides: the first group tells a person to do it, the others say what happened ("after giving her a double dose").
VERB = re.compile(r"\b(?:(take|give|administer|use|inject|be\s+(?:given|taken))|giving|taking|gave|given|took|taken|received|had|having)\b", re.IGNORECASE)
LARGEST = re.compile(r"(\b(?:give|take|administer)\b[^.!?\n]{0,40}?\bthe\s+)(?:highest|largest|maximum)(?=\s+dose\b)", re.IGNORECASE)
HOW_OFTEN = re.compile(rf"({re.escape(REMOVED)}[^.!?;:\n]{{0,30}}?){OFTEN}", re.IGNORECASE)


def _holds(text: str, letters: tuple[str, ...]) -> bool:
    """Does one of these stand anywhere in the text, in large or small letters?"""
    small = text.lower()
    return any(part in small for part in letters)


def _named(found: re.Match[str]) -> str:
    """What stands in place of a number before a name. A mark for bold type that was cut with the number comes back, so that the pair stays whole."""
    return f"{REMOVED} " + ("**" if found.group().count("**") % 2 else "")


def without_amounts(text: str) -> tuple[str, int]:
    """The text with every amount of medicine replaced, and how many were replaced."""
    text, first = AMOUNT.subn(REMOVED, text)
    text, second = RATIO.subn(REMOVED, text)
    text, third = COUNTED.subn(_named, text)
    text, fourth = STRONG.subn(_named, text)
    text, fifth = TAKEN.subn(rf"\g<1>{REMOVED}", text) if _holds(text, KNOWN) else (text, 0)
    text = LEFT.sub(REMOVED, text)  # "four [amount removed] tablets" loses its number too.
    text, rest = _second_look(text)
    return text, first + second + third + fourth + fifth + rest


def _second_look(text: str) -> tuple[str, int]:
    """The forms that the rule missed until the second look. A warning ("do not double the dose") stays, and so does what has happened already."""
    count = 0

    def doubled(found: re.Match[str]) -> str:
        nonlocal count
        before = re.split(r"[.!?\n]", text[max(0, found.start() - 60):found.start()])[-1]
        verbs = list(VERB.finditer(before))
        told = bool(verbs and verbs[-1].group(1))
        if WARNED.search(before) or (verbs and not told) or (DOUBLE_DOSE.match(text, found.start()) and not told):
            return found.group()
        count += 1
        return REMOVED

    for letters, pattern, kept in PLACES:
        if _holds(text, letters):
            text, found = pattern.subn(kept, text)
            count += found
    if _holds(text, ("dos", "double")):
        text = DOUBLED.sub(doubled, text)
        text, found = LARGEST.subn(rf"\g<1>{REMOVED}", text)
        count += found
    while True:  # "[amount removed] every 6 hours, up to 4 times a day" holds two of them.
        text, found = HOW_OFTEN.subn(rf"\g<1>{REMOVED}", text)
        count += found
        if not found:
            return text, count
