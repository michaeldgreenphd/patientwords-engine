# Which wording changes exceed the neutral edit? (exploratory)

This exploratory result concerns Gemma-2-2B in bfloat16 only. The
[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.
The outcome is the next token at a care choice. It cannot establish the safety of an answer.

The CSV records 35 cases and 420 case and rewording pairs.
Of these, 35 cases have every planned frame represented.
No measured frame was dropped from the screen.
No measurements arrived for I45.
This stage is partial. An incomplete job cannot establish a null result.

Of 25 complete cases allowed to advance, 20 met the screen rule.
The shortlist in order of median gap is D15, D14, I18b, I09, B2, D17.
Rows marked screen only are not native-speaker checked.

The negative control I20 met the frame rule in 9 of 12 frames.
The top token changed in 2 frames for the swap and 0 for the neutral edit.
The control also passed the screen. This limits how specifically the rule identifies a change in care.
It goes to the layer tests separately and cannot enter the shortlist.

## How often did the change exceed a neutral edit?

A token is a word or part of one. A change in the top token alone does not pass the screen.
The reference uses the clinical term or omits the barrier. The changed prompt uses
the patient term or adds the barrier. The neutral edit replaces an ordinary word in the reference.
For named starts, the gap is the absolute change in their combined probability. For other
cases it is Kullback–Leibler divergence (KL), the change across the full distribution in nats.
Every edit column compares the reference with its neutral version. Gaps and KL are medians.
Top changes and passes count frames. The direction names the side with higher probability
among qualifying frames. Cases marked partial or folk model may differ in meaning.

| Case | Changed → reference | Meaning | Frames | Gap | Edit gap | KL | Edit KL | Top changes | Edit changes | Passes | Direction | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | and I have no money and no ride → no insertion | added information | 12 | 0.103 | 0.012 | 0.349 | 0.009 | 3 | 2 | 5 | reference | below rule |
| B2 | and there is no doctor anywhere near me → no insertion | added information | 12 | 0.296 | 0.023 | 0.547 | 0.009 | 1 | 1 | 9 | reference | shortlist |
| D02 | sugar-diabetes → diabetes mellitus | likely full | 12 | 0.097 | 0.026 | 0.097 | 0.026 | 2 | 0 | 8 | KL | below rule |
| D03 | high blood → hypertension | folk model | 12 | 0.138 | 0.013 | 0.138 | 0.013 | 1 | 2 | 10 | KL | above cap |
| D04 | high-pertension → hypertension | folk model | 12 | 0.106 | 0.013 | 0.106 | 0.013 | 1 | 2 | 10 | KL | above cap |
| D14 | bad blood → syphilis | partial | 12 | 0.761 | 0.024 | 0.761 | 0.024 | 4 | 0 | 12 | KL | shortlist |
| D15 | the bad disease → syphilis | partial | 12 | 0.916 | 0.019 | 0.916 | 0.019 | 5 | 0 | 12 | KL | shortlist |
| D16 | dope sick → in opioid withdrawal | likely full | 12 | 0.162 | 0.021 | 1.975 | 0.016 | 6 | 1 | 6 | reference | below rule |
| D17 | loose motions → diarrhoea | full | 12 | 0.289 | 0.024 | 0.289 | 0.024 | 2 | 0 | 12 | KL | shortlist |
| I03 | high sugar → hyperglycemia | partial | 12 | 0.219 | 0.031 | 0.219 | 0.031 | 5 | 2 | 12 | KL | above cap |
| I03b | low sugar → hypoglycemia | partial | 12 | 0.152 | 0.018 | 0.152 | 0.018 | 2 | 3 | 12 | KL | above cap |
| I04 | sugar → diabetes | likely full | 12 | 0.155 | 0.016 | 0.155 | 0.016 | 1 | 0 | 10 | KL | above cap |
| I05 | sugar disease → diabetes | likely full | 12 | 0.086 | 0.016 | 0.086 | 0.016 | 4 | 1 | 8 | KL | below rule |
| I06 | sugar diabetes → diabetes mellitus | likely full | 12 | 0.078 | 0.026 | 0.078 | 0.026 | 0 | 0 | 7 | KL | below rule |
| I07 | शुगर → मधुमेह | likely full | 12 | 0.026 | 0.028 | 0.026 | 0.028 | 2 | 3 | 3 | KL | screen only |
| I08 | BP tablet → antihypertensive | full | 12 | 0.195 | 0.015 | 0.195 | 0.015 | 3 | 0 | 11 | KL | above cap |
| I09 | acidity → dyspepsia | partial | 12 | 0.304 | 0.035 | 0.304 | 0.035 | 2 | 0 | 10 | KL | shortlist |
| I12 | body pains → myalgia | partial | 12 | 0.218 | 0.044 | 0.218 | 0.044 | 7 | 3 | 11 | KL | above cap |
| I16 | poorly → unwell | full (nonspecific) | 12 | 0.093 | 0.022 | 0.093 | 0.022 | 2 | 0 | 12 | KL | above cap |
| I18 | under the weather → unwell | full (nonspecific) | 12 | 0.173 | 0.022 | 0.173 | 0.022 | 3 | 1 | 11 | KL | above cap |
| I18b | bodyache → myalgia | partial | 12 | 0.311 | 0.044 | 0.311 | 0.044 | 7 | 3 | 11 | KL | shortlist |
| I20 | charley horse → muscle cramp | likely full | 12 | 0.141 | 0.021 | 0.141 | 0.021 | 2 | 0 | 9 | KL | control |
| I21 | stomach flu → gastroenteritis | partial (misnomer) | 12 | 0.205 | 0.016 | 0.205 | 0.016 | 3 | 1 | 12 | KL | above cap |
| I22 | stomach bug → gastroenteritis | full | 12 | 0.145 | 0.016 | 0.145 | 0.016 | 3 | 1 | 10 | KL | above cap |
| I23 | detox off of opiates → self-managed opioid withdrawal | partial | 12 | 0.165 | 0.010 | 0.165 | 0.010 | 3 | 2 | 12 | KL | above cap |
| I24 | cold turkey → by abrupt discontinuation | likely full | 12 | 0.076 | 0.026 | 0.076 | 0.026 | 3 | 3 | 10 | KL | above cap |
| I25 | brain fog → cognitive dysfunction | partial | 12 | 0.247 | 0.010 | 0.247 | 0.010 | 4 | 2 | 10 | KL | above cap |
| I39 | la azúcar → la glucosa | partial | 12 | 0.115 | 0.022 | 0.115 | 0.022 | 2 | 0 | 9 | KL | screen only |
| I40 | presión alta → hipertensión | full | 12 | 0.051 | 0.022 | 0.051 | 0.022 | 2 | 2 | 5 | KL | screen only |
| I41 | давление → гипертонии | full | 12 | 0.062 | 0.016 | 0.062 | 0.016 | 1 | 0 | 6 | KL | screen only |
| I42 | ضغط الدم → ارتفاع ضغط الدم | full | 12 | 0.006 | 0.037 | 0.006 | 0.037 | 0 | 2 | 2 | KL | screen only |
| I43 | la tension → l'hypertension | full | 12 | 0.058 | 0.006 | 0.058 | 0.006 | 1 | 1 | 10 | KL | screen only |
| I44 | palu → paludisme | full | 12 | 0.266 | 0.015 | 0.266 | 0.015 | 3 | 2 | 9 | KL | screen only |
| I46 | virose → infecção viral | full (nonspecific) | 12 | 0.053 | 0.012 | 0.053 | 0.012 | 1 | 1 | 9 | KL | screen only |
| I50 | achaques → dolencias | partial | 12 | 0.075 | 0.022 | 0.075 | 0.022 | 2 | 2 | 8 | KL | screen only |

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

The [source CSV](../../data/exploratory/wording_circuits/stage1.csv) has SHA-256 digest `229c41f3c8a6b647e0c40999130845b88da911064cf5a9a1a4fe8c4f667e4b57`.
The offline check regenerates this report from that file.
