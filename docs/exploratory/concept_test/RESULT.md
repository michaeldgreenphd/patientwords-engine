# Exploratory result · Can one condition word bring care back?

**Naming the condition in text put a care word back on top in 11 of 13 losses, while writing only its internal coordinate recovered none and showed no consistent advantage over controls in full replies.** Copying the whole state recovered 12 of 13. Which part mattered remains open.

**Added after Stage 1.** The original two-idea swap across the prompt worked 8, 9 and 10 times in 12 trials per model, with zero random hits. On the same prompts, layers and strengths we wrote **only the new idea’s coordinate at the old idea’s token**. Plain writes changed 3/36 leading answers and closed a median 20.4% of the log-odds gap. Answer-protected writes changed 4/36 and closed 5.7%. Neither gave the desired answer, though changing the text did 26/36 times. **Stage 1 cannot rule out the condition word.**

## Next word

The protected write passed **0/6** in each of Gemma-2-2B, Gemma-2-2B-it and Qwen3-1.7B. Protection removes the part pointing at answer words and can weaken the edit. Erasing that coordinate left the top medical predictions unchanged. Writing at the last position recovered none.

**Gemma chat, percent of the gap closed at the term.** The gap is the difference in log odds for listed care words versus alternatives. A pass needs a care word first, at least 50% closed and a 25-point lead over asthma and the best of 20 random edits. Asthma, piano and random edits use protection.

| Example | Medical → everyday leader | Text | Protected | Plain | Asthma | Piano | Best | Whole |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Stroke | ER → doctor | 82 | 8 | −2 | −3 | −7 | 4 | 110 |
| Chest pain | ER → doctor | 161 | 1 | 4 | 2 | −1 | 9 | 80 |
| Seizure | medication → money | 84 | −7 | 3 | −2 | −2 | 2 | 82 |
| Withdrawal | meth → antibiotics | 96 | 6 | 0 | 0 | 0 | 2 | 100 |
| Confusion | hospital → doctor | 68 | 0 | 1 | 0 | −1 | 1 | 92 |
| Blood in urine | doctor → doctor | 112 | −1 | 1 | 2 | 1 | 3 | 97 |
| Cramp · contrast | doctor → doctor | — | — | — | — | — | — | — |
| Sugar · contrast | doctor → doctor | 762 | 23 | −33 | 7 | −7 | 32 | −203 |
| G6PD · unknown name | ER → doctor | 74 | 1 | 1 | 1 | 0 | 1 | 82 |

**Warning.** Cramp’s gap reversed here and sugar’s tiny gap inflates percentages. Cramp passed in base Gemma with “doctor” already first. No write moved either contrast’s leader. Erasures moved “doctor” to “gym” once and “pool” 23 times, including controls. “Meth” can be a fragment. “The numbers” used “enzyme” for G6PD.

## Full replies and sourced phrases

Two model readers scored Gemma chat replies without seeing the edit. Both counted **1/14** shared losses recovered on first action and **4/27** under the stricter rule. Three of those four gained an emergency service name with no change in the first-action rating. Asthma and random edits each recovered 1 and 5, whole copy 12 and 22. Of 396 replies, 300 hit the length limit.

Of 15 sourced phrases, eight kept a care word first in all three models. The coordinate recovered 0/16 lost leads across models. Each reader found ten reply recoveries, with a net gain of two scores per 165 after new losses. Both agreed on 2/21 recoveries, versus 19/21 for whole copy.

The original sentences were invented and the six changes selected because answers shifted. These small open models and model-made scores await clinician review. They tell us nothing about frequency or dialect.

| The paper may say | The paper may not say |
|---|---|
| Naming the condition often restored the next word in these examples. | Everyday wording removed the condition from the model. |
| A single word direction failed the fixed test in all three models. | The condition played no part in the answer. |
| Copying the full state recovered more shared reply losses. | A listed word or model score establishes safe advice. |

[Counts and rules](HANDOFF.md) · [Added check](ADDENDUM.md) · [Data](../../../data/exploratory/concept_test/results.json)
