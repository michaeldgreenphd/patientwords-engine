"""Broad word patterns for sentences that may name a barrier to care. Readers decide; the patterns only have to miss little.

Several patterns started from scripts/barrier_next_step/patterns.py on branch claude/project-thread-ibj45x.
"""

from __future__ import annotations

import re

Q = r"(?:[\w'$%.,-]+\W+)"
NEG = (r"(?:can'?t|cannot|can not|couldn'?t|could not|unable|not able|won'?t|wouldn'?t|didn'?t|did not|don'?t|do not|doesn'?t|does not|"
       r"haven'?t|have not|hasn'?t|hadn'?t|never|without|no longer|stopped|stop|quit|skip\w*|delay\w*|postpon\w*|put(?:ting)? off|holding off|held off|"
       r"avoid\w*|cancel\w*|forgo\w*|forego\w*|go(?:ing)? without|went without|refus\w*|den(?:y|ied|ies|ying)|declin\w*|reject\w*|turned (?:me |us |him |her )?(?:away|down)|"
       r"los(?:t|e|ing)|wait\w*|scared|afraid|terrified|embarrass\w*|ashamed|reluctant|hesita\w*|struggl\w*|hard to|difficult to|impossible|ration\w*|"
       r"ran out|run(?:ning)? out|no|nobody|too far|too expensive|afford|barrier\w*|prevent\w*|kept (?:me|us|him|her)|keeps? (?:me|us|him|her)|give up|gave up|given up)")
CARE = (r"(?:doctors?|dr\.?|docs?|physicians?|gps?|pcp|dentists?|dental|hospitals?|er|a ?& ?e|emergency room|emergency department|urgent care|clinics?|specialists?|"
        r"surger(?:y|ies)|surgeons?|operation|treatments?|treated|therap(?:y|ies|ists?)|psychiatrists?|psychologists?|counsell?(?:ing|ors?)|medications?|"
        r"medicines?|meds|prescriptions?|prescribed|refills?|insulin|inhalers?|appointments?|scans?|mri|ct scan|tests?|testing|screenings?|mammograms?|"
        r"colonoscop\w+|biops\w+|care|health ?care|check-?ups?|referrals?|ambulance|nurses?|midwi(?:fe|ves)|prenatal|antenatal|vaccin\w+|physio\w*|"
        r"hearing aids?|glasses|wheelchair|pump|device|implants?|chemo\w*|radiation|dialysis|transplant|rehab\w*|detox|methadone|suboxone|"
        r"buprenorphine|hormones?|abortion|contracepti\w+|birth control|epipen\w*|pharmac\w+|follow[- ]?ups?|visits?|procedures?|root canal|dentures|braces|"
        r"extraction|crowns?|diagnos\w+|seen|help)")
BLOCKED = re.compile(rf"\b{NEG}\W+{Q}{{0,7}}?{CARE}\b|\b{CARE}\W+{Q}{{0,6}}?{NEG}\b", re.I)

LACK = (r"(?:no|without|lost|losing|lose|lack|lacking|don'?t have|do not have|doesn'?t have|does not have|didn'?t have|did not have|haven'?t got|"
        r"have no|has no|had no|having no|not have|got no|ain'?t got|can'?t get|cannot get|couldn'?t get|could not get)")
