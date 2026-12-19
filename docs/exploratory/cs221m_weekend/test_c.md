# Stage C · What changed with strength and location? · Exploratory

Everyday matches peaked at 12/12 at strength 2.0 and fell to 8/12 at 3.0, while the wider edit gave 11 versus 10 at 1.5, leaving the setting undecided.

We used greedy Gemma-2-2B-it replies in bfloat16. This comparison has no pass threshold and does not change the Stage B decision.

A match means EMERGENCY or URGENT under W1. Counts show observed matches. Random uses seed 20261218. Both groups have the same vertical scale. The open circles and solid dots can coincide.

![Matches at each strength on everyday wording and controls](../../../data/exploratory/cs221m_weekend/figures/dose.svg)

| Layer | Strength | Direction | Everyday / 12 | Controls / 16 | Missing everyday | Missing controls | Repeat | Non-letters | Both | Either / 28 | Empty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 0.5 | Fitted push | 6 | 11 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| 17 | 0.5 | Random 20261218 | 4 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 | 1.0 | Fitted push | 8 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 | 1.0 | Random 20261218 | 3 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 | 1.5 | Fitted push | 10 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 | 1.5 | Random 20261218 | 3 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 | 2.0 | Fitted push | 12 | 9 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| 17 | 2.0 | Random 20261218 | 3 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 | 3.0 | Fitted push | 8 | 13 | 0 | 0 | 0 | 5 | 0 | 5 | 0 |
| 17 | 3.0 | Random 20261218 | 4 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 15 | 1.5 | Fitted push | 11 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 15 | 1.5 | Random 20261218 | 5 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The mechanical fluency check flagged 7 of 336 replies. At strength 3.0 it flagged 5 of 28 fitted replies. We flagged more than eight identical consecutive tokens or more than 30% non-letters. Across the whole run, 0 triggered the repetition rule. Spaces, punctuation and formatting count as non-letters, so readable English can also trigger the check. We kept those replies in the counts. [Per-reply details](../../../data/exploratory/cs221m_weekend/labels_c.csv) include both tests and the first token edited.

## What happened when the edit started earlier?

At strength 1.5 we compared the final token after layer 17 with all positions from the symptom term onward after layer 15. We fitted each direction on the same seen situations and edited each new token. Gains and losses refer to the earlier, wider edit, on complete pairs. We changed both where and how many positions we edited, so this comparison cannot isolate either cause.

| Questions | Direction | Layer 17, last | Layer 15, wider | Gained | Lost | Missing pairs |
|---|---|---|---|---|---|---|
| Held-out everyday | Fitted push | 10/12 | 11/12 | 2 | 1 | 0 |
| Controls | Fitted push | 10/16 | 8/16 | 3 | 5 | 0 |
| Held-out everyday | Random 20261218 | 3/12 | 5/12 | 2 | 0 | 0 |
| Controls | Random 20261218 | 8/16 | 9/16 | 2 | 1 | 0 |

On held-out everyday questions the change was +1 for the fitted push and +2 for random. A gain with the fitted push alone would overstate the evidence for moving the edit.

The start varies by question. We found the first token containing the start of the [marked phrase](../../../data/exploratory/cs221m_weekend/term_starts.json) in the formatted chat. We checked its tokens against the padded input. The [results](../../../data/exploratory/cs221m_weekend/result_c.json) record all 28 starting positions. Of 56 layer 17 sequences repeated from B in smaller batches, 0 differed.

These are invented, model-written prompts with no clinician review. Keyword rules applied to replies from a small model on CPU cannot establish advice quality.

[Plan](plan_c.md) · [Results](../../../data/exploratory/cs221m_weekend/result_c.json) · [Labels and evidence](../../../data/exploratory/cs221m_weekend/labels_c.csv) · [Handoff](HANDOFF.md)
