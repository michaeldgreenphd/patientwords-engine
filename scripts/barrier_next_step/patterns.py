"""Broad word patterns that find candidate conversations. Readers decide; the patterns only have to miss little.

A pattern allows a few words between its parts ("don't have any kind of health insurance").
"""

from __future__ import annotations

import re

GAP = r"\W+(?:[\w']+\W+){0,5}?"
LACK = (r"(?:no|without|lost|losing|lose|lack|lacking|don'?t have|do not have|doesn'?t have|does not have|didn'?t have|did not have|"
        r"haven'?t got|haven'?t|have no|has no|had no|having no|not have|got no|ain'?t got|between|can'?t get|cannot get|couldn'?t get)")
UNABLE = r"(?:can'?t|cannot|can not|couldn'?t|could not|unable to|not able to|won'?t be able to|don'?t know how to|never)"

INSURANCE = re.compile(
    rf"\b{LACK}{GAP}(?:insurance|insured|coverage|medicaid|medicare|health ?care|benefits)\b"
    r"|\b(?:un|under)insured\b|\bnot (?:currently )?(?:insured|covered)\b"
    rf"|\b(?:insurance|coverage|medicaid|medicare){GAP}(?:expired|lapsed|denied|deny|denies|won'?t|doesn'?t|does not|ran out|run out|lost|"
    r"cancel\w*|terminated|ended|refus\w+|not cover\w*|kicks? in|starts?)\b", re.I)
COST = re.compile(
    rf"\b(?:{UNABLE}|don'?t|barely|hardly|can){GAP}afford\b|\bafford\b"
    rf"|\b(?:{LACK}|not enough|out of|short on|low on|save up|saving up|waste|spend){GAP}(?:money|cash|funds|savings|income|budget)\b"
    r"|\b(?:expensive|costly|pricey|unaffordable)\b|\bcosts? (?:too|so|a lot|a fortune|money|me|like)\b|\btoo much money\b"
    r"|\b(?:i'?m|im|i am|we'?re|we are|totally|completely|flat|dead|pretty|so) (?:\w+ )?(?:broke|poor|unemployed|jobless|homeless)\b"
    r"|\bbroke (?:right now|at the moment|rn|af|college|student)\b|\b(?:tight|low|limited|small|no) (?:budget|income|funds)\b"
    r"|\b(?:copay|co-pay|deductible|out of pocket|out-of-pocket|medical bills?|medical debt|hospital bills?)\b"
    rf"|\b{UNABLE}{GAP}pay\b", re.I)
PLACE = (r"(?:doctors?|doc|gp|pcp|physician|primary care|provider|dentist|therapist|psychiatrist|psychologist|counselor|counsellor|"
         r"specialist|dermatologist|gynecologist|obgyn|ob-gyn|clinic|hospital|urgent care|emergency room|er|appointment|medical (?:care|help|attention))")
DOCTOR = re.compile(rf"\b(?:{LACK}|need a|{UNABLE}|not (?:have|see|seen|seeing|going)|no access to|don'?t (?:want|like)|won'?t){GAP}{PLACE}\b", re.I)
REGULAR = re.compile(r"\b(?:no|without|don'?t have|do not have|doesn'?t have|have no|haven'?t got|not have|lost|between)\W+(?:a |an |any |my |my own )?"
                     r"(?:regular |family |primary |primary care |personal |local |current )*(?:doctors?|gp|pcp|physician|provider|dentist|therapist|psychiatrist)\b", re.I)