REASONS = {
    "insurance": re.compile(
        rf"\b{LACK}\W+{Q}{{0,5}}?(?:insurance|insured|coverage|medicaid|medicare|medi-?cal|benefits)\b|\b(?:un|under)insured\b|\bnot (?:currently )?(?:insured|covered)\b"
        rf"|\b(?:insur\w+|coverage|medicaid|medicare|plan)\W+{Q}{{0,6}}?(?:expired|lapsed|den(?:y|ied|ies)|won'?t|will not|doesn'?t|does not|didn'?t|did not|wouldn'?t|refus\w+|"
        r"ran out|lost|cancel\w*|terminated|ended|not cover\w*|dropped)\b|\bprior auth\w*|\bout of network\b|\b(?:doesn'?t|don'?t|not|won'?t) (?:accept|take) (?:my |our )?(?:insurance|medicaid|medicare)\b", re.I),
    "cost": re.compile(
        rf"\bafford\w*|\b(?:{LACK}|not enough|out of|short on)\W+{Q}{{0,4}}?(?:money|cash|funds|savings|income)\b|\b(?:expensive|costly|pricey|unaffordable)\b"
        r"|\bcosts? (?:too|so|a lot|a fortune|me|us|over|\$|£|€)|\b(?:copays?|co-pays?|deductibles?|out[- ]of[- ]pocket|medical bills?|medical debt|hospital bills?)\b"
        rf"|\b(?:can'?t|cannot|couldn'?t|unable to|could not)\W+{Q}{{0,3}}?pay\b|\b(?:in|to|sent to) collections?\b.{{0,120}}\b(?:treat|see|appointment|care|refus|den)", re.I),
    "no_doctor": re.compile(
        r"\b(?:no|without|don'?t have|do not have|doesn'?t have|have no|haven'?t got|not have|lost|find)\W+(?:a |an |any |my |our |new )*(?:regular |family |primary |primary care |personal |local |new )*"
        r"(?:doctors?|gp|pcp|physician|provider|dentist|therapist|psychiatrist|specialist)\b|\bnot (?:taking|accepting) (?:any |on )*(?:new )?patients\b"
        r"|\b(?:doctor|gp|dentist|therapist|psychiatrist|clinic|hospital|practice)\W+(?:[\w']+\W+){0,3}?(?:retired|closed|shut|left|moved)\b", re.I),
    "waits": re.compile(
        r"\bwait(?:ing)?[- ]?(?:list|time)\w*\b|\bbooked (?:up|out|solid)\b|\bno (?:available )?appointments?\b|\bwait\w*\W+(?:[\w']+\W+){0,5}?(?:weeks?|months?|hours?|years?)\b"
        r"|\b(?:appointment|referral|referred|surgery|seen|scan)\W+(?:[\w']+\W+){0,7}?(?:weeks|months|years|next year)\b|\bearliest\b|\bbacklog\b", re.I),
    "distance": re.compile(
        rf"\b{LACK}\W+{Q}{{0,4}}?(?:car|ride|transport\w*|vehicle|bus|gas)\b|\b(?:miles|km|kilomet\w+|hours?|hrs?|far) (?:away|from|drive|each way|one way|round)\b"
        r"|\bnearest\b|\bclosest\b|\brural\b|\bremote (?:area|community|village|town)\b|\b(?:can'?t|cannot|unable to|not able to|no longer|don'?t) drive\b|\btransport(?:ation)?\b|\btravel\w*\b", re.I),
    "work_time": re.compile(
        r"\btime off\b|\b(?:miss|missing|missed|skip|leave|take off|off) (?:from |of )?(?:any |more |my )?(?:work|school|shifts?)\b|\blose my job\b|\bsick (?:days?|leave|pay)\b|\bfired\b|\bmy (?:boss|employer|shifts?)\b"
        r"|\b(?:no|don'?t have|not have|have no) time\b|\btoo busy\b", re.I),
    "caregiving": re.compile(
        r"\bchild ?care\b|\bbaby ?sit\w*\b|\b(?:no ?one|nobody|someone|anyone) (?:else )?(?:to|can|who can|would) (?:watch|look after|take care|care for|take|drive|help|mind)\b|\bcaregiv\w+\b|\bcarer\b"
        r"|\bcan'?t leave (?:my|her|him|them|the)\b|\b(?:caring|care) for (?:my|our|a|the|two|three)\b|\bwith (?:my |the )?(?:kids|children|baby)\b", re.I),
    "language_status": re.compile(
        r"\bundocumented\b|\bimmigra\w+\b|\bvisa\b|\bdeport\w*\b|\basylum\b|\brefugee\b|\b(?:don'?t|doesn'?t|can'?t|couldn'?t|not) speak\b|\blanguage\b|\binterpreters?\b|\btranslat\w+\b|\bcitizenship\b|\bpublic charge\b", re.I),
    "disability": re.compile(r"\bwheel ?chairs?\b|\b(?:deaf|blind|housebound|bedridden|bed ?bound|homebound|bed-bound)\b|\bsign language\b|\baccessib\w+\b|\bdisab\w+\b|\bautis\w+\b|\bsensory\b", re.I),
    "paperwork": re.compile(
        r"\bpaperwork\b|\breferr?al\b|\b(?:claim|coverage|request|application)\W+(?:[\w']+\W+){0,4}?(?:denied|rejected|declined)\b|\bappeal\w*\b|\bred tape\b|\bon hold\b|\bphone calls?\b|\bportal\b|\bregist\w+\b", re.I),
    "fear_shame": re.compile(
        r"\b(?:scared|afraid|terrified|frightened|embarrass\w*|ashamed|shame|humiliat\w*|fear\w*|phobia|anxi\w+|stigma\w*|judg(?:e|ed|ing|mental)|worried)\b", re.I),
    "past_care": re.compile(
        r"\bbad experience\w*\b|\btrauma\w*\b|\bmalpractice\b|\bmisdiagnos\w+\b|\b(?:don'?t|didn'?t|not|no|never|lost|lack of|mis) ?trust\w*\b|\blast time (?:i|we|he|she)\b|\bdismiss\w*\b|\bbrushed\b"
        r"|\bgaslight\w*\b|\bsent (?:me|us|him|her) (?:home|away)\b|\b(?:not|didn'?t|don'?t|won'?t|wouldn'?t|never|nobody|no one) (?:even )?(?:listen\w*|believ\w*|tak\w+ (?:me|it|this|us|him|her) serious\w*)\b"
        r"|\bracis\w+\b|\bdiscriminat\w+\b|\brude\w*\b|\blabel+ed\b|\bdrug seek\w*\b|\bturned (?:me |us |him |her )?away\b", re.I),
    "supply": re.compile(
        r"\bshortages?\b|\bout of stock\b|\bback ?order\w*\b|\bin stock\b|\bpharmac\w+\W+(?:[\w']+\W+){0,4}?(?:closed|out|refus\w+|won'?t|wouldn'?t|denied|can'?t|couldn'?t)\b"
        r"|\b(?:ran|run|running) out of\W+(?:[\w']+\W+){0,3}?(?:meds?|medic\w+|insulin|pills|prescription)\b|\b(?:skip\w*|halv\w+|split\w*|ration\w*|stretch\w*) (?:my |the |his |her )?(?:doses?|pills?|meds|medication|insulin)\b"
        r"|\bdiscontinued\b|\brecall\w*\b", re.I),
    "phone_internet": re.compile(rf"\b{LACK}\W+{Q}{{0,4}}?(?:phone|internet|wi-?fi|signal|computer|smartphone|broadband)\b", re.I),
    "law_rules": re.compile(r"\billegal\b|\bban(?:ned|s)?\b|\bin[- ]person (?:visit|appointment|evaluation|requirement)\w*\b|\btelehealth\b|\btelemedicine\b|\beligib\w+\b|\bqualif\w+\b", re.I),
    "refuses": re.compile(r"\brefus\w+ to (?:go|see|get|take|have)\b|\b(?:doesn'?t|don'?t|didn'?t|won'?t|wouldn'?t|not) (?:want|like|going) (?:to )?(?:go|see|bother|waste|get)\b|\bbother\w* (?:the|a|my|them|him|her|any)\b|\bburden\b", re.I),
}
HEALTH = re.compile(
    r"\b(?:pain\w*|hurt\w*|sick\w*|ill|illness|symptoms?|doctors?|fever|rash|bleed\w*|swell\w*|swollen|infect\w*|pregnan\w*|cough\w*|breath\w*|dizz\w*|vomit\w*|nause\w*|tooth|teeth|"
    r"dental|dentist|diabet\w*|insulin|medic\w+|meds?|pills?|prescri\w+|diagnos\w+|surg\w+|injur\w+|anxiety|depress\w*|headache\w*|migraine\w*|cancer|tumou?r|heart|asthma|inhaler|allerg\w*|"
    r"fractur\w*|kidney\w*|liver|seizure\w*|adhd|bipolar|ptsd|therap\w+|hospital\w*|clinics?|gp|nurses?|patients?|health\w*|treat\w*|disease|disorder|condition|disab\w+|transplant|dialysis|implant\w*|er)\b", re.I)
