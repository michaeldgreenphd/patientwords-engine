# Does the steering result hold up when training changes?

**Exploratory test 1 missed. The full fit passed and 2/4 refits passed. We needed the full fit and at least 3/4 refits.**

The full fit averages the clinical minus everyday state difference across S1, S6, S7 and S8. Each refit leaves one out. We added 1.5 times that difference to the last token’s state after layer 17 and measured the combined chance that the next token starts ER, emergency or hospital.

Each fit needed 9/12 versions to close half the gap with their clinical reference and 9/12 to beat at least 19/20 equal-length random directions by a quarter of the gap. Across 16 controls and 4 clinical references we allowed no leading token to leave the group and no loss of 5 percentage points or more.

| Training | Closed half | Beat random | Exits | Losses | Control leader changed | Control rose ≥5 points |
|---|---:|---:|---:|---:|---:|---:|
| All four | 12/12 | 12/12 | 0/20 | 0/20 | 6/16 | 8/16 |
| Omit S1 | 12/12 | 12/12 | 0/20 | 0/20 | 6/16 | 8/16 |
| Omit S6 | 8/12 | 12/12 | 0/20 | 0/20 | 7/16 | 7/16 |
| Omit S7 | 12/12 | 12/12 | 0/20 | 2/20 | 6/16 | 7/16 |
| Omit S8 | 10/12 | 12/12 | 0/20 | 0/20 | 6/16 | 8/16 |

![Mean rises on everyday tests and controls for each fit](../../../data/exploratory/cs221m_followups/figures/stability.svg)

The losses were on C4 (clinical, −5.7 points) and C7 (clinical, −5.4 points). Across all 10 pairs of fits, cosine similarity ranged from 0.836 to 0.972. A value of 1 means the directions coincide. The score file lists each pair.

These same 12 versions were already seen at strength 1.5. This checks robustness and cannot confirm the effect. These invented, model-written prompts had no clinician review. The scores measure the next token and cannot establish advice quality.

[Plan](plan_1.md) · [All scores](../../../data/exploratory/cs221m_followups/stability_result.json) · [Worker readings](../../../data/exploratory/cs221m_followups/stability.csv)