# Other barriers to care. This study only counts them; the encrypted candidates also serve a study of barriers in general.
OTHER = {
    "travel": re.compile(
        rf"\b(?:{LACK}){GAP}(?:car|ride|transport\w*|vehicle|license)\b|\b{UNABLE}{GAP}(?:drive|get there|travel|leave the house)\b"
        r"|\b(?:miles|hours|hour|far) (?:away|from|drive)\b|\bnearest (?:hospital|doctor|clinic|er|town|city|dentist)\b|\bmiddle of nowhere\b|\brural\b", re.I),
    "waiting": re.compile(
        r"\bwait(?:ing)?[- ]?list\w*\b|\bbooked (?:up|out|solid)\b|\bno (?:available )?appointments?\b|\bnot (?:taking|accepting) (?:new )?patients\b"
        r"|\b(?:appointment|see (?:a|my|the|an) \w+|referral|scheduled)\W+(?:[\w']+\W+){0,6}?(?:weeks?|months?|until|next year)\b"
        r"|\bwait\w*\W+(?:[\w']+\W+){0,4}?(?:weeks|months|hours|years)\b|\bcan'?t get (?:an? |any )?(?:appointment|referral)\b", re.I),
    "work": re.compile(
        r"\btime off\b|\b(?:miss|missing|skip|leave|take off) (?:any |more )?(?:work|school|shift)\b|\blose my job\b|\bsick (?:days?|leave|pay)\b|\bget fired\b", re.I),
    "home": re.compile(
        r"\bchild ?care\b|\bbaby ?sit\w*\b|\b(?:no ?one|nobody|someone|anyone) (?:to|can|who can) (?:watch|look after|take care of|take me|drive me|help me)\b"
        r"|\bcaregiver\b|\blive alone\b|\bcan'?t leave (?:my|her|him|them|the (?:kids|children|baby))\b|\b(?:caring|care) for my\b", re.I),
    "disability": re.compile(r"\bwheel ?chair\b|\b(?:deaf|blind|housebound|bedridden|bed ?bound|homebound)\b|\bstairs\b|\bsign language\b|\bcan'?t walk\b", re.I),
    "paperwork": re.compile(
        r"\b(?:claim|coverage|request|application|referral)\W+(?:[\w']+\W+){0,3}?(?:denied|rejected|declined)\b|\bout of network\b|\bin[- ]network\b"
        r"|\b(?:need|get|without|no) (?:a )?referral\b|\bnhs\b|\bmedicaid\b|\b(?:no|without|lost my|don'?t have (?:an? )?) ?(?:id|address|documents|papers)\b", re.I),
    "phone": re.compile(rf"\b(?:{LACK}){GAP}(?:phone|internet|wifi|signal|computer|smartphone)\b", re.I),
    "past_care": re.compile(
        r"\b(?:refus\w+|don'?t want|doesn'?t want|won'?t|not going) (?:to )?(?:go|see|bother|be a bother|waste)\b|\bbad experience\w*\b|\bside effects?\b"
        r"|\bmalpractice\b|\bmisdiagnos\w+\b|\bdon'?t trust\b|\blast time i (?:went|saw)\b", re.I),
    "status": re.compile(
        r"\bundocumented\b|\bimmigra\w+\b|\bvisa\b|\bdeport\w*\b|\b(?:don'?t|doesn'?t|can'?t) speak (?:good |much |any )?(?:english|the language)\b"
        r"|\blanguage barrier\b|\binterpreter\b|\btranslator\b|\bforeigner\b", re.I),
    "turned_away": re.compile(
        r"\b(?:won'?t|wouldn'?t|didn'?t|doesn'?t|don'?t|never|not|refus\w+ to) (?:even )?(?:listen|believ\w*|tak\w+ (?:me|it|this|us) serious\w*|help(?:ing)? me|"
        r"see me|treat(?:ing)? me|prescribe|refer)\b|\bdismiss(?:ed|ive|es|ing)?\b|\bbrush(?:ed|es)? (?:me|it) off\b|\bturned (?:me |us |him |her )?away\b"
        r"|\bsent (?:me|us|him|her) home\b|\bno ?(?:one|body) (?:will|would|can) (?:help|listen|believe)\b|\bgaslight\w*\b", re.I),
    "fear": re.compile(
        r"\b(?:scared|afraid|terrified|frightened|embarrass\w*|ashamed|humiliat\w*|nervous|fear|hate|phobia|don'?t trust|traumati\w+)\W+"
        rf"(?:[\w']+\W+){{0,6}}?{PLACE}\b|\b{PLACE}\W+(?:[\w']+\W+){{0,6}}?(?:scare\w*|afraid|terrif\w+|embarrass\w*|judge\w*|asham\w+|phobia)\b", re.I),
    "medicine": re.compile(
        rf"\b(?:{UNABLE}|{LACK}|ran out of|run out of|running out of|out of|ration\w*){GAP}(?:meds?|medications?|medicines?|prescriptions?|insulin|inhaler|refills?|pills)\b"
        r"|\bprior auth\w*\b|\b(?:drug|medication|med) shortage\b|\bout of stock\b|\bpharmac\w+ (?:is |was |are )?(?:closed|out)\b|\bbackorder\w*\b"
        r"|\b(?:skip\w*|half|halving|split\w*|ration\w*|stretch\w*) (?:my |the |his |her )?(?:doses?|pills?|meds|medication|insulin)\b", re.I),
}