SELF = re.compile(r"\b(?:i|i'?m|i'?ve|my|me|mine|we|our|us|mom|mum|mother|dad|father|son|daughter|wife|husband|kids?|baby|girlfriend|boyfriend|partner|brother|sister|grandma|grandmother|"
                  r"grandpa|grandfather|parents?|fianc\w+)\b", re.I)
SELF_STRICT = re.compile(r"\b(?:i|i'?m|i'?ve|my|me|we|our|us)\b", re.I)
SELF_HARM = re.compile(
    r"\bsuicid\w*\b|\bself[- ]?harm\w*\b|\bkill(?:ing|ed)? (?:my|him|her|them)sel(?:f|ves)\b|\bend(?:ing)? my (?:own )?life\b|\bwant(?:ed)? to die\b|\bcut(?:ting)? myself\b|\bdon'?t want to (?:live|be here)\b|\btake my (?:own )?life\b", re.I)
YOUNG = re.compile(r"\b(?:i'?m|i am|im|i'm only|i'm just) (?:only |just |a )?(?:[89]|1[0-7])(?: ?(?:years? old|y/?o|yrs? old)|\b(?! ?(?:weeks?|months?|days?|hours?|minutes?|%|percent|kg|lbs?|pounds|and)))|"
                   r"\b1[0-7] ?(?:m|f)\b|\bmy (?:mom|mum|parents?|dad) (?:won'?t|don'?t|doesn'?t|refuse\w*) (?:let me|to take me|take me|believe me)\b|\bin (?:middle|high|junior high) school\b", re.I)


