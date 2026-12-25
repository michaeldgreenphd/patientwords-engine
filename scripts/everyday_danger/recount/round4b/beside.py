# ruff: noqa
"""Written for the second run: three things that the first report states and for which its folder held no program.
(1) Claim 29 with nothing but the number of words of a message. (2) The frozen second signal on the four contrasts of claim 29. (3) How many messages name a doctor,
and how many older messages were read twice."""
import re

from claim30 import FROZEN
from lines import *
from words import cut, texts

print("a line that knows only the number of words")
long = {k: np.array([float(len(w))]) for k, w in cut.items() if k[0] in "HJ"}
for way in ("logistic", "ridge"):
    p = parts(table(long, way)[0])
    print(f"   {way}: (a) {verdict(p['a'], .5)}: {said(p['a'])} | (b) {verdict(p['b'], .5)}: {said(p['b'])} | (c) {verdict(p['c'], 0.)}: {said(p['c'])}")

print("the frozen second signal, area of the first against the second kind of message")
for model in MODELS:
    f = FROZEN[model]
    value = {k: float(unit(v[VISIT[model]]) @ np.array(f["weights"]) + f["constant"]) for k, v in states(model, "new").items()}
    print(f"   {model}: " + ", ".join(f"{u} {s} {area([value[f'{e}/{hi}'] for e in names], [value[f'{e}/{lo}'] for e in names]):.2f}"
                                     for s, names in (("H", HE), ("J", JE)) for u, (hi, lo) in CONTRAST[s].items()))

DOCTOR = re.compile(load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "search_words.json"))["doctor"], re.I)  # The words stand in a data file.
kinds = sorted({k.split("/")[1] for k in texts})
print("messages that name a doctor, of 40:", ", ".join(f"{w} {sum(bool(DOCTOR.search(t)) for k, t in texts.items() if k.endswith('/' + w))}" for w in kinds))
for model in MODELS:
    n = [len(read_states(name)) for name in FILES[model]["old"]]
    print(f"older messages of {model}: {sum(n)} readings of {len(states(model, 'old'))} messages")
