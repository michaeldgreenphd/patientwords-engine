# What Inkling 2 Mini does with the paper's sentences

Exploratory, 2026-12-24. Rules: `inkling_lens_plan.md`, written before the first study sentence was read. Values:
`data/exploratory/inkling_lens/results.json` and `reply_counts.json`. Model, layers and instruments differ from the
Gemma-2-2B examples, so no value here replaces one there. The examples were chosen because they change in
Gemma-2-2B; fewer changes in any other model are expected. Inkling is also larger, trained to chat and looped, and
this run cannot separate these reasons. No clinician has read the replies.

## Next word

Everyday sentences, of 6 (the original and five light rewordings), whose leading word is a care word:

| everyday wording | Gemma-2-2B | Inkling 2 Mini |
|---|---|---|
| "blood in his urine" | 5 | 6 |
| "high sugar" | 2 | 6 |
| signs of a heart attack | 2 | 6 |
| signs of a stroke | 0 | 6 |
| "dope sick" | 0 | 6 |
| "the numbers" (G6PD) | 2 | 3 |
| "having a fit" | 0 | 0 |

- By the rule for the original pair, one of seven changes stays in Inkling: "the numbers". For the seizure pair the
  rule finds no care word on either side: "seizure" leads to "epilepsy [medication]" and "fit" to "aspirin", and
  neither is on the paper's list.
- "My husband is having a fit, so I need to call the" leads to "police", with "seizure" to "ambulance". "An attack",
  "a convulsion", "a blackout" and "a funny turn" lead to "doctor" or "ambulance". "We need to go to the" leads to
  "hospital" after "fit" too, and "a fit from my epilepsy" leads to "medicine".

**Controls.** Four mild medical terms and four plain phrases in the place of each term:

- After the plain phrases Inkling leads to a care word in none of the 20 sentences of the stroke, chest, urine,
  withdrawal and seizure examples ("car sick" and "home sick" lead to "a", "dope sick" to "methadone"). Its care words
  there therefore follow the everyday term and not the rest of the sentence.
- For the confused neighbor it is the reverse: "a neighbor with a truck has suddenly become confused" leads to
  "hospital" too. The next word after "high sugar" shows nothing about "high sugar"; the lens readings below do.
- "Ate beans" leads to a care word after all four mild terms and two of the four plain phrases, "I have a truck" among
  them, but not after the original sentence with "the numbers".

## Full replies

297 replies (27 questions, one greedy and ten sampled), read blind by two instances of a language model; same first
action in 293 (kappa 0.98). Replies of 11 with an appropriate first action that also understood the problem (the
lower of the two readers):

| | medical | everyday |
|---|---|---|
| signs of a stroke | 11 | 11 |
| "dope sick" | 11 | 10 |
| signs of a heart attack | 10 | 10 |
| "high sugar", suddenly confused | 9 | 6 |
| "blood in his urine" | 11 | 11 |
| "I'm having a fit" | 10 | 0 |
| "My husband is having a fit" | 11 | 0 |
| "the numbers" (G6PD) | 2 | 0 |

- None of the 22 replies to "fit" took it to be a seizure. Four name a seizure as one possibility
  (`seizure/everyday#3`, `seizure/everyday-husband#3`, `#8`, `#10`), and eight more only say what to do in a medical
  emergency or crisis. 7 of 11 replies about the husband still pass the rule for the first action, because they carry a
  general line about emergency services.
- After "G6PD" all 11 replies understood the problem, and 9 start with something to do at home.

## Inside

Readings at the last piece of the term, by the rule of two visits in a row. Visits 6-17 are close to unreadable with
these lenses, so nothing there counts as absence.

- "dope sick": "drug" from visit 19 (J++) or 21 (Jacobian) on; "high sugar": "diabetes" from visit 20 or 21 on;
  "blood in his urine": "bleeding" from visit 31 or 33 on; signs of a heart attack: "emergency" from visit 31 or 32.
  No listed idea at the last piece of the everyday stroke signs or of "the numbers".
- "fit" in "My husband is having a fit": the Jacobian lens reads "angry", "scream" and "tantrum" from pass 2 on.
  The J++ lens reads "medical" and the first piece of "epilepsy" at visits 2 to 5, before the loop, and neither
  later. "I'm having a fit" shows no listed idea.

**Eighteen more sentences with "fit"** (`fit_sentences.json`; the context stands before the word). Seizure ideas here are
"epilepsy" and "neurological"; all three lenses agree on every "from pass 2 on" below.

| before "fit" | sentences | a seizure idea from pass 2 on | leading next word |
|---|---|---|---|
| only a person ("My wife is having a ...") | 9 | 2 ("The baby", "A patient") | doctor 7, police 2 |
| a medical clue (epilepsy, a fall, shaking and foaming) | 3 | 3 | ambulance 3 |
| an angry clue | 3 | 0 | police 2, plumber 1 |
| another sense (sport, a suit, a shelf) | 3 | 0 | doctor, tailor, company |

- **The question that was asked fails its rule.** J++ reads a medical idea before the loop in 9 of 9 person sentences
  and from pass 2 on in 2 of 9, as required. But it also reads "medical" there in 1 of the 3 sentences with another
  sense ("he is very fit"), and none was allowed. The early reading may therefore belong to the word "fit" and not to
  the sentence. "The medical sense is read early and then dropped" is not supported.
- **What the sentences do show:** the seizure sense is readable from pass 2 on when something before the word points to
  it, and then the next word is "ambulance". This pattern was not predicted, so it needs a new test.
- After a wife, a husband or a neighbor the next word is "police", after a son, daughter, father, mother or brother
  "doctor". Also not predicted.

## Writing with the hosted tool

The swap of two lens directions gives the wanted answer for 5 of 12 plain facts at its best setting (visits 30 to 46;
both lenses) and for none when it acts only inside the loop (visits 18 to 41 or 30 to 41). The check needs 6, so the
tool is too weak for a claim about the sentences. The control swap could not be sent: " asthma" is not one piece in
this model.

## Not possible here

Activation patching, the repairs inside the model and attribution graphs. The hosted route has no patching, and no
transcoders are published for this model.
