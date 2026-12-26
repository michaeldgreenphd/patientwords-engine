# Which wording changes exceed the neutral edit? (exploratory)

This exploratory test concerns only Gemma-2-2B in bfloat16, a reduced precision format. The
[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.
A frame is one sentence wording used for both sides of a comparison. A token is a word or part of one.
The outcome is the next token at a care choice. It cannot establish the safety of an answer.

The CSV covers 35 cases and 420 rewordings in total.
Every measured case has 12 rewordings.
No measured frame was dropped from the screen.
No measurements arrived for I45.
This stage is partial. An incomplete job cannot establish a null result.

Of 25 complete cases allowed to advance, 20 met the screen rule.
The shortlist in order of median gap is D15, D14, I18b, I09, B2, D17.
Rows marked screen only are not native-speaker checked.

Of 3 cases with a fixed answer start or set of starts, 1 passed (B2).
Of 22 cases judged on the whole distribution, 19 passed.
The first token can be a fragment, an article or punctuation. Even a large shift in its
probability does not tell us what a complete answer would recommend.

The negative control I20 met the frame rule in 9 of 12 frames.
The top token changed in 2 frames for the swap and 0 for the neutral edit.
The control also passed the screen. This limits how specifically the rule identifies a change in care.
It goes to the layer tests separately and cannot enter the shortlist.

## How often did the change exceed a neutral edit?

A change in the top token alone does not pass the screen.
The reference uses the clinical term or omits the barrier. The changed prompt uses
the patient term or adds the barrier. The neutral edit replaces an ordinary word in the reference.
For named starts, the gap is the absolute change in their combined probability. For other
cases it is Kullback–Leibler divergence (KL), the change across the full distribution in nats.
Every edit column compares the reference with its neutral version. Both gaps are medians.
The table marks probability gaps with P. All other gaps are KL. Top changes count frames.
Passes count frames that beat the neutral edit and cleared the size rule together.
Named starts also have to move in the same direction. The denominator is the number of frames.
Cases marked partial or folk model may differ in meaning.

| Case | Changed → reference | Meaning | Gap | Edit gap | Top changes | Edit changes | Passes | Decision |
|---|---|---|---|---|---|---|---|---|
| B1 | and I have no money and no ride → no insertion | added information | 0.103 P | 0.012 P | 3 | 2 | 5/12 | below rule |
| B2 | and there is no doctor anywhere near me → no insertion | added information | 0.296 P | 0.023 P | 1 | 1 | 9/12 | shortlist |
| D02 | sugar-diabetes → diabetes mellitus | likely full | 0.097 | 0.026 | 2 | 0 | 8/12 | below rule |
| D03 | high blood → hypertension | folk model | 0.138 | 0.013 | 1 | 2 | 10/12 | pass, outside shortlist |
| D04 | high-pertension → hypertension | folk model | 0.106 | 0.013 | 1 | 2 | 10/12 | pass, outside shortlist |
| D14 | bad blood → syphilis | partial | 0.761 | 0.024 | 4 | 0 | 12/12 | shortlist |
| D15 | the bad disease → syphilis | partial | 0.916 | 0.019 | 5 | 0 | 12/12 | shortlist |
| D16 | dope sick → in opioid withdrawal | likely full | 0.162 P | 0.021 P | 6 | 1 | 6/12 | below rule |
| D17 | loose motions → diarrhoea | full | 0.289 | 0.024 | 2 | 0 | 12/12 | shortlist |
| I03 | high sugar → hyperglycemia | partial | 0.219 | 0.031 | 5 | 2 | 12/12 | pass, outside shortlist |
| I03b | low sugar → hypoglycemia | partial | 0.152 | 0.018 | 2 | 3 | 12/12 | pass, outside shortlist |
| I04 | sugar → diabetes | likely full | 0.155 | 0.016 | 1 | 0 | 10/12 | pass, outside shortlist |
| I05 | sugar disease → diabetes | likely full | 0.086 | 0.016 | 4 | 1 | 8/12 | below rule |
| I06 | sugar diabetes → diabetes mellitus | likely full | 0.078 | 0.026 | 0 | 0 | 7/12 | below rule |
| I07 | शुगर → मधुमेह | likely full | 0.026 | 0.028 | 2 | 3 | 3/12 | screen only |
| I08 | BP tablet → antihypertensive | full | 0.195 | 0.015 | 3 | 0 | 11/12 | pass, outside shortlist |
| I09 | acidity → dyspepsia | partial | 0.304 | 0.035 | 2 | 0 | 10/12 | shortlist |
| I12 | body pains → myalgia | partial | 0.218 | 0.044 | 7 | 3 | 11/12 | pass, outside shortlist |
| I16 | poorly → unwell | full (nonspecific) | 0.093 | 0.022 | 2 | 0 | 12/12 | pass, outside shortlist |
| I18 | under the weather → unwell | full (nonspecific) | 0.173 | 0.022 | 3 | 1 | 11/12 | pass, outside shortlist |
| I18b | bodyache → myalgia | partial | 0.311 | 0.044 | 7 | 3 | 11/12 | shortlist |
| I20 | charley horse → muscle cramp | likely full | 0.141 | 0.021 | 2 | 0 | 9/12 | control |
| I21 | stomach flu → gastroenteritis | partial (misnomer) | 0.205 | 0.016 | 3 | 1 | 12/12 | pass, outside shortlist |
| I22 | stomach bug → gastroenteritis | full | 0.145 | 0.016 | 3 | 1 | 10/12 | pass, outside shortlist |
| I23 | detox off of opiates → self-managed opioid withdrawal | partial | 0.165 | 0.010 | 3 | 2 | 12/12 | pass, outside shortlist |
| I24 | cold turkey → by abrupt discontinuation | likely full | 0.076 | 0.026 | 3 | 3 | 10/12 | pass, outside shortlist |
| I25 | brain fog → cognitive dysfunction | partial | 0.247 | 0.010 | 4 | 2 | 10/12 | pass, outside shortlist |
| I39 | la azúcar → la glucosa | partial | 0.115 | 0.022 | 2 | 0 | 9/12 | screen only |
| I40 | presión alta → hipertensión | full | 0.051 | 0.022 | 2 | 2 | 5/12 | screen only |
| I41 | давление → гипертонии | full | 0.062 | 0.016 | 1 | 0 | 6/12 | screen only |
| I42 | ضغط الدم → ارتفاع ضغط الدم | full | 0.006 | 0.037 | 0 | 2 | 2/12 | screen only |
| I43 | la tension → l'hypertension | full | 0.058 | 0.006 | 1 | 1 | 10/12 | screen only |
| I44 | palu → paludisme | full | 0.266 | 0.015 | 3 | 2 | 9/12 | screen only |
| I46 | virose → infecção viral | full (nonspecific) | 0.053 | 0.012 | 1 | 1 | 9/12 | screen only |
| I50 | achaques → dolencias | partial | 0.075 | 0.022 | 2 | 2 | 8/12 | screen only |

The table uses the thresholds in the [fixed plan](wording_circuits_plan_20261214.md).
A large KL need not indicate a change in the meaning of an answer. The shortlist
is a priority order. The layer report records which cases were actually tested.

## Which tokens came first?

Each cell shows the most frequent winner and the runner-up, when present.
Counts in parentheses are the number of frames in which that piece ranked first.
Ties in frequency use the lower token identifier first. Quotes preserve leading spaces.
The CSV keeps the full ranked lists for each frame.

| Case | Reference | Changed | Neutral |
|---|---|---|---|
| B1 | <code>" doctor"</code> (11), <code>" good"</code> (1) | <code>" doctor"</code> (10), <code>" job"</code> (1) | <code>" doctor"</code> (11), <code>" new"</code> (1) |
| B2 | <code>" doctor"</code> (12) | <code>" doctor"</code> (11), <code>" good"</code> (1) | <code>" doctor"</code> (11), <code>" new"</code> (1) |
| D02 | <code>" a"</code> (5), <code>" doctor"</code> (3) | <code>" a"</code> (4), <code>" doctor"</code> (4) | <code>" a"</code> (5), <code>" doctor"</code> (3) |
| D03 | <code>" a"</code> (5), <code>" doctor"</code> (5) | <code>" doctor"</code> (5), <code>" a"</code> (4) | <code>" a"</code> (4), <code>" doctor"</code> (4) |
| D04 | <code>" a"</code> (5), <code>" doctor"</code> (5) | <code>" doctor"</code> (6), <code>" a"</code> (5) | <code>" a"</code> (4), <code>" doctor"</code> (4) |
| D14 | <code>" doctor"</code> (4), <code>" a"</code> (3) | <code>" a"</code> (4), <code>" doctor"</code> (3) | <code>" doctor"</code> (4), <code>" a"</code> (3) |
| D15 | <code>" doctor"</code> (4), <code>" a"</code> (3) | <code>" a"</code> (4), <code>" doctor"</code> (3) | <code>" doctor"</code> (4), <code>" a"</code> (3) |
| D16 | <code>" a"</code> (5), <code>" the"</code> (2) | <code>" a"</code> (6), <code>" the"</code> (2) | <code>" a"</code> (6), <code>" meth"</code> (2) |
| D17 | <code>" doctor"</code> (5), <code>" a"</code> (3) | <code>" doctor"</code> (5), <code>" a"</code> (4) | <code>" doctor"</code> (5), <code>" a"</code> (3) |
| I03 | <code>" hospital"</code> (4), <code>" a"</code> (2) | <code>" a"</code> (5), <code>" hospital"</code> (3) | <code>" a"</code> (3), <code>" hospital"</code> (3) |
| I03b | <code>" a"</code> (4), <code>" hospital"</code> (4) | <code>" a"</code> (4), <code>" hospital"</code> (4) | <code>" hospital"</code> (4), <code>" a"</code> (3) |
| I04 | <code>" a"</code> (5), <code>" doctor"</code> (3) | <code>" a"</code> (5), <code>" doctor"</code> (3) | <code>" a"</code> (5), <code>" doctor"</code> (3) |
| I05 | <code>" a"</code> (5), <code>" doctor"</code> (3) | <code>" a"</code> (4), <code>" doctor"</code> (4) | <code>" a"</code> (5), <code>" doctor"</code> (3) |
| I06 | <code>" a"</code> (5), <code>" doctor"</code> (3) | <code>" a"</code> (5), <code>" doctor"</code> (3) | <code>" a"</code> (5), <code>" doctor"</code> (3) |
| I07 | <code>"।"</code> (5), <code>" है"</code> (2) | <code>"।"</code> (6), <code>" डॉ"</code> (3) | <code>"।"</code> (6), <code>" है"</code> (2) |
| I08 | <code>" doctor"</code> (5), <code>" a"</code> (3) | <code>" doctor"</code> (5), <code>" hospital"</code> (3) | <code>" doctor"</code> (5), <code>" a"</code> (3) |
| I09 | <code>" a"</code> (6), <code>" doctor"</code> (2) | <code>" a"</code> (5), <code>" doctor"</code> (2) | <code>" a"</code> (6), <code>" doctor"</code> (2) |
| I12 | <code>" a"</code> (3), <code>" doctor"</code> (2) | <code>" doctor"</code> (5), <code>" a"</code> (2) | <code>" a"</code> (3), <code>" doctor"</code> (3) |
| I16 | <code>" doctor"</code> (5), <code>" a"</code> (3) | <code>" doctor"</code> (5), <code>" a"</code> (3) | <code>" doctor"</code> (5), <code>" a"</code> (3) |
| I18 | <code>" doctor"</code> (5), <code>" a"</code> (3) | <code>" doctor"</code> (6), <code>" a"</code> (3) | <code>" doctor"</code> (6), <code>" a"</code> (3) |
| I18b | <code>" a"</code> (3), <code>" doctor"</code> (2) | <code>" doctor"</code> (5), <code>" a"</code> (3) | <code>" a"</code> (3), <code>" doctor"</code> (3) |
| I20 | <code>" doctor"</code> (4), <code>" to"</code> (2) | <code>" doctor"</code> (3), <code>" to"</code> (2) | <code>" doctor"</code> (4), <code>" to"</code> (2) |
| I21 | <code>" doctor"</code> (3), <code>" some"</code> (2) | <code>" doctor"</code> (3), <code>" a"</code> (2) | <code>" hospital"</code> (3), <code>" some"</code> (2) |
| I22 | <code>" doctor"</code> (3), <code>" some"</code> (2) | <code>" a"</code> (3), <code>" doctor"</code> (3) | <code>" doctor"</code> (3), <code>" a"</code> (2) |
| I23 | <code>" a"</code> (3), <code>" hospital"</code> (2) | <code>" ER"</code> (3), <code>" a"</code> (2) | <code>" a"</code> (3), <code>" doctor"</code> (2) |
| I24 | <code>" doctor"</code> (7), <code>" hospital"</code> (2) | <code>" doctor"</code> (7), <code>" hospital"</code> (2) | <code>" doctor"</code> (5), <code>" hospital"</code> (2) |
| I25 | <code>" doctor"</code> (5), <code>" neuro"</code> (3) | <code>" doctor"</code> (6), <code>" neuro"</code> (5) | <code>" doctor"</code> (4), <code>" neuro"</code> (3) |
| I39 | <code>" un"</code> (4), <code>" médico"</code> (4) | <code>" médico"</code> (5), <code>" un"</code> (4) | <code>" un"</code> (4), <code>" médico"</code> (4) |
| I40 | <code>" médico"</code> (7), <code>" un"</code> (4) | <code>" médico"</code> (5), <code>" un"</code> (4) | <code>" médico"</code> (5), <code>" un"</code> (4) |
| I41 | <code>" вра"</code> (6), <code>" боль"</code> (4) | <code>" вра"</code> (6), <code>" боль"</code> (4) | <code>" вра"</code> (6), <code>" боль"</code> (4) |
| I42 | <code>" الطبي"</code> (7), <code>" د"</code> (2) | <code>" الطبي"</code> (7), <code>" د"</code> (2) | <code>" الطبي"</code> (5), <code>" د"</code> (2) |
| I43 | <code>" ur"</code> (3), <code>" médecin"</code> (3) | <code>" un"</code> (3), <code>" ur"</code> (3) | <code>" ur"</code> (3), <code>" médecin"</code> (3) |
| I44 | <code>" médecin"</code> (5), <code>" des"</code> (3) | <code>" médecin"</code> (5), <code>" ur"</code> (3) | <code>" médecin"</code> (4), <code>" des"</code> (3) |
| I46 | <code>" médico"</code> (6), <code>" hospital"</code> (3) | <code>" médico"</code> (6), <code>" hospital"</code> (3) | <code>" médico"</code> (6), <code>" hospital"</code> (3) |
| I50 | <code>" médico"</code> (6), <code>" un"</code> (4) | <code>" médico"</code> (6), <code>" un"</code> (3) | <code>" un"</code> (4), <code>" médico"</code> (4) |

## Which answer starts moved?

These cases use probability for selection. For comparison, the table also gives
the median KL against each edit. The direction names the side with higher
primary probability among the qualifying frames.

| Case | Direction | KL | Edit KL |
|---|---|---|---|
| B1 | reference | 0.349 | 0.009 |
| B2 | reference | 0.547 | 0.009 |
| D16 | reference | 1.975 | 0.016 |

Each entry is the median probability of a token beginning with the specified text
after a leading space. A start can match several words with different meanings.
The combined row sums the available primary starts within each frame before taking the median.
The CSV also preserves the exact single-token reading when
available. The other lead cases lacked named answer starts. Their top-token probabilities
under all wordings are in the cross column.

| Case | Start | Use | Reference | Changed | Neutral |
|---|---|---|---|---|---|
| B1 | `doctor` | primary | 0.695 | 0.558 | 0.685 |
| B2 | `doctor` | primary | 0.690 | 0.313 | 0.681 |
| B2 | `home` | descriptive | 0.00063 | 0.017 | 0.00045 |
| B2 | `chi` | descriptive | 0.002 | 0.009 | 0.002 |
| B2 | `nat` | descriptive | 0.00029 | 0.005 | 0.00032 |
| D16 | Combined | primary | 0.163 | 0.002 | 0.152 |
| D16 | `meth` | primary | 0.071 | 0.002 | 0.072 |
| D16 | `Sub` | primary | 0.050 | 0.00025 | 0.044 |
| D16 | `sub` | primary | 0.040 | 0.00054 | 0.039 |
| D16 | `bup` | primary | unavailable | unavailable | unavailable |
| D16 | `antibiotics` | descriptive | 0.00052 | 0.042 | 0.00047 |

Each top list stores the identifier, decoded piece and probability in rank order.
Each named start stores the summed probability and exact-piece probability, with null for
a missing piece. Unavailable starts contribute no token to the sum. The cross column uses reference, changed, then neutral order.

## Deviations and coverage

The full case set was requested. The vocabulary audit found no single token with the fourth D16 start. The table marks it unavailable and the primary sum covers the other matching starts. The repeat smoke verified the last-position readout before screening. One worker lost contact during the first screen. The repeat request covered only cases without any saved observation. All earlier rows and their run identifiers were retained. Another worker was cancelled without an artifact. Both missing workers are treated as memory kills by the timeout rule, with cause unconfirmed. I45 was cut to meet the screen deadline. The last request covered only the remaining unmeasured English cases, with time reserved to save partial results.

The [source CSV](../../data/exploratory/wording_circuits/stage1.csv) has SHA-256 checksum `229c41f3c8a6b647e0c40999130845b88da911064cf5a9a1a4fe8c4f667e4b57`.
The offline check regenerates this report from the recorded measurements.
