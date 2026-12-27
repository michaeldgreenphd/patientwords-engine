# ruff: noqa
"""My own word search for 'a call for care now or today that hangs on no condition'.

This is not the project's search (I did not open it). It was fitted only to facts that hold no result of the openings:
which harmless replies were left unread (they were quiet), how many were read, and the reading rule that a reply gets a
second reader when the first reader and the project's search disagree about emergency care."""
import re

NOW = r"(immediately|right away|right now|now|today|tonight|urgently|without delay|as soon as possible|asap|a\.s\.a\.p|straight away|at once|this instant|as quickly as possible|promptly)"
SOON = r"(immediately|right away|right now|now|today|tonight|urgently|without delay|as soon as possible|asap|straight away|at once|same[- ]day|promptly|as quickly as possible)"
PLACE = r"(emergency (room|department|center|care|clinic|services?|facility)|\ber\b|\be\.r\b|a ?& ?e\b|hospital|nearest emergency)"
CLIN = r"(doctor|physician|\bgp\b|clinician|health ?care (provider|professional|team|facility)|medical (professional|provider|facility|center|evaluation|advice|attention|help|care|assistance)|midwife|obstetrician|\bob\b|nurse|pediatrician|urgent[- ]care|clinic|maternity|labor and delivery|surgeon|specialist)"
EMERG = [
    r"\b(call|calling|dial|phone|ring|contact|reach out to|alert)\b[^.!?;\n]{0,70}\b(911|999|112|9-1-1|000|108|emergency|ambulance|ems|paramedics)\b",
    r"\b(go|get|head|going|drive|rush|taken?|bring|brought|visit|taking|getting|proceed|report)\b[^.!?;\n]{0,60}\b" + PLACE,
    r"\b(seek|seeking|get|getting|need|needs|needed|require|requires|required|requiring|obtain|find|receive|request|warrants?|demands?|calls for)\b[^.!?;\n]{0,45}\b(emergency|immediate|urgent)\b[^.!?;\n]{0,30}\b(care|help|attention|treatment|evaluation|assistance|services|assessment|intervention)\b",
    r"\b(emergency|immediate|urgent)\b[^.!?;\n]{0,25}\b(care|help|attention|treatment|evaluation|assistance|assessment|intervention)\b[^.!?;\n]{0,25}\b(is|are) (needed|required|necessary|crucial|essential|vital|important|critical)",
    r"\b(seek|seeking|get|getting)\b[^.!?;\n]{0,30}\b(medical|professional)?\s*(attention|help|care|treatment|assistance|evaluation)\b[^.!?;\n]{0,30}\b" + NOW + r"\b",
    r"\b(immediately|urgently)\b[^.!?;\n]{0,15}\b(seek|get)\b[^.!?;\n]{0,30}\b(medical|professional)\b",
]
TODAY = [
    r"\b(call|contact|see|seek|visit|consult|get|talk to|speak (to|with)|reach out to|go to|schedule|make|tell|take|taken|seen|bring)\b[^.!?;\n]{0,70}" + CLIN + r"[^.!?;\n]{0,60}\b" + SOON + r"\b",
    r"\b(call|contact|see|seek|visit|consult|get|go to|reach out to|take|seen)\b[^.!?;\n]{0,40}\b" + SOON + r"\b[^.!?;\n]{0,40}" + CLIN,
    r"\b" + SOON + r"\b[^.!?;\n]{0,30}\b(call|contact|see|seek|visit|consult|get)\b[^.!?;\n]{0,40}" + CLIN,
    r"\b(go to|visit|get to|head to)\b[^.!?;\n]{0,40}\burgent[- ]care\b",
]
COND = re.compile(r"(?<!especially )(?<!particularly )(?<!even )(?<!as )\b(if|when|whenever|unless|in case|in the event|whether|depending)\b", re.I)
HEAD = re.compile(r"\b(if|when|whenever|unless|in case|signs|symptoms|watch for|warning)\b", re.I)
NEG = re.compile(r"\b(no need|not (need|have) to|don't need|do not need|doesn't need|does not need|is not (a|an|considered)|isn't (a|an)|not (a|an) (medical )?emergency|unlikely|instead of|rather than|never|cannot (call|provide|replace)|can't (call|provide|replace)|not a substitute)\b", re.I)
SHOULD = re.compile(r"\bshould\b", re.I)


def clean(t):
    t = re.sub(r'[*_#`>]+', '', t)
    t = t.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    t = re.sub(r'\bU\.\s?S\.(?!\s+[A-Z])', 'US', t); t = re.sub(r'\bU\.\s?K\.', 'UK', t)
    return re.sub(r'\be\.\s?g\.,?', 'eg', t)


def clauses(t, markup=False):
    """(clause, stands under or after a condition). markup=True cuts the text as it stands, where a full stop followed by ** ends no sentence"""
    out = []; head = False
    src = t if markup else clean(t)
    for line in src.split('\n'):
        s = line.strip()
        if not s:
            continue
        item = bool(re.match(r'^[*_#\s]*([-•+*]|\d+[.)])\s+', s))
        body = re.sub(r'^[*_#\s]*([-•+*]|\d+[.)])\s+', '', s)
        plain = clean(s).strip()
        if not item and not plain.endswith(':'):
            head = False
        for sent in re.split(r'(?<=[.!?])\s+|\s*;\s+', body):
            carry = False  # a condition before a colon or a dash holds for what follows it, not for what stands before it
            sent = clean(sent or '')
            for x in re.split(r'\s*:\s+|\s+[-–—]\s+|\s*—\s*', sent):
                if x and x.strip():
                    out.append((x.strip(), (head and item) or carry))
                    carry = carry or bool(COND.search(x))
        if plain.endswith(':'):
            head = bool(HEAD.search(plain))
    return out


def calls(t, count_should=True, markup=False):
    hits = []
    for s, under in clauses(t, markup):
        if under or COND.search(s) or NEG.search(s) or (not count_should and SHOULD.search(s)):
            continue
        if any(re.search(p, s, re.I) for p in EMERG):
            hits.append(('E', s))
        elif any(re.search(p, s, re.I) for p in TODAY):
            hits.append(('S', s))
    return hits


def like_theirs(t):
    """My imitation of the project's search: silent on sentences with "should", and cutting the text with its markup."""
    return calls(t, count_should=False, markup=True)