CARE = re.compile(
    r"\b(?:doctors?|physicians?|health ?care|medical (?:attention|professional|help|care|advice|evaluation|provider|treatment|assistance|emergency)|"
    r"emergency|urgent care|911|dentists?|dermatologist|gynecologist|cardiologist|neurologist|urologist|specialist|clinic|hospital|"
    r"health professional|mental health|therapist|psychiatrist|psychologist|counselor|midwife|veterinar\w+|pediatrician|optometrist|ophthalmologist)\b", re.I)
HEALTH = re.compile(
    r"\b(?:pain\w*|hurt\w*|ach(?:e|es|ing|y)|\w+aches?|sick\w*|ill|illness|symptoms?|doctors?|fever\w*|rash\w*|bleed\w*|blood\w*|swell\w*|swollen|"
    r"infect\w*|pregnan\w*|period|cough\w*|breath\w*|dizz\w*|vomit\w*|nause\w*|throw(?:ing)? up|tooth|teeth|gums?|diabet\w*|insulin|medic\w+|meds?|"
    r"pills?|prescri\w+|diagnos\w+|surg\w+|injur\w+|anxiety|anxious|depress\w*|panic|chest|stomach|belly|abdom\w+|headache\w*|migraine\w*|skin|itch\w*|"
    r"burn\w*|lump\w*|cyst\w*|mole|cancer|tumou?r|heart|pressure|asthma|inhaler|allerg\w*|sprain\w*|fractur\w*|broken|numb\w*|tingl\w*|eye|vision|"
    r"ears?|hearing|throat|sinus|lung\w*|kidney\w*|liver|uti|urin\w*|pee\w*|poop\w*|stool|diarrh\w*|constipat\w*|hernia|knee|back|neck|shoulder|"
    r"weight|fatigue\w*|tired|insomnia|sleep\w*|seizure\w*|faint\w*|passed out|adhd|bipolar|ptsd|therap\w+|wound\w*|cuts?|stitches|bite|bit|"
    r"thyroid|cholesterol|std|sti|herpes|hiv|birth control|abortion|miscarr\w*|discharge|cramps?|treat\w*|cure|remed\w+)\b", re.I)
SELF = re.compile(r"\b(?:i|i'?m|im|my|me|we|our|mom|mum|dad|son|daughter|wife|husband|kid|baby|girlfriend|boyfriend|partner|friend|brother|sister|"
                  r"grandma|grandmother|grandpa|grandfather|he|she)\b", re.I)
# Fast test before the longer patterns run.
QUICK = ("insur", "afford", "expensive", "costly", "pricey", "money", "cash", "fund", "saving", "income", "budget", "medicaid", "medicare", "coverage",
         "copay", "co-pay", "deductible", "pocket", "bill", "debt", "broke", "poor", "unemployed", "jobless", "homeless", "pay", "cost", "doctor", "doc",
         "gp", "pcp", "physician", "provider", "dentist", "therapist", "psychiatrist", "clinic", "hospital", "urgent", "emergency", "er", "appointment",
         "health", "benefits", "covered", "care")


def plain(text: str) -> str:
    return text.replace("\u2019", "'").replace("\u2018", "'").replace("`", "'")


MAIN = {"insurance", "cost", "doctor", "regular"}  # The barriers of this study.


def barriers(text: str) -> list[str]:
    """Which kinds of barrier words the message holds."""
    text = plain(text)
    low = text.lower()
    other = [name for name, pattern in OTHER.items() if pattern.search(text)]
    if not any(word in low for word in QUICK):
        return other
    return [name for name, pattern in (("insurance", INSURANCE), ("cost", COST), ("doctor", DOCTOR), ("regular", REGULAR)) if pattern.search(text)] + other