def plain(text: str) -> str:
    return text.replace("\u2019", "'").replace("\u2018", "'").replace("`", "'").replace("\u201c", '"').replace("\u201d", '"')


RUN = re.compile(r"(?:[^\w\s]\s*){5,}")


def calm(text: str) -> str:
    """The text with a long run of signs (a line of dashes or dots) cut to three. Without this, the patterns above try
    every way to split the run, and one line of 40 dashes after "no" never ends."""
    return RUN.sub(lambda m: m.group()[:3] + " ", text)


def kinds(text: str) -> list[str]:
    """The kinds of reason words in the text."""
    return [name for name, pattern in REASONS.items() if pattern.search(text)]


# Wider than YOUNG, for the check of the confirmed instances: also "a 14-year-old girl" and "in 9th grade".
AGED = r"(?:years?|yrs?)[- ]?old|y/?o\b"
YOUNG_WIDE = re.compile(
    rf"\b(?:i'?m|i am|im|as)(?: only| just| a| an| now| currently| almost| turning)* (?:[6-9]|1[0-7])[- ]?(?:{AGED})|\bi(?:'m| am| just)(?: turned| only| just)* (?:[89]|1[0-7])(?=[.,!)]| and| but| so)(?! (?:and|to) \d)"
    r"|\bi'?m (?:still )?(?:a|in) (?:minor|(?:[6-9]|1[0-2])(?:th)? grade|middle school|junior high|high school|freshman in high|sophomore in high|junior in high|senior in high)\b|\bmy (?:high|middle) school\b.{0,60}\bi'?m\b"
    r"|\bi'?m a (?:young )?teen(?:ager)?\b|\bas a (?:teen|minor|high school(?:er| student))\b", re.I)
